"""Original sample synthesis for the tune.  Everything is generated from maths."""
import numpy as np
from xm import Sample, Instrument, note_num

SR = 44100.0
rng = np.random.default_rng(2024)

# ---------------------------------------------------------------- helpers
def normalize(x, peak=0.95):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x

def fade_tail(x, ms=4.0):
    n = min(len(x), int(SR * ms / 1000))
    x[-n:] *= np.linspace(1, 0, n)
    return x

def env_exp(n, tau, sr=SR):
    return np.exp(-np.arange(n) / (tau * sr))

def fft_filter(x, resp, sr=SR):
    """Zero-phase spectral shaping: resp(f) -> gain"""
    n = len(x)
    N = 1
    while N < n * 2:
        N *= 2
    X = np.fft.rfft(x, N)
    f = np.fft.rfftfreq(N, 1 / sr)
    y = np.fft.irfft(X * resp(f), N)[:n]
    return y

def bp(lo, hi, order=4):
    def r(f):
        f = np.maximum(f, 1e-3)
        return 1 / np.sqrt(1 + (lo / f) ** (2 * order)) / np.sqrt(1 + (f / hi) ** (2 * order))
    return r

def hp(lo, order=4):
    def r(f):
        f = np.maximum(f, 1e-3)
        return 1 / np.sqrt(1 + (lo / f) ** (2 * order))
    return r

def lp(hi, order=4):
    def r(f):
        return 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return r

def noise(n):
    return rng.uniform(-1, 1, n)

def reslp(k, kc, q=0.707):
    """2-pole resonant low-pass magnitude evaluated at harmonic numbers k."""
    r = k / kc
    return 1.0 / np.sqrt((1 - r * r) ** 2 + (r / q) ** 2)

def room(x, tau, wet, tail, predelay=0.012, lo=250, hi=7000):
    """bake a small synthetic reverb into a one-shot (noise impulse response)"""
    n = len(x) + int(SR * tail)
    m = int(SR * tail)
    t = np.arange(m) / SR
    ir = fft_filter(noise(m), lambda f: bp(lo, hi, 2)(f)) * np.exp(-t / tau)
    pre = int(SR * predelay)
    ir = np.concatenate([np.zeros(pre), ir])
    N = 1
    while N < n + len(ir):
        N *= 2
    y = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:n]
    y *= np.sqrt(np.sum(x ** 2) / (np.sum(y ** 2) + 1e-12))
    out = wet * y
    out[:len(x)] += x
    fade_tail(out, 1000 * tail * 0.35)
    return out

# one-shot tuning: a sample recorded at 44.1 kHz plays natively on note `root`
def oneshot(name, data, root='C-4', volume=64, panning=128):
    rn = note_num(root)
    return Sample(name, data, volume=volume, panning=panning,
                  relnote=29 - (rn - 49), finetune=-28)

def cyc_sample(name, data, period, loop_start, loop_len, volume=64, panning=128):
    """looped wavetable sample with `period` samples per cycle; C-4 = 261.63 Hz"""
    rel = {64: 12, 128: 24, 256: 36}[period]
    return Sample(name, data, volume=volume, panning=panning, relnote=rel, finetune=2,
                  loop_start=loop_start, loop_len=loop_len, loop_type=1)

# ---------------------------------------------------------------- drums
def kick():
    n = int(SR * 0.38)
    t = np.arange(n) / SR
    f = 47 + 105 * np.exp(-t / 0.045) + 240 * np.exp(-t / 0.005)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * (0.66 * np.exp(-t / 0.125) + 0.34 * np.exp(-t / 0.05))
    body += 0.12 * np.sin(2.0 * ph + 0.3) * np.exp(-t / 0.045)        # knock
    body *= np.minimum(1, t / 0.0006)
    click = fft_filter(noise(n), bp(1200, 8000)) * np.exp(-t / 0.003) * 0.75
    x = np.tanh(2.4 * body) / np.tanh(2.4) + click
    x *= np.minimum(1, (n - np.arange(n)) / (SR * 0.05))
    return normalize(x, 0.98)

