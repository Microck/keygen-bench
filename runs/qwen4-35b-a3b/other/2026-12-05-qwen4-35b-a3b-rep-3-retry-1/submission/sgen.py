import numpy as np, wave, os

SR = 44100
OUT = '/workspace/tune/samples'
os.makedirs(OUT, exist_ok=True)
ROOTF = 440.0 * 2 ** (-9 / 12)      # 261.626 Hz : sample root plays "in tune" at any note

def scale(n):
    return 2.0 ** ((n - 49) / 12.0)

def write_wav(name, x):
    x = np.asarray(x, dtype=np.float64)
    pk = np.abs(x).max()
    if pk > 0.999:
        x = x * (0.999 / pk)
    d = (x * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(d.tobytes())
    return len(x)

def norm(x, peak=0.95):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x

def fade_edges(x, ms=1.0):
    n = int(ms * SR / 1000)
    if n > 0 and len(x) > 2 * n:
        w = np.linspace(0, 1, n)
        x = x.copy(); x[:n] *= w; x[-n:] *= w[::-1]
    return x

def bl_saw(f, n, bw, det=1.0):
    t = np.arange(n) / SR
    x = np.zeros(n)
    K = int(min(bw / f, (SR / 2 - 1) / f))
    for k in range(1, K + 1):
        x += np.sin(2 * np.pi * f * k * t) / k
    return x

def bl_pulse(f, n, bw, duty=0.25):
    t = np.arange(n) / SR
    x = np.zeros(n)
    K = int(min(bw / f, (SR / 2 - 1) / f))
    for k in range(1, K + 1):
        x += np.sin(2 * np.pi * f * k * t) * (np.sin(np.pi * k * duty) / k)
    return x

# ---------------- drums (played at note 49 -> buffer == output) ----------------
def kick():
    dur = 0.40; t = np.arange(int(dur * SR)) / SR
    f0, f1, tc = 170.0, 43.0, 0.026
    f = f1 + (f0 - f1) * np.exp(-t / tc)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / 0.105) * np.minimum(t / 0.0015, 1.0)
    x += np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.004) * 0.45
    rng = np.random.default_rng(7)
    nz = rng.standard_normal(len(t))
    x += np.diff(np.concatenate(([0], nz))) * np.exp(-t / 0.0018) * 0.22
    x = np.tanh(x * 1.6)
    return norm(fade_edges(x, 0.5), 0.95)

def snare():
    dur = 0.24; t = np.arange(int(dur * SR)) / SR
    rng = np.random.default_rng(11)
    nz = rng.standard_normal(len(t))
    hp = np.diff(np.concatenate(([0], nz)))
    lp = np.convolve(hp, np.ones(5) / 5, mode='same')
    x = lp * np.exp(-t / 0.05) * 0.9
    x += (np.sin(2 * np.pi * 190 * t) * 0.7 + np.sin(2 * np.pi * 340 * t) * 0.3) * np.exp(-t / 0.032) * 0.55
    x = np.tanh(x * 1.3)
    return norm(fade_edges(x, 0.5), 0.9)

def hat(dur=0.06, tau=0.016, seed=3):
    t = np.arange(int(dur * SR)) / SR
    rng = np.random.default_rng(seed)
    nz = rng.standard_normal(len(t))
    h1 = np.diff(np.concatenate(([0], nz)))          # highpass once
    k = 3
    lp = np.convolve(h1, np.ones(k) / k, mode='same')  # tame the very top
    x = lp * np.exp(-t / tau)
    x += 0.25 * np.sin(2 * np.pi * 8200 * t) * np.exp(-t / (tau * 0.7))
    return norm(fade_edges(x, 0.3), 0.8)

def ohat():
    return hat(dur=0.38, tau=0.085, seed=5)

def clap():
    dur = 0.32; t = np.arange(int(dur * SR)) / SR
    rng = np.random.default_rng(21)
    x = np.zeros(len(t))
    for i, (off, amp) in enumerate([(0.0, 1.0), (0.010, 0.85), (0.021, 0.75)]):
        n0 = int(off * SR)
        seg = rng.standard_normal(len(t) - n0)
        seg = np.convolve(seg, np.ones(4) / 4, mode='same')   # less hissy
        seg = np.diff(np.concatenate(([0], seg))) * 2.0
        e = np.exp(-t[:len(seg)] / (0.012 if i < 2 else 0.075))
        x[n0:] += seg * e * amp
    # body / room resonance around 1.5k
    x += 0.35 * np.sin(2 * np.pi * 1500 * t) * np.exp(-t / 0.05)
    x = np.tanh(x * 1.2)
    return norm(fade_edges(x, 0.5), 0.85)

def crash():
    dur = 1.5; t = np.arange(int(dur * SR)) / SR
    rng = np.random.default_rng(31)
    nz = rng.standard_normal(len(t))
    h = np.diff(np.concatenate(([0], nz)))
    x = h * np.exp(-t / 0.42)
    x += 0.25 * np.sin(2 * np.pi * 5900 * t) * np.exp(-t / 0.28)
    return norm(fade_edges(x, 2.0), 0.7)

