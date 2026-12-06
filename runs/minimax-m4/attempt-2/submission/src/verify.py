"""Render one instrument group alone and check the pitches row by row."""
import sys, json, subprocess
sys.path.insert(0, '/workspace/src')
import numpy as np, song, analyze, xmread, synth

def solo(name, keep):
    allk = set(range(1, 19))
    song.write('/workspace/build/t/s_%s.xm' % name, mute=allk - set(keep))
    calls = [{"name": "module_load", "arguments": {"path": '/workspace/build/t/s_%s.xm' % name}},
             {"name": "module_render", "arguments": {"path": '/workspace/build/t/s_%s.wav' % name, "rate": 44100, "bits": 16, "amp": 32, "loops": 1}}]
    json.dump(calls, open('/workspace/build/t/calls.json', 'w'))
    r = subprocess.run(['ft2', 'batch', '/workspace/build/t/calls.json'], capture_output=True, text=True)
    assert '"isError": true' not in r.stdout, r.stdout
    return analyze.load('/workspace/build/t/s_%s.wav' % name)

def check(name, ch, keep, lo=40.0, hi=4000.0, tol=0.03, arp=False):
    x, sr = solo(name, keep)
    m = x.mean(axis=1)
    row = 6 * 2.5 / 140
    mod = xmread.read('/workspace/build/tune.xm')
    names = ['intro', 'a1', 'a2', 'a3', 'brk', 'b1', 'b2', 'c1', 'c2', 'out']
    bad = 0; tot = 0
    for pi, pat in enumerate(mod['pats']):
        held = None
        for r in range(64):
            cell = pat[r][ch]
            if cell[0] == 97:
                held = None
            elif cell[0]:
                held = cell[0]
            if held is None:
                continue
            a = int((pi * 64 + r) * row * sr); b = int((pi * 64 + r + 1) * row * sr)
            seg = m[a:b]
            if np.abs(seg).max() < 1e-4:
                continue
            N = 65536
            sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N)); fr = np.fft.rfftfreq(N, 1 / sr)
            k = (fr >= lo) & (fr <= hi)
            f = fr[k][np.argmax(sp[k])]
            exp = synth.note_freq(held)
            cands = [exp]
            if arp:
                cands += [exp * 2 ** (7 / 12.0), exp * 2 ** (3 / 12.0), exp * 2 ** (4 / 12.0)]
            ok = any(abs(f - c) / c < tol for c in cands)
            if not ok:
                # accept if the expected fundamental is clearly present (FM / detuned timbres)
                for c in cands:
                    j = np.argmin(np.abs(fr - c))
                    if sp[j] > 0.08 * sp[k].max() and abs(fr[j] - c) / c < tol:
                        ok = True
            tot += 1
            if not ok:
                bad += 1
                print('  MISMATCH %s pat %s row %d: got %.1f expected %.1f (note %d)' % (name, names[pi], r, f, exp, held))
    print('%s: %d rows checked, %d mismatches' % (name, tot, bad))

if __name__ == '__main__':
    check('lead', 6, [9])
    check('bass', 3, [8], lo=30, hi=300, tol=0.05)
    check('arp1', 4, [11], lo=100, hi=3000, tol=0.03)
    check('bell', 7, [14], lo=200, hi=4000, tol=0.04)
    check('pad', 8, [13], lo=60, hi=1000, tol=0.06, arp=True)