def snare():
    n = int(SR * 0.36)
    t = np.arange(n) / SR
    tone = (np.sin(2 * np.pi * 186 * t + 1.6 * np.exp(-t / 0.01)) * np.exp(-t / 0.055)
            + 0.6 * np.sin(2 * np.pi * 332 * t) * np.exp(-t / 0.035))
    nz = fft_filter(noise(n), bp(1300, 9500, 2))
    nz = nz / np.max(np.abs(nz))
    nenv = 0.75 * np.exp(-t / 0.09) + 0.25 * np.exp(-t / 0.018)
    x = 0.55 * tone + 1.0 * nz * nenv
    x = np.tanh(1.6 * x) * np.minimum(1, t / 0.0005)
    x *= np.minimum(1, (n - np.arange(n)) / (SR * 0.04))
    return normalize(room(x, 0.085, 0.22, 0.22), 0.95)

def clap():
    n = int(SR * 0.3)
    t = np.arange(n) / SR
    env = np.zeros(n)
    for d in (0.0, 0.011, 0.021):
        i = int(d * SR)
        env[i:] += np.exp(-(t[:n - i]) / 0.006)
    i = int(0.03 * SR)
    env[i:] += 1.1 * np.exp(-t[:n - i] / 0.085)
    nz = fft_filter(noise(n), bp(900, 3800, 3))
    nz2 = fft_filter(noise(n), hp(6000, 2))
    x = (nz / np.max(np.abs(nz)) + 0.25 * nz2 / np.max(np.abs(nz2))) * env
    x = np.tanh(1.3 * x) * np.minimum(1, t / 0.0005)
    x *= np.minimum(1, (n - np.arange(n)) / (SR * 0.04))
    return normalize(room(x, 0.11, 0.3, 0.28), 0.93)

def metal(n, freqs=(205.3, 304.4, 369.6, 522.7, 540.0, 800.0), mult=1.0):
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        # band-limited square via a few odd harmonics
        for k in range(1, 60, 2):
            fk = f * mult * k
            if fk > 19000:
                break
            x += np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) / k
    return x / np.max(np.abs(x))

def hat(length, tau, bright=7500):
    n = int(SR * length)
    t = np.arange(n) / SR
    m = metal(n, mult=1.9)
    nz = noise(n)
    x = 0.55 * m + 0.75 * nz
    x = fft_filter(x, bp(bright, 15500, 3))
    x /= np.max(np.abs(x))
    env = np.exp(-t / tau) * np.minimum(1, t / 0.0008)
    x = x * env
    x *= np.minimum(1, (n - np.arange(n)) / (SR * 0.02))
    return normalize(x, 0.9)

def crash(length=2.4):
    n = int(SR * length)
    t = np.arange(n) / SR
    m = metal(n, freqs=(245, 317, 408, 513, 682, 838), mult=2.6)
    nz = noise(n)
    x = fft_filter(0.45 * m + 0.8 * nz, bp(2500, 13000, 2))
    x /= np.max(np.abs(x))
    env = (0.55 * np.exp(-t / 0.62) + 0.45 * np.exp(-t / 0.12)) * np.minimum(1, t / 0.002)
    x *= env
    fade_tail(x, 300)
    return normalize(x, 0.9)

def rev_crash(length):
    n = int(SR * length)
    t = np.arange(n) / SR
    x = fft_filter(noise(n), bp(3000, 12000, 2))
    x += 0.4 * fft_filter(metal(n, freqs=(245, 317, 408, 513, 682, 838), mult=2.6), bp(2500, 13000, 2))
    x /= np.max(np.abs(x))
    env = np.exp(-(length - t) / 0.42)
    env *= np.minimum(1, t / 0.05)
    x *= env
    x *= np.minimum(1, (n - np.arange(n)) / (SR * 0.012))
    return normalize(x, 0.85)

