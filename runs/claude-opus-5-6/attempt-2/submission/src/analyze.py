import sys, time, json
import numpy as np
from xmlib import *
import build, song
SECT = [('intro',0,8),('A1',8,16),('A2',16,24),('B',24,32),('C1',32,40),('C2',40,48),('brk',48,56),('chip',56,64),('sol1',64,72),('sol2',72,80),('F1',80,88),('F2',88,96)]
BARLEN = 16 * 6 * 735
def kweight(x):
    n = len(x); X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(n, 1 / 44100)
    # magnitude approximations of BS.1770 filters
    w = 2 * np.pi * f / 44100; z = np.exp(-1j * w)
    b = [1.53512485958697, -2.69169618940638, 1.19839281085285]; a = [1, -1.69065929318241, 0.73248077421585]   # 48k coeffs, close enough
    H1 = (b[0] + b[1] * z + b[2] * z ** 2) / (a[0] + a[1] * z + a[2] * z ** 2)
    a2 = [1, -1.99004745483398, 0.99007225036621]; H2 = (1 - 2 * z + z ** 2) / (a2[0] + a2[1] * z + a2[2] * z ** 2)
    return np.fft.irfft(X * (H1 * H2)[:, None], n, axis=0)
def lufs(k): return -0.691 + 10 * np.log10((k ** 2).mean(0).sum() + 1e-12)
def stem(only, name='stem', amp=2, mix=None):
    p = os.path.join(HERE, name + '.xm'); build.make(p, only=only, mix=mix); render(p, p[:-2] + 'wav', amp=amp)
    x, r = readwav(p[:-2] + 'wav'); return (x * (16 / amp)).astype(np.float32)
def bands(x):
    m = x.mean(1); n = 8192; w = np.hanning(n); P = 0
    for i in range(0, len(m) - n, n // 2): P = P + np.abs(np.fft.rfft(m[i:i + n] * w)) ** 2
    f = np.fft.rfftfreq(n, 1 / 44100); ed = [20, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000]
    v = [10 * np.log10(P[(f >= a) & (f < b)].sum() + 1e-9) for a, b in zip(ed, ed[1:])]
    return ed, np.array(v) - 10 * np.log10(P.sum() + 1e-9)
def table(groups=None, save=True):
    groups = groups or list(song.GROUPS)
    print('%-9s' % 'LUFS', ' '.join('%6s' % s[0] for s in SECT), '   peak')
    for g in groups + ['ALL']:
        x = stem([g] if g != 'ALL' else None)
        print('%-9s' % g, ' '.join('%6.1f' % max(-99, lufs(kweight(x[a * BARLEN:b * BARLEN]))) for _, a, b in SECT), '  %5.2f' % np.abs(x).max(), flush=True)
    print('peaks/section', ' '.join('%s %.2f' % (n, np.abs(x[a * BARLEN:b * BARLEN]).max()) for n, a, b in SECT))
    print('bands', bands(x)[0])
    for n, a, b in SECT: print('%-6s' % n, np.round(bands(x[a * BARLEN:b * BARLEN])[1], 1))
    return x
if __name__ == '__main__':
    t = time.time(); table(); print('t', time.time() - t)
