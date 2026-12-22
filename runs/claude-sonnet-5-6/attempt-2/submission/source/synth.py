"""Original sample synthesis for 'crack of dawn' (all waveforms generated here)."""
import numpy as np
from xmlib import Sample, note_num

rng = np.random.default_rng(1337)
C4_HZ = 8363.0 / 32          # XM 'C-4' pitch used consistently by every sample
R_DRUM = 44100
R_HI = 8363 * 8              # 66904 Hz
R_MID = 8363 * 4             # 33452 Hz
R_LOW = 8363 * 2             # 16726 Hz


def hz(note):
    return C4_HZ * 2 ** ((note - 49) / 12)


def norm(x, peak=0.98):
    return x * (peak / np.max(np.abs(x)))


def fade_out(x, n):
    x = x.copy()
    x[-n:] *= np.linspace(1, 0, n) ** 1.5
    return x


def filt(x, sr, lo=None, hi=None, order=4):
    """smooth zero-phase band filter (apply to stationary noise BEFORE enveloping)"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr) + 1e-9
    H = np.ones_like(f)
    if lo:
        H /= np.sqrt(1 + (lo / f) ** (2 * order))
    if hi:
        H /= np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * H, len(x))


def noise(n):
    return rng.uniform(-1, 1, n)


def tline(dur, sr):
    return np.arange(int(dur * sr)) / sr


def room(x, sr, amount=0.2, tau=0.07, predelay=0.011, tail=0.22, hi=7000, seed=7):
    """bake a small room into a one-shot: convolution with decaying filtered noise"""
    r = np.random.default_rng(seed)
    t = tline(tail, sr)
    ir = filt(r.uniform(-1, 1, len(t)), sr, lo=250, hi=hi) * np.exp(-t / tau)
    ir = np.concatenate([np.zeros(int(predelay * sr)), ir])
    ir /= np.sqrt(np.sum(ir ** 2))
    n = len(x) + len(ir)
    wet = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    out = np.concatenate([x, np.zeros(len(ir))]) + amount * wet
    return fade_out(norm(out), int(0.25 * len(ir)))


# ---------------------------------------------------------------- drums
def kick():
    sr = R_DRUM
    t = tline(0.34, sr)
    f = 46.25 + 130 * np.exp(-t / 0.030) + 500 * np.exp(-t / 0.0025)    # settles on F#1
    ph = np.cumsum(f) / sr
    amp = (1 - np.exp(-t / 0.0004)) * (0.35 * np.exp(-t / 0.05) + 0.65 * np.exp(-t / 0.17))
    body = np.sin(2 * np.pi * ph) * amp
    click = filt(noise(len(t)), sr, lo=2000, hi=8000) * np.exp(-t / 0.0025)
    knock = np.sin(2 * np.pi * np.cumsum(180 + 320 * np.exp(-t / 0.006)) / sr) * np.exp(-t / 0.014)
    x = np.tanh(2.0 * (body + 0.55 * click + 0.34 * knock))
    return fade_out(norm(x), 900)


def snare():
    sr = R_DRUM
    t = tline(0.30, sr)
    f = 185 + 110 * np.exp(-t / 0.012)
    tone = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.055)
    tone2 = np.sin(2 * np.pi * np.cumsum(f * 1.78) / sr) * np.exp(-t / 0.035)
    n1 = filt(noise(len(t)), sr, lo=1400, hi=9500)
    n2 = filt(noise(len(t)), sr, lo=4000)
    env = (1 - np.exp(-t / 0.0006)) * (0.7 * np.exp(-t / 0.045) + 0.3 * np.exp(-t / 0.14))
    x = 0.55 * tone + 0.22 * tone2 + 1.25 * n1 * env + 0.45 * n2 * np.exp(-t / 0.09)
    x = np.tanh(1.5 * x)
    return room(fade_out(norm(x), 1500), sr, amount=0.20, tau=0.06)


def clap():
    sr = R_DRUM
    t = tline(0.30, sr)
    n = filt(noise(len(t)), sr, lo=900, hi=4200, order=3) + 0.3 * filt(noise(len(t)), sr, lo=5000)
    env = np.zeros_like(t)
    for i, t0 in enumerate([0.0, 0.0095, 0.0195]):
        m = t >= t0
        env[m] = np.maximum(env[m], np.exp(-(t[m] - t0) / 0.0045) * (0.8 + 0.1 * i))
    m = t >= 0.028
    env[m] = np.maximum(env[m], np.exp(-(t[m] - 0.028) / 0.075))
    x = np.tanh(2.2 * n * env)
    return room(fade_out(norm(x), 1500), sr, amount=0.30, tau=0.08, tail=0.3)


def metal(t, mult):
    freqs = [205.3, 304.4, 369.6, 522.7, 540.0, 800.0]
    return sum(np.sign(np.sin(2 * np.pi * f * mult * t + i)) for i, f in enumerate(freqs)) / 6


def hat(dur, tau, attack=0.0003):
    sr = R_DRUM
    t = tline(dur, sr)
    x = filt(0.7 * metal(t, 7.3) + 0.8 * noise(len(t)), sr, lo=6000, order=4)
    env = (1 - np.exp(-t / attack)) * np.exp(-t / tau)
    return fade_out(norm(x * env), min(600, len(t) // 4))


def shaker():
    sr = R_DRUM
    t = tline(0.11, sr)
    x = filt(noise(len(t)), sr, lo=4800, hi=12500, order=3)
    env = np.minimum(t / 0.016, 1.0) * np.exp(-np.maximum(t - 0.016, 0) / 0.028)
    return fade_out(norm(x * env), 400)


def crash(dur=2.4, sr=R_MID):
    t = tline(dur, sr)
    x = 0.55 * metal(t, 5.1) + 0.35 * metal(t, 8.9) + noise(len(t))
    x = filt(x, sr, lo=3200, order=3)
    env = (1 - np.exp(-t / 0.002)) * (0.5 * np.exp(-t / 0.12) + 0.5 * np.exp(-t / 0.75))
    return fade_out(norm(x * env), int(0.3 * sr))


def rev_crash(dur, sr=R_MID):
    t = tline(dur, sr)
    x = 0.5 * metal(t, 5.7) + noise(len(t))
    x = filt(x, sr, lo=3500, order=3)
    u = t / dur
    env = (u ** 2.2) * np.minimum((1 - u) / 0.004, 1)
    return norm(x * env, 0.9)


def tom(base=123.47):          # B2; fill notes then land on F#, D, B, F#
    sr = R_DRUM
    t = tline(0.34, sr)
    f = base * (1 + 0.9 * np.exp(-t / 0.028))
    x = np.sin(2 * np.pi * np.cumsum(f) / sr) * (1 - np.exp(-t / 0.0006)) * np.exp(-t / 0.13)
    x += 0.25 * filt(noise(len(t)), sr, lo=800, hi=6000) * np.exp(-t / 0.025)
    return room(fade_out(norm(np.tanh(1.7 * x)), 1500), sr, amount=0.22, tau=0.07)


def svf_sweep(x, sr, fc, q):
    """state variable band-pass with per-sample cutoff"""
    low = band = 0.0
    out = np.empty_like(x)
    g = 2 * np.sin(np.pi * np.minimum(fc, sr / 6.5) / sr)
    for i in range(len(x)):
        low += g[i] * band
        high = x[i] - low - q * band
        band += g[i] * high
        out[i] = band
    return out


def riser(dur, sr=R_MID):
    t = tline(dur, sr)
    u = t / dur
    fc = 300 * (5000 / 300) ** (u ** 1.3)
    n = svf_sweep(noise(len(t)), sr, fc, 0.35)
    f = 123.47 * 8 ** (u ** 1.5)          # B2 -> B5
    ph = np.cumsum(f) / sr
    tone = sum(np.sin(2 * np.pi * k * ph + 0.3 * k) / k for k in range(1, 6))
    tone *= 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(8 + 24 * u ** 2) / sr)   # accelerating tremolo
    x = norm(n, 1.0) * 0.75 + 0.28 * tone
    env = (u ** 1.8) * np.minimum((1 - u) / 0.01, 1)
    return norm(x * env, 0.95)


def impact(sr=R_MID):
    t = tline(2.2, sr)
    f = 46.25 + 75 * np.exp(-t / 0.09)
    boom = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.55)
    n = svf_sweep(noise(len(t)), sr, 180 + 4500 * np.exp(-t / 0.12), 0.9) * np.exp(-t / 0.35)
    x = np.tanh(1.8 * (boom + 0.55 * norm(n, 1.0) * np.exp(-t / 0.3)))
    x *= (1 - np.exp(-t / 0.001))
    return fade_out(norm(x), int(0.4 * sr))


# ---------------------------------------------------------------- tonal (additive, band-limited)
def lp_gain(fk, fc, order=2, res=0.0):
    g = 1 / np.sqrt(1 + (fk / fc) ** (2 * order))
    if res:
        g = g * (1 + res * np.exp(-((fk - fc) / (0.22 * fc)) ** 2))
    return g


def pulse(ph, duty, K, f0, fc, order=2, res=0.0):
    """band-limited pulse; ph in cycles, duty scalar or array"""
    x = np.zeros_like(ph)
    for k in range(1, K + 1):
        a = 4 / (np.pi * k) * np.sin(np.pi * k * duty)
        x += a * np.cos(2 * np.pi * k * ph - np.pi * k * duty) * lp_gain(k * f0, fc, order, res)
    return x * 0.5


def saw(ph, K, f0, fc, order=2, res=0.0, off=0.0):
    x = np.zeros_like(ph)
    for k in range(1, K + 1):
        x += (-1) ** (k + 1) / k * np.sin(2 * np.pi * k * (ph + off)) * lp_gain(k * f0, fc, order, res)
    return x * (2 / np.pi)


def triangle(ph, K, f0, fc):
    x = np.zeros_like(ph)
    for k in range(1, K + 1, 2):
        x += (-1) ** ((k - 1) // 2) / k ** 2 * np.sin(2 * np.pi * k * ph) * lp_gain(k * f0, fc, 2)
    return x * (8 / np.pi ** 2)


def seg_env(t, attack, decay, sustain):
    """attack to 1, then a curved decay that is EXACTLY = sustain after attack+decay"""
    a = np.clip(t / attack, 0, 1)
    u = np.clip((t - attack) / decay, 0, 1)
    return a * (sustain + (1 - sustain) * (1 - u) ** 3)


def looped(period, cycles, attack_cycles, rate):
    """time axis for attack part + one loop; returns (t, loop_start, loop_len, phase in cycles)"""
    L = period * cycles
    A = period * attack_cycles
    n = A + L
    idx = np.arange(n)
    return idx / rate, A, L, idx / period


def level_loop(x, A, L, period, amount):
    """even out slow beating: divide by the (circular, loop-periodic) RMS envelope"""
    loop = x[A:A + L]
    win = np.hanning(period * 12)
    win /= win.sum()
    pw = np.real(np.fft.ifft(np.fft.fft(loop ** 2) * np.fft.fft(np.roll(np.pad(win, (0, L - len(win))), -len(win) // 2))))
    env = np.sqrt(np.maximum(pw, 1e-9))
    g = (np.median(env) / env) ** amount
    return x * g[(np.arange(len(x)) - A) % L]


def lead(K, base='C-5'):
    """main lead: PWM pulse + two detuned saws, soft filter 'pluck' baked into the attack"""
    f0 = hz(note_num(base))
    rate = R_HI
    period = int(round(rate / f0))
    t, A, L, ph = looped(period, 512, 320, rate)
    idx = np.arange(len(t))
    duty = 0.30 + 0.12 * np.sin(2 * np.pi * (idx - A) / L)
    u = np.clip(t / 0.22, 0, 1)
    fc = 7800 + 9000 * (1 - u) ** 3
    x = 0.66 * pulse(ph, duty, K, f0, fc, res=0.25)
    x += 0.24 * saw(ph * (1 + 1 / 512), K, f0, fc, off=0.02)
    x += 0.24 * saw(ph * (1 - 2 / 512), K, f0, fc, off=0.35)
    x = level_loop(x, A, L, period, 0.65)
    x += 0.13 * triangle(ph * 0.5, K, f0 / 2, fc)          # quiet sub-octave body
    x *= seg_env(t, 0.004, 0.45, 0.72)
    return norm(x, 0.92), rate, note_num(base), A, L


def chip(K=22, cutoff=9500, duty_c=0.25, sustain=0.72):
    f0 = hz(note_num('C-5'))
    rate = R_MID
    period = int(round(rate / f0))
    t, A, L, ph = looped(period, 256, 96, rate)
    idx = np.arange(len(t))
    duty = duty_c + 0.06 * np.sin(2 * np.pi * (idx - A) / L)
    x = pulse(ph, duty, K, f0, cutoff, order=2)
    x *= seg_env(t, 0.002, 0.16, sustain)
    return norm(x, 0.9), rate, note_num('C-5'), A, L


def pluck(base, K, bright=8000, dull=1100, tau_a=0.20, tau_f=0.065, dur=0.75):
    f0 = hz(note_num(base))
    rate = R_MID if f0 < 800 else R_HI
    t = tline(dur, rate)
    ph = f0 * t
    fc = dull + bright * np.exp(-t / tau_f)
    x = 0.6 * saw(ph, K, f0, fc, res=0.5) + 0.45 * pulse(ph * 1.003, 0.5, K, f0, fc, res=0.3)
    x *= (1 - np.exp(-t / 0.0012)) * np.exp(-t / tau_a)
    x = room(fade_out(norm(x, 0.92), int(0.12 * rate)), rate, amount=0.16, tau=0.11,
             predelay=0.018, tail=0.35, hi=6000, seed=11)
    return norm(x, 0.92), rate, note_num(base)


def bass():
    f0 = hz(note_num('C-2'))
    rate = R_MID
    period = int(round(rate / f0))                 # 512
    t, A, L, ph = looped(period, 1, 40, rate)
    u = np.clip(t / 0.30, 0, 1)
    fc = 520 + 3300 * (1 - u) ** 4
    x = 0.70 * saw(ph, 80, f0, fc, res=0.7)
    x += 0.38 * pulse(ph, 0.5, 80, f0, fc * 0.9)
    x += 0.24 * np.sin(2 * np.pi * ph)
    x = np.tanh(1.5 * x)
    x *= seg_env(t, 0.003, 0.32, 0.74)
    return norm(x, 0.95), rate, note_num('C-2'), A, L


def tri_lead(K=13):
    f0 = hz(note_num('C-5'))
    rate = R_MID
    period = int(round(rate / f0))
    t, A, L, ph = looped(period, 256, 128, rate)
    x = 0.8 * triangle(ph, K, f0, 9000) + 0.22 * pulse(ph * (1 + 1 / 256), 0.5, K, f0, 4000)
    x *= seg_env(t, 0.008, 0.3, 0.75)
    return norm(x, 0.92), rate, note_num('C-5'), A, L


def pad(intervals, brightness=2300):
    """looping chord pad: detuned saw pairs, every partial has whole cycles in the loop"""
    rate = R_LOW
    L = 1 << 16
    A = int(0.16 * rate)
    n = A + L
    idx = np.arange(n) - A
    x = np.zeros(n)
    base = note_num('C-4')
    voices = [(iv, 1.0) for iv in intervals] + [(-12, 0.45)]
    for vi, (iv, gain) in enumerate(voices):
        f = hz(base + iv)
        m = f * L / rate
        for di, det in enumerate((-1.0031, 1.0029)):
            cyc = round(m * abs(det) ** np.sign(det))
            ph = cyc * idx / L
            K = max(1, int(min(6500, rate * 0.45) / f))
            x += gain * saw(ph, K, f, brightness, order=1, off=rng.uniform())
    lfo = 1 + 0.10 * np.sin(2 * np.pi * 2 * idx / L + 1.0)
    t = np.arange(n) / rate
    x *= lfo * np.clip(t / 0.13, 0, 1)
    return norm(x, 0.9), rate, base, A, L


def blip():
    f0 = hz(note_num('C-6'))
    rate = R_MID
    t = tline(0.16, rate)
    x = pulse(f0 * t, 0.5, 9, f0, 7000) * np.exp(-t / 0.05) * (1 - np.exp(-t / 0.001))
    return fade_out(norm(x, 0.9), 600), rate, note_num('C-6')
