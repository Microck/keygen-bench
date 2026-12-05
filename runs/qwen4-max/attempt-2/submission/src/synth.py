"""Original sound material for the keygen tune, synthesised with NumPy.
All samples are stored at SR = 33452 Hz (= 8363 * 4) and use relative note +24,
so that pattern note numbers map 1:1 to real pitches (note 49 = C-4 = 261.63 Hz).
"""
import numpy as np

SR = 33452
REL = 24
C4 = 261.6255653

def note_freq(n):
    return C4 * 2.0 ** ((n - 49) / 12.0)

def t_axis(n):
    return np.arange(n) / SR

def harm(f, n, amps, phases=None, duty=None):
    """additive band limited tone; amps = list of harmonic amplitudes (h=1..)"""
    t = t_axis(n)
    out = np.zeros(n)
    for i, a in enumerate(amps):
        h = i + 1
        if a == 0: continue
        ph = 0.0 if phases is None else phases[i]
        out += a * np.sin(2*np.pi*h*f*t + ph)
    return out

def saw_amps(nh, tilt=1.0):
    return [tilt**i / (i+1) for i in range(nh)]

def pulse_amps(nh, duty=0.25):
    # sine-series of a pulse wave
    return [2.0/(np.pi*(i+1)) * np.sin(np.pi*(i+1)*duty) * 2.0 for i in range(nh)]

def square_amps(nh):
    return [ (1.0/(i+1)) if (i+1) % 2 == 1 else 0.0 for i in range(nh)]

def lowpass(x, cutoff):
    """simple one pole lowpass, cutoff in Hz"""
    a = np.exp(-2*np.pi*cutoff/SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc = (1-a)*x[i] + a*acc
        y[i] = acc
    return y

def lowpass_fft(x, cutoff, slope=6):
    """zero phase spectral lowpass with soft knee"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1/SR)
    g = 1.0/np.sqrt(1.0+(f/max(cutoff,1.0))**(2*slope))
    return np.fft.irfft(X*g, len(x))

def highpass_fft(x, cutoff, slope=4):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1/SR)
    g = 1.0 - 1.0/np.sqrt(1.0+(f/max(cutoff,1.0))**(2*slope))
    return np.fft.irfft(X*g, len(x))

def bandpass_fft(x, lo, hi, slope=4):
    return highpass_fft(lowpass_fft(x, hi, slope), lo, slope)

def env_exp(n, tau, a=0.002):
    """attack a seconds then exponential decay tau seconds"""
    t = t_axis(n)
    e = np.exp(-t/tau)
    at = np.minimum(t/max(a,1e-6), 1.0)
    return e*at

def noise(n, seed=0):
    rng = np.random.default_rng(seed)
    return rng.uniform(-1, 1, n)

def normalize(x, peak=0.95):
    m = np.max(np.abs(x))
    if m < 1e-9: return x
    return x * (peak/m)

def noise_shape(x, bits=8, order=2, seed=1):
    """quantise float [-1,1] to signed int with noise shaped dither"""
    levels = 2**(bits-1)
    rng = np.random.default_rng(seed)
    # TPDF dither at 1 LSB then error feedback noise shaping
    d = (rng.uniform(0,1,len(x)) - rng.uniform(0,1,len(x))) / levels
    y = np.clip(x + d, -1.0, 1.0) * levels
    out = np.empty(len(x), dtype=np.int32)
    e1 = 0.0; e2 = 0.0
    lim = levels - 1
    for i in range(len(y)):
        if order == 1:
            u = y[i] + e1
        else:
            u = y[i] + 2.0*e1 - e2
        q = int(np.clip(np.rint(u), -levels, lim))
        e2 = e1
        e1 = u - q
        # keep shaper stable
        if e1 > 4: e1 = 4
        if e1 < -4: e1 = -4
        out[i] = q
    return out

def to_sample(x, bits=8, peak=0.95, seed=1):
    x = normalize(np.asarray(x, dtype=np.float64), peak)
    if bits == 8:
        q = noise_shape(x, 8, 2, seed)
        return (q*256).astype(np.int16)
    return np.clip(np.rint(x*32767), -32768, 32767).astype(np.int16)

def loop_len(k, f=C4):
    return int(round(SR*k/f))

def make_loop(wave_fn, k=16, f=C4, attack=0.004, xfade=0):
    """wave_fn(phase_cycles) -> value ; builds attack + seamless loop"""
    L = loop_len(k, f)
    # loop body: phase goes 0..k
    ph = np.arange(L)/L*k
    body = wave_fn(ph)
    if xfade > 0:
        n = min(xfade, L//4)
        # crossfade tail into head to hide detune discontinuity
        tail = body[-n:].copy()
        w = np.linspace(0, 1, n)
        body[:n] = body[:n]*w + tail*(1-w)
        body = body[:-n] if False else body
    a = int(attack*SR)
    if a > 0:
        ph_a = np.arange(a)/L*k
        att = wave_fn(ph_a) * np.linspace(0, 1, a)**1.5
        data = np.concatenate([att, body])
        return data, a, L
    return body, 0, L
