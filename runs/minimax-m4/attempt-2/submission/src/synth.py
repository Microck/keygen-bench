"""Original sound material for the keygen tune: every sound is synthesised
here from scratch (oscillators, noise, FM, filters) - no external samples."""
import numpy as np

SR = 44100
C4 = 261.6255653005986
RNG = np.random.default_rng(20240607)


def note_freq(n):
    """XM note number (C-0 == 1) -> Hz."""
    return C4 * 2.0 ** ((n - 49) / 12.0)


def lp(fc, order=2):
    return lambda f: 1.0 / np.sqrt(1.0 + (f / fc) ** (2 * order))


def hp(fc, order=2):
    return lambda f: 1.0 / np.sqrt(1.0 + (fc / np.maximum(f, 1e-9)) ** (2 * order))


def bp(lo, hi, order=2):
    a, b = hp(lo, order), lp(hi, order)
    return lambda f: a(f) * b(f)


def fft_filter(x, resp, sr=SR):
    n = len(x)
    N = 1 << int(np.ceil(np.log2(n * 2)))
    X = np.fft.rfft(x, N)
    f = np.fft.rfftfreq(N, 1.0 / sr)
    return np.fft.irfft(X * resp(f), N)[:n]


def per_filter(x, resp, sr=SR):
    """Filter one period of a periodic waveform; result loops seamlessly."""
    L = len(x)
    t = np.tile(x, 4)
    X = np.fft.rfft(t)
    f = np.fft.rfftfreq(4 * L, 1.0 / sr)
    return np.fft.irfft(X * resp(f), 4 * L)[3 * L:4 * L]


def bl_wave(kind, L, k, nh=40, duty=0.5, phase=0.0, tilt=0.0, rolloff=1.0):
    """Band-limited periodic wave with exactly k cycles in L samples."""
    n = np.arange(L)
    ph = (k * n / L + phase) % 1.0
    out = np.zeros(L)
    for h in range(1, nh + 1):
        if kind == 'saw':
            a = (1.0 / h ** rolloff) * np.exp(-tilt * h)
            out += a * np.sin(2 * np.pi * h * ph)
        elif kind == 'pulse':
            a = (2.0 / (h * np.pi)) * np.sin(np.pi * h * duty) * np.exp(-tilt * h)
            out += a * np.cos(2 * np.pi * h * ph)
        elif kind == 'tri':
            if h % 2:
                out += ((-1) ** ((h - 1) // 2)) * (1.0 / h ** 2) * np.sin(2 * np.pi * h * ph)
        elif kind == 'sine':
            if h == 1:
                out += np.sin(2 * np.pi * ph)
    return out


def norm(x, peak=0.9):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x


def fade(x, t_in=0.0, t_out=0.01, sr=SR):
    x = x.copy()
    n = len(x)
    a = int(t_in * sr)
    b = int(t_out * sr)
    if a > 0:
        x[:a] *= np.linspace(0, 1, a)
    if b > 0:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def sweep_filter(raw, fc_t, lo, hi, steps=14, shape=2, sr=SR):
    """Approximate time-varying filter: blend of static FFT filters."""
    fcs = np.geomspace(lo, hi, steps)
    vers = [fft_filter(raw, lp(fc, shape), sr) for fc in fcs]
    idx = np.clip(np.log(np.maximum(fc_t, 1.0) / lo) / np.log(hi / lo), 0, steps - 1.001)
    i0 = np.floor(idx).astype(int)
    fr = idx - i0
    out = np.zeros_like(raw)
    for i in range(steps - 1):
        m = i0 == i
        out[m] = vers[i][m] * (1 - fr[m]) + vers[i + 1][m] * fr[m]
    return out


# ---------------------------------------------------------------- drums
def kick():
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    f = 47 + 115 * np.exp(-t / 0.038) + 260 * np.exp(-t / 0.007)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR)
    env = np.exp(-t / 0.135)
    click = fft_filter(RNG.standard_normal(n) * np.exp(-t / 0.002), hp(3000))
    x = np.tanh(2.3 * (body * env + 0.28 * click))
    x = fft_filter(x, hp(24, 1))                  # remove DC / sub-sonic content
    return norm(fade(x, 0, 0.02), 0.95)


def snare():
    n = int(0.30 * SR)
    t = np.arange(n) / SR
    nz = fft_filter(RNG.standard_normal(n), bp(1300, 12000))
    tone = np.sin(2 * np.pi * np.cumsum(182 + 130 * np.exp(-t / 0.014)) / SR) * np.exp(-t / 0.05)
    x = np.tanh(1.9 * (0.85 * nz * np.exp(-t / 0.072) + 0.75 * tone))
    return norm(fade(x, 0, 0.02), 0.95)


def clap():
    n = int(0.34 * SR)
    t = np.arange(n) / SR
    nz = fft_filter(RNG.standard_normal(n), bp(900, 5000))
    env = np.zeros(n)
    for d in (0.0, 0.012, 0.024):
        m = t >= d
        env[m] += np.exp(-(t[m] - d) / 0.004)
    m = t >= 0.034
    env[m] += 1.3 * np.exp(-(t[m] - 0.034) / 0.08)
    return norm(fade(np.tanh(1.5 * nz * env), 0, 0.02), 0.95)


def _metal(t, freqs):
    return sum(np.sign(np.sin(2 * np.pi * f * t)) for f in freqs) / len(freqs)


def hat(open_=False):
    n = int((0.45 if open_ else 0.085) * SR)
    t = np.arange(n) / SR
    met = _metal(t, (2050, 3070, 4150, 5410, 6630, 8190))
    x = fft_filter(0.75 * RNG.standard_normal(n) + 0.55 * met, hp(7200, 3))
    env = np.exp(-t / (0.105 if open_ else 0.017))
    return norm(fade(x * env, 0, 0.01), 0.9)


def crash():
    n = int(2.3 * SR)
    t = np.arange(n) / SR
    met = _metal(t, (3120, 4170, 5230, 6340, 7560, 9210))
    x = fft_filter(0.8 * RNG.standard_normal(n) + 0.35 * met, bp(2600, 15000))
    env = (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.52)
    return norm(fade(x * env, 0, 0.05), 0.9)


def rev_crash(length=0.42857):
    """Reverse cymbal: exactly `length` seconds, swelling into the downbeat."""
    n = int(length * SR)
    seg = crash()[:n][::-1].copy()
    seg *= np.linspace(0, 1, n) ** 1.2
    return norm(fade(seg, 0.0, 0.003), 0.9)


def tom():
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    f0 = note_freq(37)
    f = f0 * (1 + 0.9 * np.exp(-t / 0.025))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.115)
    x += 0.12 * fft_filter(RNG.standard_normal(n) * np.exp(-t / 0.012), hp(2000))
    return norm(fade(np.tanh(1.6 * x), 0, 0.02), 0.9)


