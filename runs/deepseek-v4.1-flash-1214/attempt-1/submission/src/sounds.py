"""Original sample synthesis for the keygen tune (all waveforms generated from scratch)."""
import numpy as np

SR = 8363.0          # tracker playback rate for C-4, relnote 0
CYC = 32             # samples per single cycle -> 8363/32 = 261.34 Hz = C-4

def _norm(w, peak=1.0):
    m = np.max(np.abs(w))
    return w * (peak / m) if m > 0 else w

def pulse(duty, n=CYC):
    """Zero-mean pulse wave, normalised to peak 1.0."""
    k = int(round(n * duty))
    w = np.where(np.arange(n) < k, 1.0, -duty / (1.0 - duty))
    return w

def square(n=CYC):
    return pulse(0.5, n)

def triangle(n=CYC):
    t = np.arange(n) / n
    return 4.0 * np.abs(t - 0.5) - 1.0

def saw(n=CYC):
    return 2.0 * (np.arange(n) / n) - 1.0

def basswave(n=CYC):
    w = 0.78 * triangle(n) + 0.34 * square(n)
    return _norm(w, 0.98)

def _fadeout(w, n=64):
    n = min(n, len(w))
    w = w.copy()
    w[-n:] *= np.linspace(1, 0, n)
    return w

def kick():
    N = int(0.24 * SR)
    t = np.arange(N) / SR
    f = 46.0 + (170.0 - 46.0) * np.exp(-t / 0.026)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.070)
    click = 0.30 * np.sin(2 * np.pi * 1500 * t) * np.exp(-t / 0.0022)
    w = body + click
    w = np.tanh(1.6 * w) / np.tanh(1.6)
    w = _fadeout(w, 200)
    return _norm(w, 0.97)

def snare():
    rng = np.random.RandomState(7)
    N = int(0.20 * SR)
    t = np.arange(N) / SR
    n = rng.uniform(-1, 1, N)
    hp = np.concatenate([[0.0], np.diff(n)])
    hp2 = np.concatenate([[0.0], np.diff(hp)])
    env_n = np.exp(-t / 0.042)
    f = 175.0 + 70.0 * np.exp(-t / 0.012)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.038)
    w = 0.80 * hp2 * env_n + 0.55 * tone
    w = _fadeout(w, 200)
    return _norm(w, 0.72)

def hat():
    rng = np.random.RandomState(11)
    N = int(0.055 * SR)
    t = np.arange(N) / SR
    n = rng.uniform(-1, 1, N)
    hp = np.concatenate([[0.0], np.diff(n)])
    hp2 = np.concatenate([[0.0], np.diff(hp)])
    env = np.exp(-t / 0.011)
    w = hp2 * env
    w = _fadeout(w, 60)
    return _norm(w, 0.55)

def openhat():
    rng = np.random.RandomState(13)
    N = int(0.16 * SR)
    t = np.arange(N) / SR
    n = rng.uniform(-1, 1, N)
    hp = np.concatenate([[0.0], np.diff(n)])
    hp2 = np.concatenate([[0.0], np.diff(hp)])
    env = np.exp(-t / 0.040)
    w = hp2 * env
    w = _fadeout(w, 150)
    return _norm(w, 0.55)

def crash():
    rng = np.random.RandomState(17)
    N = int(0.52 * SR)
    t = np.arange(N) / SR
    n = rng.uniform(-1, 1, N)
    hp = np.concatenate([[0.0], np.diff(n)])
    hp2 = np.concatenate([[0.0], np.diff(hp)])
    env = np.exp(-t / 0.13)
    w = hp2 * env
    w = _fadeout(w, 400)
    return _norm(w, 0.62)

def pluck_pulse(duty=0.25, N=None):
    """Short decaying pulse blip (for stabs)."""
    N = N or int(0.16 * SR)
    t = np.arange(N) / SR
    cyc = np.round(CYC * 0 + CYC)
    ph = (np.arange(N) % CYC) / CYC
    w = np.where(ph < duty, duty, -(1 - duty))
    env = np.exp(-t / 0.055)
    w = w * env
    return _fadeout(_norm(w, 0.9), 100)


def riser(dur=0.62):
    """Rising chirp + noise whoosh for transitions."""
    N = int(dur * SR)
    t = np.arange(N) / SR
    f0, f1 = 190.0, 2700.0
    f = f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.where((ph / (2 * np.pi)) % 1.0 < 0.5, 1.0, -1.0) * 0.42
    rng = np.random.RandomState(23)
    nz = rng.uniform(-1, 1, N)
    hp = np.concatenate([[0.0], np.diff(nz)])
    env = (t / dur) ** 1.7
    w = (tone * 0.75 + hp * 0.45) * env
    return _norm(_fadeout(w, 260), 0.80)

def zap(dur=0.20):
    """Short downward blip."""
    N = int(dur * SR)
    t = np.arange(N) / SR
    f = 1800.0 * (90.0 / 1800.0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    w = np.sign(np.sin(ph)) * 0.5 * np.exp(-t / 0.05)
    return _norm(_fadeout(w, 120), 0.8)
