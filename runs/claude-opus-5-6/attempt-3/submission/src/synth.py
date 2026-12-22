"""All sound material for the tune, generated from scratch with NumPy.

Pitched samples hold a whole number of samples per cycle (N) and are tuned so that pattern
note C-4 is 8363/32 = 261.3 Hz for every instrument.  Everything is additive / band limited,
long loops contain a whole number of beating + PWM periods so they repeat without a seam.
"""
import numpy as np
from xmlib import Sample, Instrument, note

C4 = 8363.0 / 32
rng = np.random.default_rng(0x4B47)
TAU = 2 * np.pi


# ---------------------------------------------------------------- helpers
def rel_for(N):
    return int(round(12 * np.log2(N / 32)))


def nfreq(n):                       # XM note number -> Hz
    return C4 * 2 ** ((n - 49) / 12)


def lp(f, fc, order=2, res=0.0, width=0.35):
    x = np.maximum(f / fc, 1e-6)
    g = 1 / np.sqrt(1 + x ** (2 * order))
    if res:
        g = g * (1 + res * np.exp(-(np.log2(x) / width) ** 2))
    return g


def saw(phi, K, gain):
    """band limited saw; gain(k) may return a scalar or an array over time"""
    z = np.exp(1j * TAU * phi)
    zk = z.copy()
    out = np.zeros(len(phi))
    for k in range(1, K + 1):
        out += gain(k) * zk.imag / k
        zk *= z
    return out


def pulse(phi, duty, K, gain):
    return saw(phi, K, gain) - saw(phi + duty, K, gain)


def fftfilt(x, fn, pad=4096):
    n = len(x) + pad
    n = 1 << int(np.ceil(np.log2(n)))
    X = np.fft.rfft(x, n)
    f = np.fft.rfftfreq(n, 1 / 44100)
    return np.fft.irfft(X * fn(f), n)[:len(x)]


def hp(fc, o=2):
    return lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * o))


def lpf(fc, o=2):
    return lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * o))


def peak(fc, g, w):
    return lambda f: 1 + g * np.exp(-(np.log2(np.maximum(f, 1e-3) / fc) / w) ** 2)


def chain(*fs):
    def h(f):
        r = np.ones_like(f)
        for q in fs:
            r = r * q(f)
        return r
    return h


def norm(x, p=0.98):
    return x * (p / np.max(np.abs(x)))


def fade(x, ms=4, sr=44100):
    n = int(sr * ms / 1000)
    x = x.copy()
    x[-n:] *= np.linspace(1, 0, n) ** 1.5
    return x


