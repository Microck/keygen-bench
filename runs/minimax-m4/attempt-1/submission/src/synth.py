"""Sound material for the keygen tune: everything is synthesised from scratch with NumPy."""
import numpy as np

SR = 44100
TAU = 2 * np.pi


def _t(dur):
    return np.arange(int(round(dur * SR))) / SR


def fade(x, fin=0.001, fout=0.01):
    x = np.array(x, dtype=np.float64)
    n = len(x)
    a = min(n, max(1, int(fin * SR)))
    b = min(n, max(1, int(fout * SR)))
    x[:a] *= np.linspace(0.0, 1.0, a)
    x[n - b:] *= np.linspace(1.0, 0.0, b)
    return x


def normalize(x, peak=0.9):
    m = np.max(np.abs(x))
    return x if m <= 0 else x * (peak / m)


def shaped_noise(n, lo, hi, seed, slope=0.0):
    """White noise band-limited to [lo, hi] Hz with smooth edges (zero-phase FFT shaping)."""
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    g = np.ones_like(f)
    if lo > 0:
        g *= 1.0 / (1.0 + (lo / np.maximum(f, 1e-9)) ** 6)
    if hi > 0:
        g *= 1.0 / (1.0 + (f / hi) ** 6)
    if slope:
        g *= (np.maximum(f, 20.0) / 1000.0) ** slope
    y = np.fft.irfft(X * g, n)
    return y / (np.max(np.abs(y)) + 1e-12)


def reverb(x, decay=0.12, length=0.3, wet=0.2, seed=7, lo=300, hi=7000):
    n = int(length * SR)
    ir = shaped_noise(n, lo, hi, seed) * np.exp(-_t(length) / decay)
    ir[: int(0.004 * SR)] = 0.0
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-12
    m = len(x) + n - 1
    N = 1 << int(np.ceil(np.log2(m)))
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[: len(x)]
    return x + wet * y


def additive(f0, dur, amps, decays=None, phases=None, fmax=15000.0, exact_period=None):
    """Sum of harmonics. amps(k)->amplitude. decays(k)->1/s. exact_period: make f0 = n/period*SR."""
    if exact_period is not None:
        n = int(round(f0 * exact_period / SR))
        f0 = n * SR / exact_period
    t = _t(dur)
    out = np.zeros_like(t)
    kmax = int(min(fmax, 0.45 * SR) // f0)
    for k in range(1, kmax + 1):
        a = amps(k)
        if abs(a) < 1e-6:
            continue
        e = np.exp(-t * decays(k)) if decays else 1.0
        ph = phases(k) if phases else 0.0
        out += a * e * np.sin(TAU * k * f0 * t + ph)
    return out


def pulse_amp(p):
    return lambda k: (2.0 / (k * np.pi)) * np.sin(k * np.pi * p)


def saw_amp():
    return lambda k: (2.0 / (k * np.pi)) * (1 if k % 2 else -1)


def tri_amp():
    return lambda k: (8.0 / (np.pi ** 2 * k * k)) * (1 if k % 4 == 1 else (-1 if k % 4 == 3 else 0))


def square_amp():
    return lambda k: (4.0 / (k * np.pi)) if k % 2 else 0.0


# ---------------------------------------------------------------- drums
def kick(dur=0.42):
    t = _t(dur)
    f = 52.0 + 150.0 * np.exp(-t / 0.034) + 280.0 * np.exp(-t / 0.005)
    ph = TAU * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.095) + 0.32 * np.sin(2 * ph) * np.exp(-t / 0.04)
    click = shaped_noise(len(t), 1500, 9000, 11) * np.exp(-t / 0.0035) * 0.4
    x = np.tanh(1.7 * (body + click))
    return fade(normalize(x, 0.95), 0.0004, 0.04)


def snare(dur=0.34):
    t = _t(dur)
    f = 172.0 + 85.0 * np.exp(-t / 0.010)
    body = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / 0.055)
    nz = shaped_noise(len(t), 1700, 12000, 23) * np.exp(-t / 0.075)
    snap = shaped_noise(len(t), 3000, 13000, 29) * np.exp(-t / 0.012)
    x = 0.5 * body + 0.9 * nz + 0.45 * snap
    x = reverb(x, decay=0.07, length=0.22, wet=0.18, seed=31)
    x = np.tanh(1.5 * x)
    return fade(normalize(x, 0.92), 0.0003, 0.03)