def riser(length):
    """swept resonant noise plus a rising whistle, for builds"""
    n = int(SR * length)
    t = np.arange(n) / SR
    prog = t / length
    fc = 350 * (7000 / 350) ** (prog ** 1.15)
    src = noise(n)
    out = np.zeros(n)
    low = band = 0.0
    q = 0.22
    for i in range(n):
        f = 2 * np.sin(np.pi * min(fc[i], 9000) / SR)
        low += f * band
        high = src[i] - low - q * band
        band += f * high
        out[i] = band
    out /= np.max(np.abs(out))
    fw = 246.94 * 2 ** (3.0 * prog ** 1.3)          # lands on B, the dominant
    ph = 2 * np.pi * np.cumsum(fw) / SR
    tone = np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.15 * np.sin(3.01 * ph)
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * np.cumsum(4 + 14 * prog ** 2) / SR)
    x = (out * 0.85 + 0.22 * tone) * (prog ** 1.6) * trem
    x *= np.minimum(1, (n - np.arange(n)) / (SR * 0.02))
    return normalize(x, 0.85)

def impact():
    n = int(SR * 2.2)
    t = np.arange(n) / SR
    f = 36 + 70 * np.exp(-t / 0.12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    boom = np.sin(ph) * np.exp(-t / 0.6)
    nz = fft_filter(noise(n), lp(1800, 2)) * np.exp(-t / 0.22)
    nz /= np.max(np.abs(nz))
    x = np.tanh(1.4 * (boom + 0.45 * nz))
    fade_tail(x, 400)
    return normalize(x, 0.92)

def tom():
    """tuned tom; natural pitch C-3 ~ 130 Hz, transpose for fills"""
    n = int(SR * 0.45)
    t = np.arange(n) / SR
    f = 130.8 * (1 + 0.55 * np.exp(-t / 0.035))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / 0.13) + 0.25 * np.sin(1.58 * ph) * np.exp(-t / 0.05)
    x += 0.15 * fft_filter(noise(n), bp(600, 4000, 2)) * np.exp(-t / 0.02) * 4
    x = np.tanh(1.3 * x)
    x *= np.minimum(1, t / 0.0005) * np.minimum(1, (n - np.arange(n)) / (SR * 0.05))
    return normalize(room(x, 0.12, 0.2, 0.25, lo=150, hi=4000), 0.92)

def shaker():
    n = int(SR * 0.09)
    t = np.arange(n) / SR
    x = fft_filter(noise(n), bp(5200, 11000, 3))
    x /= np.max(np.abs(x))
    env = np.minimum(1, t / 0.012) * np.exp(-np.maximum(0, t - 0.012) / 0.018)
    x *= env
    x *= np.minimum(1, (n - np.arange(n)) / (SR * 0.01))
    return normalize(x, 0.8)

# ---------------------------------------------------------------- tonal loops
def bass():
    P = 256
    A = 96 * P          # attack / envelope portion
    Lp = 4 * P          # sustain loop
    N = A + Lp
    n = np.arange(N)
    ph = 2 * np.pi * n / P
    # filter envelope expressed in harmonic numbers, time in samples at ~E2 (21 kHz)
    t = n / 21000.0
    tA = A / 21000.0
    kc = 7.5 + 30 * np.exp(-t / 0.06) + 5 * np.exp(-t / 0.3)
    kc[A:] = 7.5 + 30 * np.exp(-tA / 0.06) + 5 * np.exp(-tA / 0.3)
    amp = 0.78 + 0.22 * np.exp(-t / 0.18)
    amp[A:] = amp[A]
    x = np.zeros(N)
    for k in range(1, 64):
        saw = (2 / np.pi) * ((-1) ** (k + 1)) / k
        sq = (4 / np.pi) / k if k % 2 else 0.0
        coef = 0.65 * saw + 0.35 * sq
        x += coef * reslp(k, kc, q=1.6) * np.sin(k * ph)
    x += 0.38 * np.sin(ph)                     # sub weight
    x *= amp
    x *= np.minimum(1, n / 60.0)
    # gentle saturation keeps it punchy
    x = np.tanh(1.15 * x / np.max(np.abs(x[A:])) * 0.9)
    return cyc_sample('bass', -normalize(x, 0.9), P, A, Lp)   # polarity reinforces the kick on E

