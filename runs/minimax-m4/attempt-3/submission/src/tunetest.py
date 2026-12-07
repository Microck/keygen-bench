"""Isolated tuning test: one note per instrument, measure the fundamental."""
import subprocess, wave, os
import numpy as np
import compose
from xm import Song, Sample, write_xm, note_num

SR = 44100
ROW = 2.5 / compose.BPM * compose.SPEED


def measure(x, exp, t0=0.03, t1=0.20):
    seg = x[int(t0 * SR):int(t1 * SR)].astype(np.float64)
    k = 1
    while exp * k < 220.0:
        k += 1
    target = exp * k
    N = 1 << 19
    X = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N))
    fr = np.fft.rfftfreq(N, 1 / SR)
    m = (fr > target * 0.94) & (fr < target * 1.06)
    i = int(np.argmax(X * m))
    y0, y1, y2 = np.log(X[i - 1] + 1e-20), np.log(X[i] + 1e-20), np.log(X[i + 1] + 1e-20)
    den = y0 - 2 * y1 + y2
    d = 0.0 if den == 0 else float(np.clip(0.5 * (y0 - y2) / den, -0.5, 0.5))
    return (i + d) * SR / N / k, k


def main():
    song = Song(channels=2, rows=32)
    compose.build_instruments(song)
    notes = {'bass': 25, 'basshi': 37, 'arp': 61, 'padmin': 46, 'padmaj': 46, 'stab': 49,
             'lead': 61, 'leadhi': 73, 'lead2': 61, 'lead2hi': 73, 'leadecho': 61, 'bell': 61, 'tom': 58}
    for nm, note in notes.items():
        s2 = Song(channels=2, rows=32)
        ins = song.instruments[song.ins(nm) - 1]
        s2.instruments = [ins]
        s2.ins_index = {nm: 1}
        p = s2.new_pattern()
        s2.put(0, 0, 'c4 . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . .', ins=nm, note=note, vol=64)
        xm = '/tmp/kg/tt.xm'; wav = '/tmp/kg/tt.wav'
        write_xm(xm, 'tt', compose.BPM, compose.SPEED, s2.patterns, [0], s2.instruments, pad16=False)
        r = subprocess.run(['/workspace/work/rt.sh', xm, wav], capture_output=True, text=True)
        assert r.returncode == 0 and not r.stdout.strip(), r.stdout
        w = wave.open(wav); n = w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype='<i2').reshape(-1, 2).astype(np.float32).mean(axis=1) / 32768.0
        w.close(); os.remove(wav); os.remove(xm)
        exp = 440.0 * 2 ** ((note - 58) / 12.0)
        t1 = 0.20 if nm in ('arp', 'stab', 'bass', 'basshi') else 0.45
        f, k = measure(x, exp, 0.02, t1)
        pk = float(np.abs(x).max())
        print('%-10s note %2d  expected %8.2f Hz  measured %8.2f Hz  (%+5.1f cents, harmonic %d)  peak %.3f' % (nm, note, exp, f, 1200 * np.log2(f / exp), k, pk))


if __name__ == '__main__':
    main()
