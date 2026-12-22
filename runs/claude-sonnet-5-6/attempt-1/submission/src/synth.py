"""Original sound material for the tune: every sample is synthesised here with NumPy."""
import numpy as np
from xmwriter import Sample

RNG = np.random.default_rng(1993)
DRUM_SR = 44015.0                      # rate of relnote 29 / finetune -28 at C-4
CYC = 128                              # samples per cycle for tuned material
C4 = 261.34                            # pitch of a CYC-sample cycle at C-4 (relnote 24)

def nfreq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)

def norm(x, peak=0.97):
    return x * (peak / (np.abs(x).max() + 1e-12))

def fade_tail(x, n):
    x = x.copy()
    x[-n:] *= np.linspace(1, 0, n)
    return x

def fftfilt(x, sr, lo=None, hi=None, order=4):
    """Smooth zero-phase band limiting (used on steady noise, before enveloping)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / sr)
    g = np.ones_like(f)
    if lo:
        g *= (f / lo) ** order / np.sqrt(1 + (f / lo) ** (2 * order))
    if hi:
        g /= np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * g, len(x))

# ---------------------------------------------------------------- drums
def _drum(name, x, vol, pan=128, peak=0.97):
    return Sample(name, norm(x, peak), volume=vol, panning=pan, relnote=29, finetune=-28)

def kick():
    sr = DRUM_SR
    t = np.arange(int(sr * 0.34)) / sr
    f = 49 + 105 * np.exp(-t / 0.028) + 260 * np.exp(-t / 0.0045)   # settles on G1
    ph = np.cumsum(f) / sr
    env = np.exp(-t / 0.13) * np.clip(t / 0.0006, 0, 1)
    body = np.tanh(1.9 * np.sin(2 * np.pi * ph)) * env
    click = fftfilt(RNG.standard_normal(len(t)), sr, lo=1500, hi=7000) * np.exp(-t / 0.0025)
    x = body + 0.18 * click
    return _drum('kick', fade_tail(x, 900), 64)

def snare(big=False):
    sr = DRUM_SR
    t = np.arange(int(sr * (0.46 if big else 0.30))) / sr
    nz = fftfilt(RNG.standard_normal(len(t)), sr, lo=1300, hi=9500, order=2)
    nz /= nz.std()
    noise = nz * (0.75 * np.exp(-t / 0.055) + 0.25 * np.exp(-t / 0.13))
    f = 188 + 90 * np.exp(-t / 0.012)
    tone = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.055)
    tone += 0.45 * np.sin(2 * np.pi * 331 * t) * np.exp(-t / 0.035)
    clap = np.zeros_like(t)
    cz = fftfilt(RNG.standard_normal(len(t)), sr, lo=900, hi=3800, order=3)
    cz /= cz.std()
    for d in (0.0, 0.009, 0.018, 0.027):
        m = t >= d
        clap[m] += np.exp(-(t[m] - d) / (0.006 if d < 0.027 else 0.07))
    x = np.tanh(0.33 * noise + 0.95 * tone + 0.16 * cz * clap)
    if big:                                    # a gated, roomy tail for the choruses
        tail = fftfilt(RNG.standard_normal(len(t)), sr, lo=700, hi=6500, order=2)
        tail /= tail.std()
        env = np.clip((t - 0.012) / 0.02, 0, 1) * np.exp(-t / 0.22) * np.clip((0.40 - t) / 0.12, 0, 1)
        x = x + 0.11 * tail * env
    return _drum('snare big' if big else 'snare', fade_tail(x * np.clip(t / 0.0004, 0, 1), 1200), 64)

def _metal(t, scale=1.0):
    out = np.zeros_like(t)
    for f in (317.0, 465.0, 646.0, 789.0, 1043.0, 1229.0):
        ph = (f * scale * t) % 1.0
        out += np.where(ph < 0.5, 1.0, -1.0)
    return out / 6

def hat(name, decay, length, vol, pan):
    sr = DRUM_SR
    t = np.arange(int(sr * length)) / sr
    src = 0.7 * RNG.standard_normal(len(t)) + 2.4 * _metal(t, 2.9)
    src = fftfilt(src, sr, lo=7600, hi=17500, order=5)
    src /= src.std()
    env = np.clip(t / 0.0008, 0, 1) * (0.7 * np.exp(-t / decay) + 0.3 * np.exp(-t / (decay * 2.2)))
    x = np.tanh(0.42 * src * env)
    return _drum(name, fade_tail(x, 500), vol, pan)

def crash():
    sr = DRUM_SR
    t = np.arange(int(sr * 2.4)) / sr
    src = RNG.standard_normal(len(t)) + 1.7 * _metal(t, 2.13) + 1.0 * _metal(t, 3.71)
    src = fftfilt(src, sr, lo=3200, hi=15500, order=3)
    src /= src.std()
    env = np.clip(t / 0.002, 0, 1) * (0.55 * np.exp(-t / 0.22) + 0.45 * np.exp(-t / 0.85))
    x = np.tanh(0.36 * src * env)
    return _drum('crash', fade_tail(x, 8000), 64)

def reverse_cymbal(seconds):
    sr = DRUM_SR
    n = int(sr * seconds)
    t = np.arange(n) / sr
    src = RNG.standard_normal(n) + 1.2 * _metal(t, 2.6)
    src = fftfilt(src, sr, lo=4200, hi=15000, order=3)
    src /= src.std()
    env = np.exp(-(seconds - t) / 0.28)
    env *= np.clip((seconds - t) / 0.006, 0, 1)
    return _drum('reverse', np.tanh(0.36 * src * env), 64)

def riser(seconds):
    sr = DRUM_SR
    n = int(sr * seconds)
    hop, win = 256, 1024
    noise = RNG.standard_normal(n + win)
    out = np.zeros(n + win)
    w = np.hanning(win)
    f = np.fft.rfftfreq(win, 1 / sr)
    for i in range(0, n, hop):
        u = min(1.0, i / n)
        fc = 250 * (36 ** u)                        # 250 Hz -> 9 kHz
        g = np.exp(-0.5 * (np.log2((f + 1) / fc) / 0.55) ** 2)
        seg = np.fft.irfft(np.fft.rfft(noise[i:i + win] * w) * g, win)
        out[i:i + win] += seg * w
    out = out[:n]
    out /= out.std() + 1e-9
    t = np.arange(n) / sr
    u = t / seconds
    sweep_f = 180 * (8 ** u)
    ph = np.cumsum(sweep_f) / sr
    tone = sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 7))
    x = (0.30 * out + 0.28 * tone) * u ** 2.2
    x *= np.clip((seconds - t) / 0.01, 0, 1)
    return _drum('riser', np.tanh(x), 64)

def impact():
    sr = DRUM_SR
    t = np.arange(int(sr * 1.5)) / sr
    f = 36 + 80 * np.exp(-t / 0.09)
    boom = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.42)
    nz = fftfilt(RNG.standard_normal(len(t)), sr, hi=1800, order=2)
    nz /= nz.std()
    x = np.tanh(1.4 * boom + 0.22 * nz * np.exp(-t / 0.12))
    return _drum('impact', fade_tail(x * np.clip(t / 0.0008, 0, 1), 9000), 64)

def tom():
    sr = DRUM_SR
    t = np.arange(int(sr * 0.35)) / sr
    f = 110 + 110 * np.exp(-t / 0.045)          # A2, so the G-E-C-A fill lands in key
    x = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.11)
    nz = fftfilt(RNG.standard_normal(len(t)), sr, lo=600, hi=5000, order=2)
    x = np.tanh(1.5 * x + 0.25 * nz * np.exp(-t / 0.02))
    return _drum('tom', fade_tail(x * np.clip(t / 0.0005, 0, 1), 1200), 64)

# ---------------------------------------------------------------- tuned voices
def _harm_pulse(k, duty):
    """Fourier amplitude / phase of harmonic k of a pulse wave."""
    return 2 / (np.pi * k) * np.sin(np.pi * k * duty), np.pi / 2 - np.pi * k * duty

def _lp(f, fc, order=2):
    return 1 / np.sqrt(1 + (f / fc) ** (2 * order))

def _additive(n, kmax, amp_fn, ratio=1.0, phase0=0.0):
    """Sum of harmonics; amp_fn(k) -> (amplitude array or scalar, phase)."""
    theta = 2 * np.pi * np.arange(n) * ratio / CYC + phase0
    out = np.zeros(n)
    for k in range(1, kmax + 1):
        a, p = amp_fn(k)
        out += a * np.sin(k * theta + p)
    return out

def bass(name='bass', vol=64, base=420.0, sweep=2900.0):
    """Saw + square with a baked resonant filter sweep, then a steady loop."""
    f_ref = 82.4                                    # tuned around E2
    attack_cyc = 40
    loop_cyc = 1
    n = (attack_cyc + loop_cyc) * CYC
    t = np.arange(n) / (CYC * f_ref)
    ts = np.minimum(t, attack_cyc / f_ref)
    end = attack_cyc / f_ref
    fc = base + sweep * np.exp(-ts / 0.085)
    fc_end = base + sweep * np.exp(-end / 0.085)
    blend = np.clip((ts - end * 0.7) / (end * 0.3), 0, 1)
    fc = fc * (1 - blend) + fc_end * blend
    amp = 0.72 + 0.28 * np.exp(-ts / 0.12)
    amp = amp * (1 - blend) + 0.72 * blend
    def h(k):
        f = k * f_ref
        a_saw = 1.0 / k
        a_sq = (1.0 / k) if k % 2 else 0.0
        g = _lp(f, fc, 3) * (1 + 1.1 * np.exp(-((f - fc) / (0.22 * fc)) ** 2))
        boost = 1.35 if k == 1 else 1.0
        return (0.6 * a_saw + 0.55 * a_sq) * g * boost, 0.0
    x = _additive(n, 48, h) * amp
    x[:24] *= np.linspace(0, 1, 24)
    x = np.tanh(1.15 * x / np.abs(x).max()) / np.tanh(1.15)
    return Sample(name, norm(x), loop_start=attack_cyc * CYC, loop_len=loop_cyc * CYC,
                  loop_type=1, volume=vol, relnote=24)

def sub(name='sub', vol=64):
    x = np.sin(2 * np.pi * np.arange(CYC) / CYC)
    x += 0.12 * np.sin(4 * np.pi * np.arange(CYC) / CYC)
    return Sample(name, norm(x), 0, CYC, 1, volume=vol, relnote=24)

def lead(name, kmax, f_ref, vol=64, loop_cyc=192, pan=128, duty=0.5, bright=1.0,
         phases=(0.0, 1.7, 4.1), finetune=0):
    """Detuned saw + pulse stack. The detune beats close exactly over the loop."""
    attack = int(0.22 * f_ref) * CYC
    n = attack + loop_cyc * CYC
    t = np.arange(n) / (CYC * f_ref)
    ta = np.minimum(t, attack / (CYC * f_ref))
    end = attack / (CYC * f_ref)
    settle = np.clip((end - ta) / (end * 0.35), 0, 1)
    fc = 5200 * bright + 5000 * bright * np.exp(-ta / 0.05) * settle
    def voice(duty_v):
        def h(k):
            f = k * f_ref
            pa, pp = _harm_pulse(k, duty_v)
            g = _lp(f, fc, 2)
            saw = (2 / np.pi) / k
            # saw and pulse share the sine phase convention so they add musically
            return g * (0.62 * saw + 0.55 * abs(pa)), 0.0 if pa >= 0 else np.pi
        return h
    x = _additive(n, kmax, voice(duty), 1.0, phases[0])
    x += 0.55 * _additive(n, kmax, voice(0.28), (loop_cyc + 1) / loop_cyc, phases[1])
    x += 0.40 * _additive(n, kmax, voice(0.5), (loop_cyc - 1) / loop_cyc, phases[2])
    env = 0.80 + 0.20 * np.where(t < end, np.exp(-ta / 0.06) * settle, 0)
    x *= env
    ramp = int(0.004 * f_ref * CYC)
    x[:ramp] *= np.linspace(0, 1, ramp)
    x = np.tanh(0.9 * x / np.percentile(np.abs(x), 99.5)) 
    return Sample(name, norm(x, 0.95), loop_start=attack, loop_len=loop_cyc * CYC,
                  loop_type=1, volume=vol, panning=pan, relnote=24, finetune=finetune)

def chiplead(name, kmax, f_ref, vol=64, loop_cyc=256, pan=128, duty=0.25):
    """Narrow pulse for the theme: one main oscillator plus a quiet detuned square for width."""
    attack = int(0.12 * f_ref) * CYC
    L = loop_cyc * CYC
    n = attack + L
    end = attack / (CYC * f_ref)
    ta = np.minimum(np.arange(n) / (CYC * f_ref), end)
    settle = np.clip((end - ta) / (end * 0.4), 0, 1)
    fc = 7000 + 6000 * np.exp(-ta / 0.03) * settle
    def voice(d):
        def h(k):
            pa, pp = _harm_pulse(k, d)
            return _lp(k * f_ref, fc, 2) * pa, pp
        return h
    x = _additive(n, kmax, voice(duty))
    x += 0.36 * _additive(n, kmax, voice(0.5), (loop_cyc + 1) / loop_cyc, 1.1)
    x *= 0.84 + 0.16 * np.exp(-ta / 0.05) * settle
    ramp = int(0.002 * f_ref * CYC)
    x[:ramp] *= np.linspace(0, 1, ramp)
    return Sample(name, norm(x, 0.95), loop_start=attack, loop_len=L, loop_type=1,
                  volume=vol, panning=pan, relnote=24)

def pwm(name, kmax, f_ref, vol=64, loop_cyc=384, pan=128):
    """Pulse-width-modulated solo voice: the duty sweep completes exactly once per loop."""
    attack = int(0.03 * f_ref) * CYC
    L = loop_cyc * CYC
    n = attack + L
    i = np.arange(n)
    duty = 0.5 + 0.36 * np.sin(2 * np.pi * (i - attack) / L + 0.9)
    theta = 2 * np.pi * i / CYC
    ta = np.minimum(i / (CYC * f_ref), attack / (CYC * f_ref))
    fc = 6500 + 6000 * np.exp(-ta / 0.012)
    fc = np.where(i >= attack, 6500, fc)
    x = np.zeros(n)
    for k in range(1, kmax + 1):
        g = _lp(k * f_ref, fc, 2) / (np.pi * k)
        x += g * (np.sin(k * theta) - np.sin(k * (theta - 2 * np.pi * duty)))
    ramp = int(0.003 * f_ref * CYC)
    x[:ramp] *= np.linspace(0, 1, ramp)
    return Sample(name, norm(x, 0.95), loop_start=attack, loop_len=L, loop_type=1,
                  volume=vol, panning=pan, relnote=24)

def pluck(name, kmax, f_ref, seconds, vol=64, pan=128, duty=0.25, cutoff=(900, 7000)):
    """cutoff = (floor, sweep) of the baked filter; lower values give the muted intro colours."""
    n = int(seconds * f_ref) * CYC
    t = np.arange(n) / (CYC * f_ref)
    fc = cutoff[0] + cutoff[1] * np.exp(-t / 0.07)
    def h(k):
        f = k * f_ref
        pa, pp = _harm_pulse(k, duty)
        pa2, pp2 = _harm_pulse(k, 0.5)
        a = pa + 0.35 * pa2
        return _lp(f, fc, 2) * a, pp
    x = _additive(n, kmax, h)
    env = 0.75 * np.exp(-t / 0.11) + 0.25 * np.exp(-t / 0.4)
    x *= env
    ramp = int(0.0015 * f_ref * CYC)
    x[:ramp] *= np.linspace(0, 1, ramp)
    return Sample(name, norm(fade_tail(x, CYC * 8)), volume=vol, panning=pan, relnote=24)

def chip(name, kmax, duty, vol=64, pan=128):
    def h(k):
        pa, pp = _harm_pulse(k, duty)
        # raised-cosine taper keeps the edges from ringing
        return pa * (0.5 + 0.5 * np.cos(np.pi * k / (kmax + 1))), pp
    x = _additive(CYC, kmax, h)
    return Sample(name, norm(x, 0.9), 0, CYC, 1, volume=vol, panning=pan, relnote=24)

def mellow(name, f_ref, vol=64, pan=128, loop_cyc=160):
    """Soft, rounded square for counter lines."""
    attack = int(0.09 * f_ref) * CYC
    n = attack + loop_cyc * CYC
    def voice(ph):
        def h(k):
            f = k * f_ref
            a = (1.0 / k ** 1.35) if k % 2 else (0.18 / k ** 1.5)
            return a * _lp(f, 2600, 2), ph
        return h
    x = _additive(n, 15, voice(0.0), 1.0)
    x += 0.45 * _additive(n, 15, voice(0.0), (loop_cyc + 1) / loop_cyc, 2.0)
    ramp = int(0.025 * f_ref * CYC)
    x[:ramp] *= np.linspace(0, 1, ramp) ** 1.5
    return Sample(name, norm(x, 0.95), loop_start=attack, loop_len=loop_cyc * CYC,
                  loop_type=1, volume=vol, panning=pan, relnote=24)

def pad(name, seed, vol=64, pan=128, loop_cyc=256, f_ref=330.0):
    """Wide ensemble pad: five detuned band-limited saws with a slow baked swell."""
    rng = np.random.default_rng(seed)
    attack = int(0.28 * f_ref) * CYC
    n = attack + loop_cyc * CYC
    x = np.zeros(n)
    for det, lvl in ((0, 1.0), (1, 0.8), (-1, 0.8), (2, 0.45), (-2, 0.45)):
        phases = rng.uniform(0, 2 * np.pi, 33)
        ph0 = rng.uniform(0, 2 * np.pi)
        def h(k):
            f = k * f_ref
            return lvl / k * _lp(f, 1900, 2), phases[k]
        x += _additive(n, 32, h, (loop_cyc + det) / loop_cyc, ph0)
    swell = np.clip(np.arange(n) / attack, 0, 1) ** 1.4
    x *= swell
    return Sample(name, norm(x, 0.95), loop_start=attack, loop_len=loop_cyc * CYC,
                  loop_type=1, volume=vol, panning=pan, relnote=24)

def bell(name='bell', vol=64, pan=128):
    """Glassy FM chime, one-shot.  The 3:1 modulator keeps the ringing partials consonant
    (no rogue major third over the minor chords); the inharmonic strike dies in 40 ms."""
    spc = 64                                  # samples per carrier cycle
    f_ref = 1046.5
    sr = spc * f_ref
    t = np.arange(int(1.7 * sr)) / sr
    idx = 2.1 * np.exp(-t / 0.2) + 0.35
    mod = np.sin(2 * np.pi * 3.0 * f_ref * t)
    x = np.sin(2 * np.pi * f_ref * t + idx * mod)
    x += 0.30 * np.sin(2 * np.pi * 2.0 * f_ref * t) * np.exp(-t / 0.22)
    x += 0.22 * np.sin(2 * np.pi * 5.43 * f_ref * t) * np.exp(-t / 0.04)
    x *= np.exp(-t / 0.48) * np.clip(t / 0.002, 0, 1)
    return Sample(name, norm(fade_tail(x, 6000), 0.95), volume=vol, panning=pan, relnote=12)

def blip(name='blip', vol=64, pan=128):
    """Falling digital chirp used as a little section marker."""
    sr = DRUM_SR
    t = np.arange(int(sr * 0.28)) / sr
    f = 180 + 2600 * np.exp(-t / 0.055)
    ph = np.cumsum(f) / sr
    x = sum(np.sin(2 * np.pi * k * ph) / k for k in (1, 3, 5))
    x *= np.exp(-t / 0.09) * np.clip(t / 0.001, 0, 1)
    return Sample(name, norm(fade_tail(x, 1500), 0.9), volume=vol, panning=pan, relnote=29, finetune=-28)
