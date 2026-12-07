"""Mix / spectrum / loop / effect checks on rendered audio."""
import subprocess, wave, os, sys
import numpy as np
import compose
from xm import Pattern, write_xm

SR = 44100
ROW = 2.5 / compose.BPM * compose.SPEED
PAT = 64 * ROW


def render(song, order, path, keep=None, patterns=None, loops=1):
    pats = []
    src = song.patterns if patterns is None else [song.patterns[i] for i in patterns]
    for p in src:
        q = Pattern(p.rows, p.channels)
        for r in range(p.rows):
            for c in range(p.channels):
                q.cells[r][c] = p.cells[r][c] if (keep is None or c in keep) else (0, 0, 0, 0, 0)
        pats.append(q)
    ord_ = list(range(len(pats)))
    xm = path + '.xm'; wav = path + '.wav'
    write_xm(xm, 'SKELETON KEY', compose.BPM, compose.SPEED, pats, ord_, song.instruments, pad16=False)
    subprocess.run(['ft2', 'call', 'module_new', '{"channels":8,"name":"reset"}'], capture_output=True)
    r = subprocess.run(['ft2', 'call', 'module_load', '{"path":"%s"}' % xm], capture_output=True, text=True)
    assert '"isError": true' not in r.stdout, r.stdout
    r = subprocess.run(['ft2', 'call', 'module_render', '{"path":"%s","loops":%d}' % (wav, loops)], capture_output=True, text=True)
    assert '"isError": true' not in r.stdout, r.stdout
    w = wave.open(wav); n = w.getnframes()
    x = np.frombuffer(w.readframes(n), dtype='<i2').reshape(-1, 2).astype(np.float32) / 32768.0
    w.close(); os.remove(wav); os.remove(xm)
    return x


def bands(x):
    m = x.mean(axis=1).astype(np.float64)
    N = 1 << 16
    acc = np.zeros(N // 2 + 1)
    hop = N // 2
    win = np.hanning(N)
    for a in range(0, len(m) - N, hop):
        acc += np.abs(np.fft.rfft(m[a:a + N] * win)) ** 2
    fr = np.fft.rfftfreq(N, 1 / SR)
    edges = [20, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000]
    out = []
    tot = acc[(fr >= 20) & (fr < 16000)].sum()
    for lo, hi in zip(edges[:-1], edges[1:]):
        e = acc[(fr >= lo) & (fr < hi)].sum()
        out.append(10 * np.log10(e / tot + 1e-12))
    return out


def main():
    song, order = compose.build()
    compose.apply_mix(song)
    full = render(song, order, '/tmp/kg/full')
    print('FULL: dur %.2f peak %.3f rms %.4f  L/R rms %.4f/%.4f' % (len(full) / SR, np.abs(full).max(), np.sqrt(np.mean(full ** 2)),
                                                                 np.sqrt(np.mean(full[:, 0] ** 2)), np.sqrt(np.mean(full[:, 1] ** 2))))
    print('band dB rel total [20-60,60-120,120-250,250-500,500-1k,1-2k,2-4k,4-8k,8-16k]:')
    print('  all    ', np.round(bands(full), 1))
    for nm, a, b in (('verse1', 2, 6), ('chorus1', 6, 10), ('break', 10, 12), ('verse2', 12, 16)):
        print('  %-7s' % nm, np.round(bands(full[int(a * PAT * SR):int(b * PAT * SR)]), 1))
    # crest / clipping
    print('samples >= 0.98:', int((np.abs(full) >= 0.98).sum()))
    # stab arpeggio check: chorus pattern 6 (F chord), stab channel only
    x = render(song, order, '/tmp/kg/stab', keep={compose.STAB}, patterns=[6]).mean(axis=1)
    seg = x[int(2 * ROW * SR):int(4 * ROW * SR)].astype(np.float64)
    N = 1 << 18
    X = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N)); fr = np.fft.rfftfreq(N, 1 / SR)
    m = (fr > 250) & (fr < 700)
    loc = [i for i in np.where(m)[0] if X[i] > X[i - 1] and X[i] > X[i + 1]]
    loc = sorted(loc, key=lambda i: -X[i])[:6]
    print('stab chord tones in chorus bar 1 (expect F4 349.2, A4 440, C5 523.3):', [(round(fr[i], 1), round(float(X[i] / X.max()), 2)) for i in sorted(loc)])
    del x
    # loop check: the render tool does not repeat the song, so inspect the
    # end of the pass (what the tracker would jump from) and its start.
    tail = full[-int(0.6 * SR):]
    print('tail: rms of last 0.6 s %.4f, last 0.25 s %.5f, final sample %.5f ; first sample %.5f, first 20 ms peak %.3f' % (
        np.sqrt(np.mean(tail ** 2)), np.sqrt(np.mean(full[-SR // 4:] ** 2)), float(full[-1].max()), float(full[0].max()), np.abs(full[:SR // 50]).max()))
    del full


if __name__ == '__main__':
    main()
