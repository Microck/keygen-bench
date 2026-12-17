"""High-quality sample synthesis with anti-aliasing and proper envelopes."""
import numpy as np

SR = 8363

def t_axis(n, sr=SR):
    return np.arange(n)/sr

def adsr(n, sr=SR, a=0.005, d=0.08, s=0.6, r=0.06):
    e = np.zeros(n)
    ai = min(n, max(1, int(a*sr)))
    e[:ai] = np.linspace(0, 1, ai)
    di = min(n-ai, max(1, int(d*sr)))
    if di > 0:
        e[ai:ai+di] = np.linspace(1, s, di)
    e[ai+di:] = s
    ri = min(n, max(1, int(r*sr)))
    if ri > 0:
        e[n-ri:] *= np.linspace(1, 0, ri)
    return e

def perc_env(n, sr=SR, attack=0.002, decay=0.25, curve=3.0):
    e = np.zeros(n)
    ai = min(n, max(1, int(attack*sr)))
    e[:ai] = np.linspace(0, 1, ai)
    rest = n - ai
    if rest > 0:
        e[ai:] = np.exp(-np.linspace(0, 1, rest)*curve*(rest/sr)/max(decay,1e-6))
    return e

def sine(freq, n, sr=SR, phase=0.0):
    t = np.arange(n)/sr
    return np.sin(2*np.pi*(t*freq + phase))

def bl_saw(freq, n, sr=SR, phase=0.0):
    """Band-limited sawtooth via additive synthesis."""
    t = np.arange(n)/sr
    y = np.zeros(n)
    max_harm = max(1, int(sr/2/freq))
    for h in range(1, max_harm+1):
        y += np.sin(2*np.pi*freq*h*t + h*phase)/h
    return y*2/np.pi

def bl_square(freq, n, sr=SR, duty=0.5):
    t = np.arange(n)/sr
    y = np.zeros(n)
    max_harm = max(1, int(sr/2/freq))
    for h in range(1, max_harm+1):
        y += np.sin(2*np.pi*freq*h*t)*np.sin(np.pi*h*duty)/(np.pi*h)
    return y*2

def bl_tri(freq, n, sr=SR):
    t = np.arange(n)/sr
    y = np.zeros(n)
    max_harm = max(1, int(sr/2/freq))
    for h in range(1, max_harm+1, 2):
        y += ((-1)**((h-1)//2)) * np.sin(2*np.pi*freq*h*t)/(h*h)
    return y*8/np.pi**2

def noise(n, seed=0):
    rng = np.random.default_rng(seed)
    return rng.uniform(-1, 1, n)

def _onepole_lp(x, cutoff, sr):
    alpha = 1 - np.exp(-2*np.pi*cutoff/sr)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += alpha*(x[i]-acc)
        y[i] = acc
    return y

def _onepole_hp(x, cutoff, sr):
    return x - _onepole_lp(x, cutoff, sr)

def lowpass(x, cutoff, sr=SR, order=2):
    y = x
    for _ in range(order):
        y = _onepole_lp(y, cutoff, sr)
    return y

def highpass(x, cutoff, sr=SR, order=1):
    y = x
    for _ in range(order):
        y = _onepole_hp(y, cutoff, sr)
    return y

def bandpass(x, lo, hi, sr=SR):
    return lowpass(highpass(x, lo, sr), hi, sr)

def soft_clip(x, drive=2.0):
    return np.tanh(x*drive)/np.tanh(drive)

def normalize(x, peak=0.95):
    m = np.abs(x).max()
    return x*(peak/m) if m > 0 else x

def fade_edges(x, sr=SR, fin=0.001, fout=0.005):
    n = len(x); y = x.copy()
    a = min(n, max(1, int(fin*sr))); y[:a] *= np.linspace(0, 1, a)
    b = min(n, max(1, int(fout*sr))); y[n-b:] *= np.linspace(1, 0, b)
    return y
