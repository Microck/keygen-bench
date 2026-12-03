import numpy as np, wave, os

SR = 44100
OUT = '/workspace/samples'

def save_wav(name, x):
    x = np.clip(x, -1.0, 1.0)
    data = (x * 32767).astype('<i2')
    path = os.path.join(OUT, name)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data.tobytes())
    print('wrote', path, len(x), 'samples', f'peak={np.abs(x).max():.3f}')

def harmonics_loop(K, L, amp_fn, phase_fn=None):
    """Band-limited looped wavetable: K cycles of fundamental in L samples."""
    t = np.arange(L) / L
    y = np.zeros(L, dtype=np.float64)
    M = L // 2  # up to Nyquist
    for n in range(1, M + 1):
        a = amp_fn(n)
        if a == 0.0: continue
        ph = phase_fn(n) if phase_fn else 0.0
        y += a * np.sin(2 * np.pi * n * K * t + ph)
    return y

def pulse_coeffs(d, n):
    return 2 * np.sin(np.pi * n * d) / (np.pi * n)

def norm(y, peak):
    m = np.abs(y).max()
    return y * (peak / m) if m > 0 else y

# ---------- LEAD: 25% pulse, brassy/nasal, K=8 cycles seamless loop ----------
L, K = 1024, 8
amp = lambda n: pulse_coeffs(0.25, n) * (1.0 / (1.0 + (n / 46.0) ** 2.2))
lead = harmonics_loop(K, L, amp)
lead = norm(lead, 0.80); save_wav('lead.wav', lead)

# ---------- HARM: band-limited saw, soft top ----------
amp = lambda n: (1.0 / n) / (1.0 + (n / 38.0) ** 2.6)
harm = harmonics_loop(K, L, amp)
harm = norm(harm, 0.72); save_wav('harm.wav', harm)

# ---------- ARP: bright 12.5% pulse ----------
amp = lambda n: pulse_coeffs(0.125, n) * (1.0 / (1.0 + (n / 58.0) ** 1.6))
arp = harmonics_loop(K, L, amp)
arp = norm(arp, 0.66); save_wav('arp.wav', arp)

# ---------- CHIP: ultra-thin 6.25% pulse, sparkle ----------
amp = lambda n: pulse_coeffs(0.0625, n) * (1.0 / (1.0 + (n / 72.0) ** 1.2))
chip = harmonics_loop(K, L, amp)
chip = norm(chip, 0.5); save_wav('chip.wav', chip)

# ---------- BASS: square, heavily lowpassed (odd harmonics only) ----------
def bass_amp(n):
    if n % 2 == 0: return 0.0
    return (1.0 / n) / (1.0 + (n / 7.5) ** 2.8)
L2 = 1024
bass = harmonics_loop(8, L2, bass_amp)
bass = norm(bass, 0.85); save_wav('bass.wav', bass)

# ---------- SUB: deep sine ----------
sub = np.sin(2 * np.pi * 4 * np.arange(512) / 512)
sub = norm(sub, 0.9); save_wav('sub.wav', sub)

# ---------- KICK: pitch-envelope punch ----------
T = 0.42; t = np.arange(int(SR * T)) / SR
freq = 46.0 + (158.0 - 46.0) * np.exp(-t / 0.085)
phase = 2 * np.pi * np.cumsum(freq) / SR
kick = np.sin(phase) * np.exp(-t / 0.30)
kick += 0.55 * np.exp(-t / 0.0022) * np.sign(np.sin(2 * np.pi * 900 * t))  # click transient
kick = np.tanh(2.6 * kick)
kick = kick * np.minimum(1.0, (T - t) / 0.012)  # fade tail
kick = norm(kick, 0.9); save_wav('kick.wav', kick)

# ---------- SNARE: body + noise snap ----------
T = 0.27; t = np.arange(int(SR * T)) / SR
rng = np.random.default_rng(7)
noise = rng.standard_normal(len(t))
# crude bandpass on noise: difference of lowpassed copies
from numpy import convolve
k = np.ones(9) / 9
low = convolve(noise, k, mode='same')
mid = convolve(noise, np.ones(3) / 3, mode='same') - low
body = np.sin(2 * np.pi * 186 * t) * np.exp(-t / 0.062) * 0.75
snap = mid * np.exp(-t / 0.105) * 0.9
sn = body + snap + 0.25 * noise * np.exp(-t / 0.018)
sn = np.tanh(1.9 * sn)
sn = sn * np.minimum(1.0, (T - t) / 0.015)
sn = norm(sn, 0.82); save_wav('snare.wav', sn)

