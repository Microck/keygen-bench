"""Original sound material for the keygen tune, synthesised with NumPy."""
import numpy as np

rng = np.random.default_rng(20240607)


def tr(n):
    """Tracker playback rate (Hz) at C-4 for relative note n."""
    return 8363.0 * 2.0 ** (n / 12.0)


def relfine(sr, native_note, cents=0.0):
    """relative note + finetune so that `native_note` plays the sample at `sr`.
    `cents` is the tuning error of the sample data itself (positive = sharp),
    which is compensated here."""
    x = 12.0 * np.log2(sr / 8363.0) - (native_note - 49) - cents / 100.0
    rel = int(round(x))
    ft = int(round((x - rel) * 128.0))
    return rel, ft


def nrm(x, peak=1.0):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def fade(x, n_in=0, n_out=64):
    x = x.copy()
    if n_in:
        x[:n_in] *= np.linspace(0.0, 1.0, n_in)
    if n_out:
        x[-n_out:] *= np.linspace(1.0, 0.0, n_out)
    return x


def fft_filter(x, sr, lo=None, hi=None, order=4):
    """Zero-phase Butterworth-magnitude filter in the frequency domain."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / sr)
    H = np.ones_like(f)
    if lo:
        H *= 1.0 / np.sqrt(1.0 + (lo / np.maximum(f, 1e-9)) ** (2 * order))
    if hi:
        H *= 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * H, len(x))


def lp_roll(f, fc, order=2):
    return 1.0 / np.sqrt(1.0 + (np.asarray(f, dtype=float) / fc) ** (2 * order))


def pulse_amps(duty, K):
    k = np.arange(1, K + 1)
    return (2.0 / (k * np.pi)) * np.sin(k * np.pi * duty)


def saw_amps(K):
    k = np.arange(1, K + 1)
    return (2.0 / np.pi) * ((-1.0) ** (k + 1)) / k


def block(L, sr, cycles, amps):
    """One exactly periodic block: `cycles` fundamental cycles in L samples,
    additive harmonics (band-limited to 0.45*sr)."""
    t = np.arange(L) / sr
    f = cycles * sr / L
    out = np.zeros(L)
    for k, a in enumerate(amps, 1):
        if a == 0.0:
            continue
        if k * f >= 0.45 * sr:
            break
        out += a * np.sin(2 * np.pi * k * f * t)
    return out


def looped(wave, prefix, L, sr, shape):
    """Take an L-periodic waveform, apply the attack shape `shape(t)` to the
    first `prefix` samples and loop the following L samples."""
    n = prefix + L
    reps = int(np.ceil(n / L))
    w = np.tile(wave, reps)[:n]
    env = np.ones(n)
    t = np.arange(prefix) / sr
    env[:prefix] = shape(t)
    return w * env


# ------------------------------------------------------------------ drums
def make_kick():
    sr = tr(24)
    n = int(0.34 * sr)
    t = np.arange(n) / sr
    f = 50 + 140 * np.exp(-t / 0.040) + 240 * np.exp(-t / 0.007)
    body = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.095)
    click = nrm(fft_filter(rng.standard_normal(n), sr, lo=1800, order=2)
                * np.exp(-t / 0.003))
    x = np.tanh(2.0 * (body + 0.16 * click)) / np.tanh(2.0)
    return nrm(fade(x, 0, int(0.04 * sr)))


def make_snare():
    sr = tr(24)
    n = int(0.36 * sr)
    t = np.arange(n) / sr
    f = 176 + 110 * np.exp(-t / 0.016)
    ph = 2 * np.pi * np.cumsum(f) / sr
    tone = np.sin(ph) * np.exp(-t / 0.050)
    tone += 0.30 * np.sin(1.83 * ph) * np.exp(-t / 0.028)
    wires = nrm(fft_filter(rng.standard_normal(n), sr, lo=1900, hi=12000, order=2)
                * np.exp(-t / 0.070))
    body = nrm(fft_filter(rng.standard_normal(n), sr, lo=500, hi=4200, order=2)
               * np.exp(-t / 0.105))
    # clap layer
    cn = nrm(fft_filter(rng.standard_normal(n), sr, lo=950, hi=3600, order=2))
    env = np.zeros(n)
    for d in (0.0, 0.010, 0.021):
        m = t >= d
        env[m] += 0.75 * np.exp(-(t[m] - d) / 0.0042)
    m = t >= 0.028
    env[m] += np.exp(-(t[m] - 0.028) / 0.070)
    clap = cn * env
    x = 0.62 * tone + 0.72 * wires + 0.30 * body + 0.50 * clap
    x = np.tanh(1.5 * x) / np.tanh(1.5)
    return nrm(fade(x, 0, int(0.05 * sr)))


def _metal(n, sr, freqs, lo):
    sq = np.zeros(n)
    t = np.arange(n) / sr
    for f in freqs:
        sq += np.sign(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.283)))
    return nrm(fft_filter(sq, sr, lo=lo, order=2))


def make_hat(decay, length):
    sr = tr(24)
    n = int(length * sr)
    t = np.arange(n) / sr
    nz = nrm(fft_filter(rng.standard_normal(n), sr, lo=7200, order=3))
    mt = _metal(n, sr, [2110, 3170, 4230, 5410, 6790, 8130], 6800)
    x = (0.65 * nz + 0.45 * mt) * np.exp(-t / decay)
    return nrm(fade(x, 0, int(0.01 * sr)))


def make_crash():
    sr = tr(24)
    n = int(1.9 * sr)
    t = np.arange(n) / sr
    nz = nrm(fft_filter(rng.standard_normal(n), sr, lo=2800, hi=15000, order=2))
    mt = _metal(n, sr, [3120, 4270, 5310, 6480, 7830, 9120], 4200)
    env = np.exp(-t / 0.40) + 0.30 * np.exp(-t / 0.07)
    x = (0.70 * nz + 0.40 * mt) * env
    return nrm(fade(x, 0, int(0.15 * sr)))


def make_tom():
    sr = tr(24)
    n = int(0.30 * sr)
    t = np.arange(n) / sr
    f0 = 220.0
    f = f0 * (1.0 + 0.40 * np.exp(-t / 0.028))
    body = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.10)
    nz = nrm(fft_filter(rng.standard_normal(n), sr, lo=900, hi=6000, order=2)
             * np.exp(-t / 0.018))
    x = np.tanh(1.4 * (body + 0.22 * nz))
    return nrm(fade(x, 0, int(0.04 * sr)))


def make_riser(length_s):
    sr = tr(12)
    n = int(length_s * sr)
    t = np.arange(n) / sr
    u = t / t[-1]
    x = np.zeros(n)
    bands = [(300, 700), (700, 1500), (1500, 3200), (3200, 6500), (6500, 12000)]
    for i, (lo, hi) in enumerate(bands):
        c = (i + 0.5) / len(bands)
        w = np.exp(-((u - c) / 0.24) ** 2)
        x += nrm(fft_filter(rng.standard_normal(n), sr, lo=lo, hi=hi, order=2)) * w
    x *= u ** 1.7
    return nrm(fade(x, 64, 160))


# ------------------------------------------------------------------ tonal
def make_bass():
    sr = 22050
    P = 337                      # samples per period -> 65.43 Hz (C-2)
    L = 8 * P
    n = 2 * L
    t = np.arange(n) / sr
    f0 = sr / P
    out = np.zeros(n)
    for k in range(1, 80):
        fk = k * f0
        if fk > 5200:
            break
        a = 0.70 * (2 / np.pi) * ((-1) ** (k + 1)) / k
        if k % 2:
            a += 0.45 * (4 / np.pi) / k
        sus = a * lp_roll(fk, 360.0, 2)
        plk = 1.5 * a * lp_roll(fk, 2800.0, 1) * np.exp(-t * (1.5 * k + 3.5))
        out += (sus + plk) * np.sin(2 * np.pi * fk * t)
    out *= 1.0 - np.exp(-t / 0.0015)
    return nrm(out), (L, L)


def make_arp(sr=None):
    sr = tr(25) if sr is None else sr
    P = int(round(sr / 523.25))  # ~522.7 Hz (C-5)
    f0 = sr / P
    n = int(0.20 * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    for k in range(1, 24):
        fk = k * f0
        if fk > 0.45 * sr:
            break
        a = (2 / (k * np.pi)) * np.sin(k * np.pi * 0.25)
        out += a * np.exp(-t * (0.9 * k + 4.0)) * np.sin(2 * np.pi * fk * t)
    out *= np.exp(-t / 0.055)
    return nrm(fade(out, 12, 200))


def make_pad(freqs, prefix_s=0.07):
    sr = 22050
    L = sr                       # 1 s loop
    blk = np.zeros(L)
    for f in freqs:
        j = int(round(f * L / sr))
        d = max(1, int(round(f * 0.006 * L / sr)))   # ~10 cents detune
        for dj, g in ((-d, 0.50), (0, 0.72), (d, 0.50)):
            fj = (j + dj) * sr / L
            K = int(0.45 * sr / fj)
            a = saw_amps(K) * lp_roll(np.arange(1, K + 1) * fj, 1900.0, 2)
            blk += g * block(L, sr, j + dj, a)
    prefix = int(prefix_s * sr)

    def shape(t):
        return 0.5 - 0.5 * np.cos(np.pi * t / t[-1])

    return nrm(looped(blk, prefix, L, sr, shape)), (prefix, L)


def make_stab():
    sr = 22050
    P = 84                       # 262.5 Hz (C-4)
    f0 = sr / P
    n = int(0.40 * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    for k in range(1, 40):
        fk = k * f0
        if fk > 7500:
            break
        a = 0.6 * (2 / np.pi) * ((-1) ** (k + 1)) / k
        a += 0.5 * (2 / (k * np.pi)) * np.sin(k * np.pi * 0.40)
        out += a * np.exp(-t * (2.4 * k + 3.0)) * np.sin(2 * np.pi * fk * t)
    out *= np.exp(-t / 0.13)
    return nrm(fade(out, 10, 300))


def make_lead(fc_sus=4300.0, fc_atk=9500.0, duty=0.30, sub=0.22, detune=True):
    sr = 22050
    P = 42                       # 525 Hz (C-5)
    L = 16 * P
    prefix = int(0.09 * sr)
    n = prefix + L
    t = np.arange(n) / sr
    e = (np.exp(-t / 0.024) - np.exp(-prefix / sr / 0.024)) / \
        (1.0 - np.exp(-prefix / sr / 0.024))
    oscs = ((16, 0.60), (17, 0.42), (15, 0.42)) if detune else ((16, 1.0),)
    w = np.zeros(n)
    for cyc, g in oscs:
        f = cyc * sr / L
        K = int(0.45 * sr / f)
        k = np.arange(1, K + 1)
        base = pulse_amps(duty, K)
        a_sus = base * lp_roll(k * f, fc_sus, 2)
        a_atk = base * lp_roll(k * f, fc_atk, 1)
        for i in range(K):
            if a_sus[i] == 0 and a_atk[i] == 0:
                continue
            w += g * (a_sus[i] + a_atk[i] * e) * np.sin(2 * np.pi * (i + 1) * f * t)
    w += sub * np.sin(2 * np.pi * (8 * sr / L) * t)

    def shape(tt):
        s = 0.84 + 0.16 * (np.exp(-tt / 0.05) - np.exp(-prefix / sr / 0.05)) / \
            (1.0 - np.exp(-prefix / sr / 0.05))
        return s * (1.0 - np.exp(-tt / 0.003))

    return nrm(looped(w, prefix, L, sr, shape)), (prefix, L)


def make_lead2():
    """Softer detuned saw lead used for harmonies (native C-5)."""
    sr = 22050
    P = 42
    L = 16 * P
    prefix = int(0.08 * sr)
    n = prefix + L
    t = np.arange(n) / sr
    e = (np.exp(-t / 0.03) - np.exp(-prefix / sr / 0.03)) / \
        (1.0 - np.exp(-prefix / sr / 0.03))
    w = np.zeros(n)
    for cyc, g in ((16, 0.55), (17, 0.40), (15, 0.40), (8, 0.30)):
        f = cyc * sr / L
        K = int(0.45 * sr / f)
        k = np.arange(1, K + 1)
        base = saw_amps(K)
        a_sus = base * lp_roll(k * f, 2600.0, 2)
        a_atk = base * lp_roll(k * f, 6000.0, 1)
        for i in range(K):
            w += g * (a_sus[i] + a_atk[i] * e) * np.sin(2 * np.pi * (i + 1) * f * t)

    def shape(tt):
        s = 0.86 + 0.14 * (np.exp(-tt / 0.05) - np.exp(-prefix / sr / 0.05)) / \
            (1.0 - np.exp(-prefix / sr / 0.05))
        return s * (1.0 - np.exp(-tt / 0.006))

    return nrm(looped(w, prefix, L, sr, shape)), (prefix, L)


def make_bell():
    sr = 22050
    f0 = 523.25
    n = int(1.1 * sr)
    t = np.arange(n) / sr
    idx = 2.1 * np.exp(-t / 0.11) + 0.22
    x = np.sin(2 * np.pi * f0 * t + idx * np.sin(2 * np.pi * f0 * 3.5 * t))
    x += 0.28 * np.sin(2 * np.pi * f0 * 2 * t
                       + 0.7 * np.exp(-t / 0.07) * np.sin(2 * np.pi * f0 * 7.0 * t))
    x *= np.exp(-t / 0.28)
    return nrm(fade(x, 20, 2000))


def make_pad_oneshot(freqs, length_s=3.2, hold_s=1.9):
    """Triad pad: 70 ms attack, hold, long cosine release baked into the data."""
    sr = 22050
    L = sr
    blk = np.zeros(L)
    for f in freqs:
        j = int(round(f * L / sr))
        d = max(1, int(round(f * 0.006 * L / sr)))
        for dj, g in ((-d, 0.50), (0, 0.72), (d, 0.50)):
            fj = (j + dj) * sr / L
            K = int(0.45 * sr / fj)
            a = saw_amps(K) * lp_roll(np.arange(1, K + 1) * fj, 1900.0, 2)
            blk += g * block(L, sr, j + dj, a)
    n = int(length_s * sr)
    w = np.tile(blk, int(np.ceil(n / L)))[:n]
    t = np.arange(n) / sr
    env = np.ones(n)
    att = int(0.07 * sr)
    env[:att] = 0.5 - 0.5 * np.cos(np.pi * np.arange(att) / att)
    rel = np.clip((t - hold_s) / (length_s - hold_s), 0.0, 1.0)
    env *= 0.5 + 0.5 * np.cos(np.pi * rel)
    return nrm(w * env)


def _lead_env(n, sr, hold_s, length_s, attack_tau=0.003, decay_tau=0.05, sus=0.84):
    t = np.arange(n) / sr
    env = sus + (1.0 - sus) * np.exp(-t / decay_tau)
    env *= 1.0 - np.exp(-t / attack_tau)
    rel = np.clip((t - hold_s) / (length_s - hold_s), 0.0, 1.0)
    env *= 0.5 + 0.5 * np.cos(np.pi * rel)
    return env


def make_lead_oneshot(fc_sus=5000.0, fc_atk=9500.0, duty=0.30, sub=0.22, length_s=1.7, hold_s=1.05):
    """Pulse lead (native C-5) with a brightness decay; no loop, the tail
    fades out by itself so notes can simply be left to ring."""
    sr = tr(25)                   # 35458 Hz
    P = 68                        # 521.4 Hz (C-5, -6 cents)
    L = 512 * P                   # +-1 cycle = +-3.4 cents of detune, ~1 Hz beat
    n = int(length_s * sr)
    t = np.arange(n) / sr
    e = np.exp(-t / 0.024)
    w = np.zeros(n)
    for cyc, g in ((512, 0.60), (513, 0.40), (511, 0.40)):
        f = cyc * sr / L
        K = int(0.45 * sr / f)
        k = np.arange(1, K + 1)
        base = pulse_amps(duty, K)
        a_sus = base * lp_roll(k * f, fc_sus, 2)
        a_atk = base * lp_roll(k * f, fc_atk, 1)
        for i in range(K):
            if a_sus[i] == 0 and a_atk[i] == 0:
                continue
            w += g * (a_sus[i] + a_atk[i] * e) * np.sin(2 * np.pi * (i + 1) * f * t)
    w += sub * np.sin(2 * np.pi * (256 * sr / L) * t)
    return nrm(w * _lead_env(n, sr, hold_s, length_s))


def make_lead2_oneshot(length_s=1.7, hold_s=1.05, fc_sus=2600.0, fc_atk=6000.0):
    """Softer detuned saw lead used for harmonies (native C-5)."""
    sr = tr(25)
    P = 68
    L = 512 * P
    n = int(length_s * sr)
    t = np.arange(n) / sr
    e = np.exp(-t / 0.03)
    w = np.zeros(n)
    for cyc, g in ((512, 0.55), (513, 0.38), (511, 0.38), (256, 0.30)):
        f = cyc * sr / L
        K = int(0.45 * sr / f)
        k = np.arange(1, K + 1)
        base = saw_amps(K)
        a_sus = base * lp_roll(k * f, fc_sus, 2)
        a_atk = base * lp_roll(k * f, fc_atk, 1)
        for i in range(K):
            w += g * (a_sus[i] + a_atk[i] * e) * np.sin(2 * np.pi * (i + 1) * f * t)
    return nrm(w * _lead_env(n, sr, hold_s, length_s, attack_tau=0.006, sus=0.86))