def clap(dur=0.3):
    t = _t(dur)
    nz = shaped_noise(len(t), 900, 4200, 41)
    env = np.zeros_like(t)
    for d in (0.0, 0.011, 0.022, 0.034):
        m = t >= d
        env[m] += np.exp(-(t[m] - d) / 0.006)
    m = t >= 0.034
    env[m] += 0.9 * np.exp(-(t[m] - 0.034) / 0.07)
    x = nz * env
    x = reverb(x, decay=0.09, length=0.25, wet=0.25, seed=43)
    return fade(normalize(np.tanh(1.3 * x), 0.9), 0.0003, 0.03)


def hat(decay=0.014, dur=0.09, seed=51):
    t = _t(dur)
    nz = shaped_noise(len(t), 6500, 15000, seed)
    # inharmonic metallic partials
    metal = np.zeros_like(t)
    for f in (4217.0, 5311.0, 6373.0, 7411.0, 8629.0, 10301.0, 11923.0):
        metal += np.sign(np.sin(TAU * f * t + f))
    metal = shaped_noise(0, 0, 0, 0) if False else metal
    metal = np.fft.irfft(np.fft.rfft(metal) * (1.0 / (1.0 + (np.fft.rfftfreq(len(t), 1.0 / SR) / 14000.0) ** 6)), len(t))
    x = (0.8 * nz + 0.12 * metal) * np.exp(-t / decay)
    return fade(normalize(x, 0.9), 0.0002, 0.01)


def open_hat(dur=0.55):
    return hat(decay=0.11, dur=dur, seed=57)


def crash(dur=2.2):
    t = _t(dur)
    nz = shaped_noise(len(t), 2200, 15000, 61)
    nz2 = shaped_noise(len(t), 6000, 15000, 67)
    metal = np.zeros_like(t)
    for f in (3113.0, 4271.0, 5387.0, 6553.0, 7919.0, 9377.0, 11113.0):
        metal += np.sin(TAU * f * t + f * 0.37)
    env = 0.75 * np.exp(-t / 0.55) + 0.25 * np.exp(-t / 0.09)
    x = (nz * 0.9 + nz2 * 0.5 + metal * 0.06) * env
    x = reverb(x, decay=0.5, length=1.0, wet=0.12, seed=71)
    return fade(normalize(x, 0.9), 0.0005, 0.3)


def tom(dur=0.45):
    t = _t(dur)
    f = 205.0 + 150.0 * np.exp(-t / 0.028)
    body = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / 0.15)
    click = shaped_noise(len(t), 1200, 8000, 81) * np.exp(-t / 0.006) * 0.3
    x = np.tanh(1.4 * (body + click))
    return fade(normalize(x, 0.9), 0.0004, 0.05)


def riser(dur=2.38):
    """Noise sweep rising into the next downbeat."""
    t = _t(dur)
    n = len(t)
    nz = shaped_noise(n, 300, 16000, 91)
    # time-varying band emphasis via crossfading 5 static bands
    bands = [(300, 900), (700, 2000), (1500, 4200), (3200, 8500), (6500, 15000)]
    pos = (t / dur) ** 1.3 * (len(bands) - 1)
    x = np.zeros(n)
    for i, (lo, hi) in enumerate(bands):
        w = np.clip(1.0 - np.abs(pos - i), 0.0, 1.0)
        x += w * shaped_noise(n, lo, hi, 100 + i)
    amp = (t / dur) ** 2.2
    x = x * amp
    x = np.tanh(1.2 * x)
    return fade(normalize(x, 0.9), 0.01, 0.012)


def revcrash(dur=1.88):
    c = crash(dur)
    return fade(c[::-1].copy(), 0.02, 0.004)


# ---------------------------------------------------------------- tonal
def bass(dur=1.2, f0=130.8128):
    t = _t(dur)

    def amps(k):
        return 0.75 * (1.0 / k) * (1 if k % 2 else 0.8) + 0.35 * (2.0 / (k * np.pi)) * np.sin(k * np.pi * 0.42)

    def dec(k):
        return 0.6 + 0.9 * k

    x = additive(f0, dur, amps, dec, fmax=6500.0)
    x += 0.5 * np.sin(TAU * f0 * t)          # solid fundamental
    x += 0.18 * np.sin(TAU * 2 * f0 * t + 0.3)
    amp = (1.0 - np.exp(-t / 0.0015)) * (0.35 + 0.65 * np.exp(-t / 0.5))
    x = np.tanh(1.3 * x * amp / 1.6)
    return fade(normalize(x, 0.92), 0.0005, 0.08)