def sub_drop():
    n = int(1.7 * SR)
    t = np.arange(n) / SR
    f = 36 + 95 * np.exp(-t / 0.22)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.5)
    x += 0.35 * fft_filter(RNG.standard_normal(n) * np.exp(-t / 0.09), lp(700))
    x = fft_filter(np.tanh(1.6 * x), hp(22, 1))
    return norm(fade(x, 0, 0.05), 0.9)


# ---------------------------------------------------------------- tonal
def bass():
    """Pluck bass, content pitch C-2."""
    f0 = note_freq(37)
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    raw = np.zeros(n)
    for h in range(1, 100):
        if h * f0 > 17000:
            break
        s = np.sin(2 * np.pi * h * f0 * t)
        raw += s / h
        if h % 2:
            raw += 0.55 * (4 / np.pi) * s / h
    raw += 0.5 * np.sin(2 * np.pi * f0 * t)
    fc_t = 240 + 3000 * np.exp(-t / 0.055)
    x = sweep_filter(raw, fc_t, 150, 7000, steps=16, shape=2)
    return norm(fade(x, 0.0005, 0.03), 0.9)


def lead():
    """Loopable lead: two detuned pulses + saw, content pitch C-5."""
    L = 21588
    a = bl_wave('pulse', L, 256, nh=44, duty=0.30, tilt=0.035)
    b = bl_wave('pulse', L, 257, nh=44, duty=0.30, phase=0.37, tilt=0.035)
    c = bl_wave('saw', L, 256, nh=40, tilt=0.06)
    x = 0.55 * a + 0.45 * b + 0.30 * c
    x = per_filter(x, lp(7200, 2))
    x = np.tanh(2.0 * x / np.abs(x).max())          # gentle saturation: denser, lower crest
    x -= x.mean()                                   # the asymmetric pulse would leave DC behind
    return norm(x, 0.9), 256 * SR / L


