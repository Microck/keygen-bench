"""Solo-channel renders + pitch verification for the composed module."""
import subprocess, wave, sys, os
import numpy as np
import compose
from xm import write_xm, Pattern

NAMES = ['kick', 'snare', 'hat', 'bass', 'arp', 'pad', 'stab', 'lead', 'harm', 'echo', 'fx', 'bell']
SR = 44100
ROW = 2.5 / compose.BPM * compose.SPEED
PAT = 64 * ROW
SECS = [('intro', 0, 2), ('verse1', 2, 6), ('chorus1', 6, 10), ('break', 10, 12), ('verse2', 12, 16), ('chorus2', 16, 20), ('outro', 20, 21)]
TONAL = (compose.BASS, compose.ARP, compose.PAD, compose.STAB, compose.LEAD, compose.HARM, compose.BELL)


def render_song(song, order, path, keep=None, stereo=False):
    pats = []
    for p in song.patterns:
        q = Pattern(p.rows, p.channels)
        for r in range(p.rows):
            for c in range(p.channels):
                q.cells[r][c] = p.cells[r][c] if (keep is None or c in keep) else (0, 0, 0, 0, 0)
        pats.append(q)
    xm = path + '.xm'; wav = path + '.wav'
    write_xm(xm, 'SKELETON KEY', compose.BPM, compose.SPEED, pats, order, song.instruments, pad16=False)
    r = subprocess.run(['/workspace/work/rt.sh', xm, wav], capture_output=True, text=True)
    assert r.returncode == 0 and not r.stdout.strip(), r.stdout
    w = wave.open(wav); n = w.getnframes()
    x = np.frombuffer(w.readframes(n), dtype='<i2').reshape(-1, 2).astype(np.float32) / 32768.0
    w.close()
    os.remove(wav); os.remove(xm)
    return x if stereo else x.mean(axis=1)


def rms(x):
    return float(np.sqrt(np.mean(x.astype(np.float64) ** 2))) if len(x) else 0.0


def main():
    song, order = compose.build()
    compose.apply_mix(song)
    out = '/tmp/kg/solo'
    os.makedirs(out, exist_ok=True)
    full = render_song(song, order, '/tmp/kg/full', stereo=True)
    print('FULL: peak %.3f rms %.4f' % (np.abs(full).max(), rms(full)))
    del full
    print('%-7s' % 'chan', ' '.join('%-7s' % s[0] for s in SECS), 'peak')
    solos = {}
    for c in range(12):
        x = render_song(song, order, '%s/ch%02d' % (out, c), keep={c})
        vals = [rms(x[int(a * PAT * SR):int(b * PAT * SR)]) for nm, a, b in SECS]
        print('%-7s' % NAMES[c], ' '.join('%.4f ' % v for v in vals), '%.3f' % np.abs(x).max())
        if c in TONAL:
            pitch_check(song, c, x, NAMES[c])
        del x


def pitch_check(song, c, x, cname):
    devs = {}
    for pi, p in enumerate(song.patterns):
        for r in range(64):
            note, ins, vol, eff, par = p.get(r, c)
            if note in (0, 97) or ins == 0:
                continue
            exp = 440.0 * 2 ** ((note - 58) / 12.0)
            k = 1
            while exp * k < 180.0:
                k += 1
            target = exp * k
            t0 = (pi * 64 + r) * ROW
            seg = x[int(t0 * SR) + 150:int((t0 + 2.5 * ROW) * SR)].astype(np.float64)
            if len(seg) < 512:
                continue
            N = 1 << 18
            X = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N))
            fr = np.fft.rfftfreq(N, 1 / SR)
            m = (fr > target * 0.965) & (fr < target * 1.035)
            if not m.any():
                continue
            i = int(np.argmax(X * m))
            y0, y1, y2 = np.log(X[i - 1] + 1e-20), np.log(X[i] + 1e-20), np.log(X[i + 1] + 1e-20)
            den = y0 - 2 * y1 + y2
            d = 0.0 if den == 0 else float(np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5))
            f = (i + d) * SR / N / k
            nm = song.instruments[ins - 1].name
            devs.setdefault(nm, []).append(1200 * np.log2(f / exp))
    for nm, dv in devs.items():
        dv = np.array(dv)
        print('  %-10s ch %-5s n=%3d  mean %+6.1f  min %+6.1f  max %+6.1f' % (nm, cname, len(dv), dv.mean(), dv.min(), dv.max()))


if __name__ == '__main__':
    main()