def pulse_fourier(ph, duty, H, gain=None):
    """band-limited pulse; duty may be an array (PWM). DC removed."""
    x = np.zeros_like(ph)
    for k in range(1, H + 1):
        a = (2 / (k * np.pi)) * np.sin(np.pi * k * duty)
        g = 1.0 if gain is None else gain(k)
        x += a * g * np.cos(k * (ph - np.pi * duty))
    return x

def saw_fourier(ph, H, gain=None):
    x = np.zeros_like(ph)
    for k in range(1, H + 1):
        g = 1.0 if gain is None else gain(k)
        x += (2 / np.pi) * ((-1) ** (k + 1)) / k * g * np.sin(k * ph)
    return x

def arp_pulse():
    P = 64                  # low relative note: FT2's arpeggio clamps above B-7
    A = 24 * P
    cyc = 192
    Lp = cyc * P
    N = A + Lp
    n = np.arange(N)
    ph = 2 * np.pi * n / P
    lfo = np.sin(2 * np.pi * (n - A) / Lp)
    duty = 0.24 + 0.12 * lfo
    H = 18
    x = pulse_fourier(ph, duty, H, gain=lambda k: 1 / np.sqrt(1 + (k / 14.0) ** 4))
    dec = 0.72 + 0.28 * np.exp(-n / (A / 3.5))
    dec[A:] = 0.72 + 0.28 * np.exp(-A / (A / 3.5))
    x *= dec * np.minimum(1, n / 40.0)
    return cyc_sample('pwm arp', normalize(x, 0.85), P, A, Lp, panning=54)