def chip_square():
    L = 5397
    x = bl_wave('pulse', L, 64, nh=40, duty=0.5)
    return norm(x, 0.9), 64 * SR / L


def chip_pulse():
    L = 5397
    x = bl_wave('pulse', L, 64, nh=48, duty=0.125)
    return norm(x, 0.9), 64 * SR / L


def pad():
    """Loopable detuned-saw pad, content pitch C-4."""
    L = 21588
    ks = (125, 126, 127, 128, 129, 130, 131)
    x = np.zeros(L)
    for i, k in enumerate(ks):
        x += bl_wave('saw', L, k, nh=30, phase=RNG.random(), tilt=0.03) * (1.0 if i in (2, 3, 4) else 0.7)
    x = per_filter(x, lambda f: lp(3400, 2)(f) * hp(140, 1)(f))
    return norm(x, 0.9), 128 * SR / L


def sub():
    """Loopable sub bass, content pitch C-2."""
    L = 5394
    x = bl_wave('sine', L, 8) + 0.22 * bl_wave('tri', L, 8)
    return norm(x, 0.9), 8 * SR / L


def bell():
    """Additive bell / e-piano hybrid with a clear fundamental, content pitch C-5."""
    f0 = note_freq(61)
    n = int(2.4 * SR)
    t = np.arange(n) / SR
    parts = ((1.0, 1.0, 0.55), (2.0, 0.50, 0.34), (3.0, 0.30, 0.24), (4.0, 0.20, 0.17),
             (5.0, 0.12, 0.12), (6.0, 0.08, 0.09), (7.1, 0.06, 0.05), (9.3, 0.04, 0.03))
    x = np.zeros(n)
    for ratio, amp, dec in parts:
        if f0 * ratio > 20000:
            continue
        x += amp * np.sin(2 * np.pi * f0 * ratio * t + ratio) * np.exp(-t / dec)
    x *= 1 - np.exp(-t / 0.0012)
    return norm(fade(x, 0, 0.05), 0.9)


def riser(length=1.2857, sr=22050):
    n = int(length * sr)
    t = np.arange(n) / sr
    u = t / t[-1]
    nz = RNG.standard_normal(n)
    steps = 12
    fcs = np.geomspace(350, 9000, steps)
    vers = [fft_filter(nz, bp(fc * 0.6, min(fc * 1.7, 10500)), sr) for fc in fcs]
    idx = np.clip(u * (steps - 1), 0, steps - 1.001)
    i0 = np.floor(idx).astype(int)
    fr = idx - i0
    out = np.zeros(n)
    for i in range(steps - 1):
        m = i0 == i
        out[m] = vers[i][m] * (1 - fr[m]) + vers[i + 1][m] * fr[m]
    f = 180 * (9.0 ** u)
    tone = np.sin(2 * np.pi * np.cumsum(f) / sr) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t))
    x = (out / np.abs(out).max()) * u ** 1.25 + 0.30 * tone * u ** 1.5
    return norm(fade(x, 0.01, 0.01, sr), 0.9)


def build_all():
    """Returns {name: (pcm, sr, loop or None, content_freq)}."""
    out = {}
    out['kick'] = (kick(), SR, None, None)
    out['snare'] = (snare(), SR, None, None)
    out['clap'] = (clap(), SR, None, None)
    out['hatc'] = (hat(False), SR, None, None)
    out['hato'] = (hat(True), SR, None, None)
    out['crash'] = (crash(), SR, None, None)
    out['tom'] = (tom(), SR, None, None)
    out['subdrop'] = (sub_drop(), SR, None, None)
    out['revcrash'] = (rev_crash(), SR, None, None)
    out['bass'] = (bass(), SR, None, None)
    out['bell'] = (bell(), SR, None, None)
    out['riser'] = (riser(), 22050, None, None)
    for name, fn, pitch in (('lead', lead, 61), ('chip1', chip_square, 61),
                            ('chip2', chip_pulse, 61), ('pad', pad, 49), ('sub', sub, 37)):
        pcm, f = fn()
        L = len(pcm)
        out[name] = (pcm, SR, (0, L), f)
    return out