# ---------------------------------------------------------------- pitched material
def osc_sample(N, K, fref, oscs, pre, loop, fc=9000, order=1, res=0., bright=1.5, btau=.05,
               sustain=.75, dtau=.07, attack=.0025, scoop=0.0, stau=.02, drive=0.0):
    """oscs: list of (kind, level, detune_cycles, phase, duty, dutydepth, dutylfo, dutyphase, octave)"""
    n = np.arange(-pre * N, loop * N, dtype=np.float64)
    L = loop * N
    sr = fref * N
    t = (n + pre * N) / sr
    T = pre * N / sr
    w = np.clip(1 - t / T, 0, 1) if pre else np.zeros_like(t)
    fcut = fc * (1 + bright * np.exp(-t / btau) * w)
    sc = np.zeros_like(t)
    if scoop:
        # phase deviation that starts `scoop` semitones low and settles before the loop
        dev = (2 ** (-scoop / 12 * np.exp(-t / stau) * w) - 1) / N
        sc = np.cumsum(dev)
        sc -= sc[-1]
    out = np.zeros(len(n))
    for kind, lev, det, ph, d0, dd, dl, dp, octv in oscs:
        phi = (1 + det / loop) * (n / N + sc) * octv + ph
        KK = max(1, int(K / octv))
        g = lambda k: lp(k * octv * fref, fcut, order, res)
        if kind == 'saw':
            y = saw(phi, KK, g) * 0.64
        elif kind == 'pulse':
            duty = d0 + dd * np.sin(TAU * (dl * n / L + dp))
            y = pulse(phi, duty, KK, g) * 0.5
        elif kind == 'tri':
            z = np.zeros(len(phi))
            for k in range(1, min(KK, 25) + 1, 2):
                z += (-1) ** ((k - 1) // 2) * np.sin(TAU * k * phi) / k ** 2 * lp(k * fref, fcut, order)
            y = z * 0.81
        elif kind == 'sin':
            y = np.sin(TAU * phi)
        out += lev * y
    env = np.minimum(1, t / attack) * (sustain + (1 - sustain) * np.exp(-t / dtau) * w)
    out = out * env
    if drive:
        out = np.tanh(out * drive) / np.tanh(drive)
        out -= out[-loop * N:].mean() * np.minimum(1, t / attack)
    return out


def multizone(name, zones, make, vol=64, pan=128, pre=64, loop=256, rel=8, dur=None, **env):
    """zones: list of (top_note, N, K)   make(N,K,fref,pre,loop)->data"""
    samples, keymap, lo = [], [], 0
    raw = []
    for top, N, K in zones:
        ntop = note(top)
        fref = nfreq(min(ntop - 3, 95))
        if dur:                         # one-shot: same length in seconds in every zone
            pre = int(dur * fref)
        raw.append((make(N, K, fref, pre, loop), N, top))
        keymap += [len(raw) - 1] * (ntop - lo)
        lo = ntop
    keymap += [len(raw) - 1] * (96 - lo)
    pk = max(np.max(np.abs(r[0])) for r in raw)
    for d, N, top in raw:
        lp_ = (pre * N, loop * N) if loop else None
        samples.append(Sample(d * 0.97 / pk, name + ' <' + top, vol, pan, rel_for(N), 0, lp_))
    e = dict(venv=[(0, 64), (1, 64), (1 + rel, 0)], vsus=1, fadeout=0)
    e.update(env)
    return Instrument(name, samples, keymap, **e)


# zone tables: top note, samples per cycle, harmonics (top harmonic stays near 20 kHz)
Z_LEAD = [('F#4', 128, 54), ('B4', 128, 42), ('F#5', 64, 29), ('B5', 64, 22), ('F#6', 32, 15), ('B7', 32, 10)]
Z_SOFT = [('B4', 64, 30), ('B5', 64, 20), ('B7', 32, 10)]
Z_PAD = [('B3', 128, 60), ('F#4', 128, 50), ('B4', 128, 40), ('F#5', 64, 28), ('B7', 64, 20)]


def lead_hero(N, K, f, pre, loop, dk=1.0):
    return osc_sample(N, K, f, [
        ('pulse', .72, 0, .00, .38, .09, 1, .00, 1),
        ('pulse', .46, 1, .37, .33, .10, 1, .45, 1),
        ('saw',   .26, 0, .62, 0, 0, 0, 0, 1),
        ('pulse', .46, 0, .15, .5, .07, 1, .3, .5)], pre, loop,
        fc=10500 * dk, order=1, bright=1.0, btau=.045, sustain=.82, dtau=.06)


def lead_wide(N, K, f, pre, loop, side=0):
    return osc_sample(N, K, f, [
        ('pulse', .66, (-1, 2)[side], (.0, .5)[side], (.30, .42)[side], .09, 1, (.1, .6)[side], 1),
        ('saw',   .36, (0, 1)[side], (.3, .8)[side], 0, 0, 0, 0, 1)], pre, loop,
        fc=10000, order=1, bright=.8, btau=.045, sustain=.85, dtau=.06, attack=.004)


def lead_verse(N, K, f, pre, loop, dk=1.0):
    return osc_sample(N, K, f, [
        ('pulse', .8, 0, .0, .25, .055, 1, .0, 1),
        ('pulse', .34, 1, .3, .125, .02, 1, .5, 1)], pre, loop,
        fc=6500 * dk, order=1, res=.45, bright=1.8, btau=.035, sustain=.78, dtau=.07)


def lead_solo(N, K, f, pre, loop, dk=1.0):
    return osc_sample(N, K, f, [
        ('saw', .75, 0, .0, 0, 0, 0, 0, 1),
        ('saw', .55, 1, .5, 0, 0, 0, 0, 1),
        ('pulse', .30, 0, .2, .5, .08, 1, .2, 1)], pre, loop,
        fc=3600 * dk, order=1, res=.9, bright=1.2, btau=.06, sustain=.8, dtau=.08,
        scoop=.55, stau=.010, drive=1.5)


def lead_soft(N, K, f, pre, loop, dk=1.0):
    return osc_sample(N, K, f, [
        ('tri', .8, 0, 0, 0, 0, 0, 0, 1),
        ('pulse', .20, 1, .2, .5, .1, 1, 0, 1)], pre, loop,
        fc=3800 * dk, order=1, bright=1., btau=.04, sustain=.8, dtau=.08, attack=.006)


def pad(N, K, f, pre, loop, dk=1.0):
    return osc_sample(N, K, f, [
        ('saw', .42, -3, .11, 0, 0, 0, 0, 1),
        ('saw', .50, -1, .43, 0, 0, 0, 0, 1),
        ('saw', .50, +1, .77, 0, 0, 0, 0, 1),
        ('saw', .42, +2, .29, 0, 0, 0, 0, 1)], pre, loop,
        fc=2300 * dk, order=1, bright=.6, btau=.08, sustain=.85, dtau=.1, attack=.012)


def chip_chord(N, K, f, pre, loop, dk=1.0):
    return osc_sample(N, K, f, [
        ('pulse', 1.0, 0, 0, .25, .07, 1, 0, 1)], pre, loop,
        fc=6000 * dk, order=1, bright=1.0, btau=.03, sustain=.6, dtau=.05)


def pluck(cut, tau, duty=.25):
    def f_(N, K, f, pre, loop):
        n = np.arange(pre * N, dtype=float)
        t = n / (f * N)
        env = np.minimum(1, t / .0015) * np.exp(-t / tau)
        fc = cut * (.35 + 1.0 * np.exp(-t / (tau * .45)))
        g = lambda k: lp(k * f, fc, 1, .5)
        y = pulse(n / N, duty + .05 * np.sin(TAU * t * 2.2), K, g) * env
        tail = np.clip((len(n) - n) / (len(n) * .12), 0, 1)
        return y * tail
    return f_


def bell_data(N=64, f=C4 * 4, dur=1.25, soft=1.0):
    n = np.arange(int(dur * f * N), dtype=float)
    ph = n / N
    t = n / (f * N)
    m1 = np.sin(TAU * ph * 2.0) * (2.1 * np.exp(-t / .16) + .35) * soft
    m2 = np.sin(TAU * ph * 7.01) * .55 * np.exp(-t / .035) * soft ** 3
    y = np.sin(TAU * ph + m1 + m2) * np.exp(-t / .38)
    y += .32 * np.sin(TAU * ph * 2 * 1.0015 + .5 * m1) * np.exp(-t / .22)
    y *= np.minimum(1, t / .0012)
    return norm(fade(y, 60, f * N))


def bass(N=512, K=84, cut=(3400, 520), tau=.075, pre=36, loop=1, sub=.1, duty=.27, dd=0., res=1.4, f=C4 / 4,
         drive=1.25, mix=(.55, .60), tilt=.35):
    n = np.arange(-pre * N, loop * N, dtype=float)
    t = (n + pre * N) / (f * N)
    T = pre / f
    w = np.clip(1 - t / T, 0, 1)
    fc = cut[1] + (cut[0] - cut[1]) * np.exp(-t / tau) * w
    g = lambda k: lp(k * f, fc, 2, res) * min(k, 8) ** tilt      # tilt: keep the line readable on small speakers
    d = duty + dd * np.sin(TAU * n / (loop * N))
    # pulse centred on the saw edge: the two stay in quadrature, so no harmonic cancels
    y = mix[0] * pulse(n / N - d / 2, d, K, g) * .5 + mix[1] * saw(n / N, K, g) * .64
    y += sub * np.sin(TAU * n / N - .8)
    env = np.minimum(1, t / .002) * (.8 + .2 * np.exp(-t / .09) * w)
    y = np.tanh(y * env * drive)
    return y - y[-loop * N:].mean() * (1 - np.exp(-t / .006))      # the drive is asymmetric: take its DC out again


# ---------------------------------------------------------------- drums (44.1 kHz at pattern note C-4)
D_REL, D_FINE = 29, -28


def drum(name, x, vol=64, pan=128, bits=16):
    return Instrument(name, [Sample(x, name, vol, pan, D_REL, D_FINE, None, bits=bits)])


def tt(d):
    return np.arange(int(44100 * d)) / 44100


def noise(n):
    return rng.standard_normal(n)


def kick():
    t = tt(.27)
    f = 51 + 62 * np.exp(-t / .036) + 330 * np.exp(-t / .0085)
    y = np.sin(TAU * np.cumsum(f) / 44100) * np.exp(-(t / .135) ** 1.6)
    c = fftfilt(noise(len(t)), chain(hp(1500), peak(3200, 1.2, .7), lpf(9000))) * np.exp(-t / .0032)
    k = np.sin(TAU * np.cumsum(180 + 900 * np.exp(-t / .004)) / 44100) * np.exp(-t / .012)   # beater
    y = np.tanh(2.3 * (y + .25 * k) * np.minimum(1, t / .0005)) + .30 * c / np.max(np.abs(c)) + .14 * k   # click stays on top of the drive
    return norm(fade(y, 25))


def room(x, tau=.07, mix=.25, length=.28, lo=500, hi=6500, pre=.004):
    t = tt(length)
    ir = noise(len(t)) * np.exp(-t / tau) * np.clip(t / pre, 0, 1)
    ir = fftfilt(ir, chain(hp(lo), lpf(hi)))
    ir /= np.sqrt(np.sum(ir ** 2))
    n = len(x) + len(ir)
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    x = np.concatenate([x, np.zeros(n - len(x))])
    return x + mix * y


def snare(clap=False):
    t = tt(.24)
    f = 182 + 150 * np.exp(-t / .012)
    body = np.sin(TAU * np.cumsum(f) / 44100) * np.exp(-t / .055)
    body += .45 * np.sin(TAU * np.cumsum(f * 1.78) / 44100) * np.exp(-t / .03)
    nz = fftfilt(noise(len(t)), chain(hp(1300, 1), peak(4200, .9, .9), lpf(12500)))
    nz /= np.std(nz)
    nz *= .30 * np.exp(-t / .085) + .42 * np.exp(-t / .014)
    y = .85 * body + nz
    if clap:
        cl = np.zeros(len(t))
        for d, a in ((0, .8), (.010, .7), (.021, 1.0)):
            k = int(d * 44100)
            tq = t[:len(t) - k]
            cl[k:] += a * noise(len(tq)) * np.exp(-tq / (.006 if d < .02 else .055))
        cl = fftfilt(cl, chain(hp(700, 2), peak(1500, 1.6, .6), lpf(8500)))
        y = .85 * y + .55 * cl / np.max(np.abs(cl))
    y = room(y, .075, .22 if not clap else .30)
    y = -np.tanh(2.1 * y * np.minimum(1, np.arange(len(y)) / 20))   # opposite polarity to the kick: lower peaks together
    return norm(fade(y, 60))


def metal(n, seed_fs, f0=1.0):
    t = np.arange(n) / 44100
    y = np.zeros(n)
    for k, f in enumerate(seed_fs):
        y += np.sign(np.sin(TAU * f * f0 * t + k))
    return y


HATF = [263 * k for k in (2.0, 3.0, 4.16, 5.43, 6.79, 8.21)]


def hat(dur, tau, bright=6000):
    t = tt(dur)
    m = metal(len(t), HATF, 2.05)
    x = .55 * m / np.std(m) + noise(len(t))
    x = fftfilt(x, chain(hp(bright, 3), peak(8200, .5, .5), lpf(12500, 2)))
    x *= np.exp(-t / tau) * np.minimum(1, t / .0006)
    return norm(fade(x, 5))


def crash(dur=1.7, tau=.42):
    t = tt(dur)
    m = metal(len(t), [f * 1.31 for f in HATF] + [f * 1.93 for f in HATF], 1.7)
    x = .5 * m / np.std(m) + noise(len(t))
    a = fftfilt(x, chain(hp(4200, 2), lpf(15000, 1)))
    b = fftfilt(x, chain(hp(1500, 2), lpf(5200, 1)))
    y = a * np.exp(-t / tau) + .55 * b * np.exp(-t / (tau * .4))
    y *= np.minimum(1, t / .001)
    return norm(fade(y, 250))


def tom():
    t = tt(.34)
    f = C4 / 2 * (1 + .75 * np.exp(-t / .028))
    y = np.sin(TAU * np.cumsum(f) / 44100) * np.exp(-t / .115)
    y += .25 * fftfilt(noise(len(t)), chain(hp(900), lpf(5000))) * np.exp(-t / .012)
    return norm(fade(np.tanh(1.6 * y), 30))


def zap():
    t = tt(.32)
    f = 90 + 3300 * np.exp(-t / .045)
    ph = np.cumsum(f) / 44100
    y = (np.sin(TAU * ph) + .4 * np.sin(TAU * 2 * ph)) * np.exp(-t / .11) * np.minimum(1, t / .001)
    return norm(fade(y, 30))


def subdrop(sr=44100):
    t = np.arange(int(sr * .9)) / sr
    f = 34 + 62 * np.exp(-t / .22)
    y = np.sin(TAU * np.cumsum(f) / sr) * np.exp(-t / .38) * np.minimum(1, t / .004)
    return norm(fade(np.tanh(1.4 * y), 80, sr))


def noise_loop(sec=.75):
    n = int(44100 * sec)
    X = np.fft.rfft(noise(n))
    f = np.fft.rfftfreq(n, 1 / 44100)
    x = np.fft.irfft(X * peak(6500, 3.0, .8)(f) * hp(900, 1)(f) * lpf(14000, 2)(f), n)   # circular = seamless
    return norm(x, .95)