def lead(H, name, P=128):
    A = 64 * P
    cyc = 256
    Lp = cyc * P
    N = A + Lp
    n = np.arange(N)
    ph1 = 2 * np.pi * n / P
    ph2 = 2 * np.pi * n * (cyc + 1) / Lp            # +1 cycle per loop: chorus
    duty = 0.5 - 0.22 * (0.5 - 0.5 * np.cos(2 * np.pi * (n - A) / Lp)) - 0.06
    bright = np.exp(-n / (A / 4.0))
    bright[A:] = bright[A]
    x = np.zeros(N)
    x1 = np.zeros(N)
    x2 = np.zeros(N)
    for k in range(1, H + 1):
        roll = 1 / np.sqrt(1 + (k / (H * 1.1)) ** 2)
        presence = 1 + (0.45 if H > 12 else 0.15) * min(1.0, max(0, k - 2) / 4.0)
        g = roll * presence * (1 + 0.55 * bright * min(1.0, k / 6.0))
        a = (2 / (k * np.pi)) * np.sin(np.pi * k * duty)
        x1 += a * g * np.cos(k * (ph1 - np.pi * duty))
        x2 += (2 / np.pi) * ((-1) ** (k + 1)) / k * g * np.sin(k * ph2 + 0.3 * k)
    x = 0.80 * x1 + 0.27 * x2 + 0.18 * np.sin(ph1)
    # chip-style octave "ping" on the attack, gone after a few cycles
    ping = sum(np.sin(k * 2 * ph1) / k for k in range(1, H // 2 + 1))
    x += 0.28 * ping * np.exp(-n / (5.0 * P))
    env = 1.0 + 0.25 * np.exp(-n / (A / 3.0))
    env[A:] = env[A]
    x *= env * np.minimum(1, n / 90.0)
    # level is set by the sustain loop; the attack may overshoot it a little
    scale = min(0.85 / np.abs(x[A:]).max(), 0.98 / np.abs(x).max())
    return cyc_sample(name, x * scale, P, A, Lp)

def solo_lead(H, name):
    """resonant saw + octave square, a brighter 'mouthy' solo voice"""
    P = 128
    A = 96 * P
    cyc = 192
    Lp = cyc * P
    N = A + Lp
    n = np.arange(N)
    ph1 = 2 * np.pi * n / P
    ph2 = 2 * np.pi * n * (cyc - 1) / Lp
    t = n / (P * 659.0)          # seconds at E-5
    tA = A / (P * 659.0)
    kc = 4.0 + 9.0 * np.exp(-t / 0.07) + 2.5 * np.minimum(1, t / 0.02)
    kc[A:] = 4.0 + 9.0 * np.exp(-tA / 0.07) + 2.5
    x = np.zeros(N)
    for k in range(1, H + 1):
        g = reslp(k, kc, q=1.8) / np.sqrt(1 + (k / 9.5) ** 4)
        x += (2 / np.pi) * ((-1) ** (k + 1)) / k * g * np.sin(k * ph1)
        if k % 2 == 1:
            x += 0.34 * (4 / np.pi) / k * g * np.sin(k * ph2)
    x *= np.minimum(1, n / 60.0)
    x = np.tanh(1.3 * x / np.max(np.abs(x[A:])))
    return cyc_sample(name, normalize(x, 0.85), P, A, Lp)

def thin_pulse():
    """12.5 % pulse with a lazily detuned twin: the old-console voice for verse two"""
    P = 128
    A = 48 * P
    cyc = 256
    Lp = cyc * P
    N = A + Lp
    n = np.arange(N)
    ph1 = 2 * np.pi * n / P
    ph2 = 2 * np.pi * n * (cyc - 1) / Lp + 1.3
    H = 14
    g = lambda k: 1 / np.sqrt(1 + (k / 5.8) ** 4)
    x = pulse_fourier(ph1, 0.125, H, gain=g) + 0.45 * pulse_fourier(ph2, 0.25, H, gain=g)
    x += 0.22 * np.sin(ph1)
    env = 1.0 + 0.3 * np.exp(-n / (6.0 * P))
    x *= env * np.minimum(1, n / 70.0)
    scale = min(0.85 / np.abs(x[A:]).max(), 0.98 / np.abs(x).max())
    return cyc_sample('thin pulse', x * scale, P, A, Lp)

def soft_lead():
    """rounded triangle 'flute' with a breathy start, for the breakdown"""
    P = 64                  # it plays an arpeggio flourish, so keep the relative note low
    A = 80 * P
    cyc = 256
    Lp = cyc * P
    N = A + Lp
    n = np.arange(N)
    x = np.zeros(N)
    for osc, (m, lvl) in enumerate(((cyc, 1.0), (cyc + 1, 0.32))):
        ph = 2 * np.pi * n * m / Lp + 2.0 * osc
        for k, a in ((1, 1.0), (2, 0.16), (3, -0.13), (4, 0.05), (5, 0.045), (7, -0.018)):
            x += lvl * a * np.sin(k * ph)
    breath = fft_filter(noise(N), bp(2500, 9000, 2), sr=42000)
    breath /= np.abs(breath).max()
    x += 0.5 * breath * np.exp(-n / (9.0 * P)) * np.minimum(1, n / 100.0)
    x += 0.25 * np.sin(4 * np.pi * n / P) * np.exp(-n / (14.0 * P))
    x *= np.minimum(1, n / 250.0) * (1.0 + 0.12 * np.exp(-n / (16.0 * P)))
    scale = min(0.85 / np.abs(x[A:]).max(), 0.98 / np.abs(x).max())
    return cyc_sample('soft lead', x * scale, P, A, Lp)

def pad():
    P = 64
    cyc = 512
    Lp = cyc * P
    A = 7000
    N = A + Lp
    n = np.arange(N)
    x = np.zeros(N)
    for osc, (m, ph0) in enumerate(((cyc, 0.0), (cyc - 2, 2.1), (cyc + 2, 4.3), (cyc + 1, 1.0))):
        ph = 2 * np.pi * n * m / Lp + ph0
        for k in range(1, 22):
            g = (1.0 / k) / np.sqrt(1 + (k / 6.5) ** 4)
            x += g * np.sin(k * ph + 0.7 * k * osc) * (1.0, 0.62, 0.62, 0.45)[osc]
    for m, ph0 in ((2 * cyc + 1, 0.5), (2 * cyc - 3, 2.5)):
        ph = 2 * np.pi * n * m / Lp + ph0
        for k in range(1, 8):
            x += 0.18 / k / np.sqrt(1 + (k / 4) ** 4) * np.sin(k * ph)
    att = np.minimum(1, n / float(A)) ** 1.3
    x *= att
    return cyc_sample('soft pad', normalize(x, 0.8), P, A, Lp)

# ---------------------------------------------------------------- tonal one-shots
def bell():
    n = int(SR * 1.5)
    t = np.arange(n) / SR
    f = 1046.502          # C-6
    parts = ((1.0, 1.0, 0.45), (2.0, 0.42, 0.30), (3.0, 0.20, 0.18), (4.07, 0.16, 0.10),
             (6.3, 0.09, 0.05), (0.5, 0.18, 0.55))
    x = np.zeros(n)
    for r, a, tau in parts:
        x += a * np.sin(2 * np.pi * f * r * t + 0.4 * np.exp(-t / 0.05) * np.sin(2 * np.pi * f * 3.5 * t)) * np.exp(-t / tau)
    x *= np.minimum(1, t / 0.0015)
    fade_tail(x, 250)
    x = room(x, 0.35, 0.33, 0.7, predelay=0.022, lo=500, hi=9000)
    return oneshot('glass bell', normalize(x, 0.8), root='C-6')

def pluck():
    n = int(SR * 0.6)
    t = np.arange(n) / SR
    f = 523.251          # C-5
    x = np.zeros(n)
    for k in range(1, 10):
        a = (1.0 / k ** 0.75) * (1.0 if k % 2 else 0.6)
        x += a * np.sin(2 * np.pi * f * k * t + 0.4 * k * k) * np.exp(-t * (7.0 + 1.1 * k))
    x += 0.35 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.22)
    x *= np.minimum(1, t / 0.0012)
    fade_tail(x, 60)
    x = room(x, 0.2, 0.22, 0.3, predelay=0.018, lo=400, hi=6000)
    return oneshot('chip pluck', normalize(x, 0.85), root='C-5')

# ---------------------------------------------------------------- bank
def build_instruments(bar_seconds):
    ins = []
    def add(name, sample):
        ins.append(Instrument(name, [sample]))
        return len(ins)
    idx = {}
    idx['kick'] = add('kick', oneshot('kick', kick()))
    idx['snare'] = add('snare', oneshot('snare', snare(), panning=124))
    idx['clap'] = add('clap', oneshot('clap', clap(), panning=136))
    idx['chh'] = add('closed hat', oneshot('closed hat', hat(0.09, 0.022), panning=158))
    idx['ohh'] = add('open hat', oneshot('open hat', hat(0.34, 0.11, 6800), panning=150))
    idx['crash'] = add('crash', oneshot('crash', crash(), panning=112))
    idx['bass'] = add('pluck bass', bass())
    idx['arp'] = add('pwm arp', arp_pulse())
    idx['lead'] = add('lead low', lead(20, 'lead low'))
    idx['leadhi'] = add('lead high', lead(10, 'lead high', P=64))
    idx['pad'] = add('soft pad', pad())
    idx['bell'] = add('glass bell', bell())
    idx['pluck'] = add('chip pluck', pluck())
    idx['solo'] = add('solo low', solo_lead(16, 'solo low'))
    idx['solohi'] = add('solo high', solo_lead(9, 'solo high'))
    idx['riser'] = add('riser 2 bars', oneshot('riser', riser(bar_seconds * 2)))
    idx['rev'] = add('reverse crash', oneshot('reverse crash', rev_crash(bar_seconds), panning=144))
    idx['impact'] = add('impact', oneshot('impact', impact()))
    idx['tom'] = add('tom', oneshot('tom', tom(), root='C-4'))
    idx['shaker'] = add('shaker', oneshot('shaker', shaker(), panning=90))
    idx['pulse'] = add('thin pulse', thin_pulse())
    idx['soft'] = add('soft lead', soft_lead())
    echo = arp_pulse()
    echo.name, echo.panning = 'pwm arp echo', 216
    idx['arp2'] = add('pwm arp echo', echo)
    return ins, idx

GREETINGS = ['.', 'L I C E N S E  TO', '      L O O P', '.', 'an original keygen jam',
             'every sample is pure', 'maths, no rips :)', '.', 'press GENERATE and', 'let it loop']