# ---------- HATS ----------
def hat(name, T, tau, peak):
    t = np.arange(int(SR * T)) / SR
    rng = np.random.default_rng(11 if name == 'hatc' else 13)
    noise = rng.standard_normal(len(t))
    lo = convolve(noise, np.ones(6) / 6, mode='same')
    hp = noise - lo  # high-ish
    metal = (np.sin(2 * np.pi * 5470 * t) * 0.35 + np.sin(2 * np.pi * 7640 * t) * 0.3 +
             np.sin(2 * np.pi * 10900 * t) * 0.2) * np.exp(-t / (tau * 0.55))
    h = hp * np.exp(-t / tau) * 0.85 + metal
    h = h * np.minimum(1.0, (T - t) / 0.008)
    h = norm(h, peak); save_wav(name + '.wav', h)
hat('hatc', 0.055, 0.013, 0.62)
hat('hato', 0.34, 0.085, 0.60)

# ---------- PAD: detuned saw swell (one-shot, chord-retriggered each bar) ----------
T = 1.95; t = np.arange(int(SR * T)) / SR
def saw_lp(f_ratio, rolloff):
    y = np.zeros(len(t))
    M = 26
    for n in range(1, M + 1):
        y += (1.0 / n ** rolloff) * np.sin(2 * np.pi * n * f_ratio * t)
    return y
pad = (saw_lp(1.0000, 1.18) * 0.5 + saw_lp(1.0061, 1.18) * 0.32 +
       saw_lp(0.9939, 1.18) * 0.32 + saw_lp(2.0, 1.5) * 0.16)
# amplitude swell: smooth attack, gentle sustain, soft release at very end
att = np.minimum(1.0, t / 0.24); att = att * att * (3 - 2 * att)
rel = np.minimum(1.0, (T - t) / 0.38); rel = rel * rel * (3 - 2 * rel)
pad = pad * (0.25 + 0.75 * att) * rel
pad = np.tanh(1.4 * pad)
pad = norm(pad, 0.55); save_wav('pad.wav', pad)

# ---------- BELL: FM chime ----------
T = 1.7; t = np.arange(int(SR * T)) / SR
I = 2.3 * np.exp(-t / 0.52)
car = 220.0
bel = np.sin(2 * np.pi * car * t + I * np.sin(2 * np.pi * car * 3.0067 * t)) * np.exp(-t / 0.60)
bel += 0.35 * np.sin(2 * np.pi * car * 2.01 * t) * np.exp(-t / 0.31)
bel = bel * np.minimum(1.0, (T - t) / 0.28)
bel = norm(bel, 0.62); save_wav('bell.wav', bel)

# ---------- RISER: sweeping noise ----------
T = 1.65; t = np.arange(int(SR * T)) / SR
rng = np.random.default_rng(23)
noise = rng.standard_normal(len(t))
# time-varying "bandpass": modulate by sine sum whose freq sweeps upward
sweep = 240.0 * np.exp(t * 2.9)  # 240 -> ~4000 Hz
phase = np.cumsum(sweep) / SR
band = np.sin(2 * np.pi * phase) * 0.6 + np.sin(2 * np.pi * phase * 1.5 + 1.0) * 0.4
ris = noise * 0.55 + band * np.sin(2 * np.pi * phase) * 0.0  # keep noise-based
# emphasize sweep with a resonant sine pair
ris += 0.5 * np.sin(2 * np.pi * phase) + 0.3 * np.sin(2 * np.pi * phase * 2.01)
ris = ris * (t / T) ** 1.7
ris = ris * np.minimum(1.0, (T - t) / 0.05)
ris = np.tanh(1.8 * ris)
ris = norm(ris, 0.7); save_wav('riser.wav', ris)

# ---------- CRASH: bright noise burst ----------
T = 2.3; t = np.arange(int(SR * T)) / SR
rng = np.random.default_rng(29)
noise = rng.standard_normal(len(t))
lo = convolve(noise, np.ones(8) / 8, mode='same')
hp = noise - lo
crash = hp * np.exp(-t / 0.85) * 0.8
for f, a, tau in [(5234, 0.22, 0.5), (7119, 0.18, 0.42), (8477, 0.15, 0.35), (10432, 0.12, 0.28)]:
    crash += a * np.sin(2 * np.pi * f * t) * np.exp(-t / tau)
crash = crash * np.minimum(1.0, (T - t) / 0.3)
crash = np.tanh(1.5 * crash)
crash = norm(crash, 0.85); save_wav('crash.wav', crash)