def pluck(dur=0.42, f0=523.2511, duty=0.0):
    """Bright plucked arpeggio voice (saw or pulse)."""
    if duty > 0:
        amps = pulse_amp(duty)
    else:
        amps = saw_amp()
    x = additive(f0, dur, amps, lambda k: 4.0 + 1.7 * k, fmax=9000.0)
    t = _t(dur)
    x *= np.exp(-t / 0.11)
    x += 0.25 * np.sin(TAU * f0 * t) * np.exp(-t / 0.07)
    return fade(normalize(x, 0.9), 0.0008, 0.03)


def lead(dur=2.6, f0=523.2511, voices=((0, 1.0), (2, 0.55), (-3, 0.5)), p=0.27, bright=1.0):
    """Sustained pulse lead with slow chorus. voices: (Hz offset, gain) with integer offsets."""
    t = _t(dur)
    x = np.zeros_like(t)
    for off, g in voices:
        f = f0 + off
        x += g * additive(f, dur, lambda k: pulse_amp(p)(k) * (1.0 / (1.0 + (k * f / (5200.0 * bright)) ** 4)),
                         None, fmax=13000.0)
    x += 0.35 * additive(f0 - 1, dur, lambda k: saw_amp()(k) * (1.0 / (1.0 + (k * f0 / 3800.0) ** 4)), None, fmax=9000.0)
    amp = (1.0 - np.exp(-t / 0.003)) * (0.62 + 0.38 * np.exp(-t / 0.35))
    x = np.tanh(1.1 * x * amp)
    return fade(normalize(x, 0.9), 0.001, 0.25)


def chip(dur=1.6, f0=523.2511):
    """Plain square-wave 'chip' voice for the solo."""
    t = _t(dur)
    x = additive(f0, dur, lambda k: square_amp()(k) * (1.0 / (1.0 + (k * f0 / 9000.0) ** 4)), None, fmax=13000.0)
    x += 0.22 * additive(2 * f0, dur, lambda k: pulse_amp(0.25)(k) * (1.0 / (1.0 + (k * 2 * f0 / 9000.0) ** 4)), None, fmax=13000.0)
    amp = (1.0 - np.exp(-t / 0.0015)) * (0.7 + 0.3 * np.exp(-t / 0.25))
    return fade(normalize(x, 0.88), 0.0008, 0.15)


def bell(dur=1.5, f0=523.2511):
    """Two-operator FM bell."""
    t = _t(dur)
    idx = 2.6 * np.exp(-t / 0.16) + 0.35
    x = np.sin(TAU * f0 * t + idx * np.sin(TAU * f0 * 3.5 * t)) * np.exp(-t / 0.42)
    x += 0.4 * np.sin(TAU * f0 * 2.0 * t + 1.2 * np.exp(-t / 0.1) * np.sin(TAU * f0 * 2.76 * t)) * np.exp(-t / 0.22)
    x += 0.2 * np.sin(TAU * f0 * t) * np.exp(-t / 0.6)
    x = reverb(x, decay=0.25, length=0.6, wet=0.15, seed=111, lo=500, hi=6000)
    return fade(normalize(x, 0.9), 0.0008, 0.2)


def pad(dur=3.6, f0=261.6256, seed=0, detune=(-5, -3, -1, 0, 2, 4), cutoff=2400.0):
    """Warm detuned-saw pad, slow attack, gentle movement."""
    t = _t(dur)
    rng = np.random.default_rng(200 + seed)
    x = np.zeros_like(t)
    for i, off in enumerate(detune):
        f = f0 + off
        ph0 = rng.uniform(0, TAU)
        lfo = 1.0 + 0.18 * np.sin(TAU * (0.31 + 0.17 * i) * t + rng.uniform(0, TAU))
        x += additive(f, dur, lambda k: saw_amp()(k) * (1.0 / (1.0 + (k * f / cutoff) ** 3)),
                      None, phases=lambda k: ph0 * k, fmax=7000.0) * lfo
    x += 0.5 * np.sin(TAU * f0 * t) + 0.25 * np.sin(TAU * f0 * 0.5 * t + 1.0)
    amp = (1.0 - np.exp(-t / 0.09)) * (0.72 + 0.28 * np.exp(-t / 1.1))
    x = x * amp
    return fade(normalize(x, 0.85), 0.004, 0.5)


def subdrop(dur=1.2):
    t = _t(dur)
    f = 38.0 + 70.0 * np.exp(-t / 0.18)
    x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / 0.4)
    return fade(normalize(np.tanh(1.5 * x), 0.9), 0.001, 0.2)