def riser():
    dur = 1.6; t = np.arange(int(dur * SR)) / SR
    rng = np.random.default_rng(41)
    nz = rng.standard_normal(len(t))
    h = np.diff(np.concatenate(([0], nz)))
    e = (t / dur) ** 2.0
    x = h * e * 0.45
    f = 180 * 2 ** (t / dur * 2.6)
    x = x + 0.22 * np.sin(2 * np.pi * np.cumsum(f) / SR) * e
    return norm(fade_edges(x, 5.0), 0.7)

# ---------------- tonal (root = ROOTF so every note is in tune) ----------------
def bass():
    s_ref = scale(34)                      # typical bass note A2
    tau_out, dur_out = 0.10, 0.34
    nb = int(dur_out * s_ref * SR)
    t = np.arange(nb) / SR
    f = ROOTF
    x = bl_saw(f, nb, 19000)
    x += 0.5 * np.sin(2 * np.pi * f * t)
    x += 0.15 * bl_saw(f * 2, nb, 11000)
    e = np.exp(-t / (tau_out * s_ref)) * np.minimum(t / (0.002 * s_ref), 1.0)
    x = x * e
    x = np.tanh(x * 2.0)
    return norm(fade_edges(x, 0.4), 0.92)

def lead():
    s_ref = scale(61)
    tau_out, dur_out = 0.28, 0.9
    nb = int(dur_out * s_ref * SR)
    t = np.arange(nb) / SR
    f = ROOTF
    x = bl_saw(f, nb, 6500, det=1.0) + 0.7 * bl_saw(f, nb, 6500, det=1.006)
    x += 0.35 * bl_saw(f * 0.5, nb, 3200)
    e = np.exp(-t / (tau_out * s_ref)) * np.minimum(t / (0.004 * s_ref), 1.0)
    x = x * e
    return norm(fade_edges(x, 0.5), 0.85)

def arp():
    s_ref = scale(58)
    tau_out, dur_out = 0.055, 0.22
    nb = int(dur_out * s_ref * SR)
    t = np.arange(nb) / SR
    f = ROOTF
    x = bl_pulse(f, nb, 7000, duty=0.25)
    x += 0.22 * bl_pulse(f * 2, nb, 5000, duty=0.4)
    e = np.exp(-t / (tau_out * s_ref)) * np.minimum(t / (0.0015 * s_ref), 1.0)
    x = x * e
    return norm(fade_edges(x, 0.3), 0.8)

def pad():
    s_ref = scale(49)
    tau_out, dur_out = 1.6, 2.4
    nb = int(dur_out * s_ref * SR)
    t = np.arange(nb) / SR
    f = ROOTF
    x = bl_saw(f, nb, 9000, det=0.997) + bl_saw(f, nb, 9000, det=1.0) + bl_saw(f, nb, 9000, det=1.004)
    x += 0.4 * bl_saw(f * 2, nb, 6000)
    ta = 0.30 * s_ref
    e = np.minimum(t / ta, 1.0) * (0.5 + 0.5 * np.exp(-t / (tau_out * s_ref)))
    x = x * e
    return norm(fade_edges(x, 3.0), 0.7)

def chord_semi(kind):
    return [0, 3, 7, 12] if kind == 'min' else [0, 4, 7, 12]

def stab(kind):
    s_ref = scale(40)
    tau_out, dur_out = 0.16, 0.45
    nb = int(dur_out * s_ref * SR)
    t = np.arange(nb) / SR
    f = ROOTF
    x = np.zeros(nb)
    for semi, amp in zip(chord_semi(kind), [1.0, 0.8, 0.7, 0.5]):
        x += amp * bl_saw(f * 2 ** (semi / 12), nb, 11000)
    e = np.exp(-t / (tau_out * s_ref)) * np.minimum(t / (0.003 * s_ref), 1.0)
    x = x * e
    x = np.tanh(x * 1.5)
    return norm(fade_edges(x, 0.5), 0.85)

def stab5():
    s_ref = scale(40)
    tau_out, dur_out = 0.18, 0.45
    nb = int(dur_out * s_ref * SR)
    t = np.arange(nb) / SR
    f = ROOTF
    x = np.zeros(nb)
    for semi, amp in [(0, 1.0), (7, 0.9), (12, 0.6), (19, 0.35)]:
        x += amp * bl_saw(f * 2 ** (semi / 12), nb, 11000)
    e = np.exp(-t / (tau_out * s_ref)) * np.minimum(t / (0.003 * s_ref), 1.0)
    x = x * e
    x = np.tanh(x * 1.5)
    return norm(fade_edges(x, 0.5), 0.85)

if __name__ == '__main__':
    items = [('kick', kick), ('snare', snare), ('hat', hat), ('ohat', ohat), ('clap', clap),
             ('crash', crash), ('riser', riser), ('bass', bass), ('lead', lead), ('arp', arp),
             ('pad', pad), ('stabm', lambda: stab('min')), ('stab5', stab5)]
    for name, fn in items:
        x = fn()
        L = write_wav(name, x)
        print('%-7s samples=%6d dur=%.3fs peak=%.3f' % (name, L, L / SR, np.abs(x).max()))
