"""All sound material, synthesised from scratch (additive / FM / shaped noise)."""
import numpy as np
from xmlib import Sample, Instrument
SR = 44100
rng = np.random.default_rng(1911)

def seed(key):
    import zlib
    rng.bit_generator.state = np.random.default_rng(zlib.crc32(key.encode())).bit_generator.state

def f_of(m): return 440.0 * 2 ** ((m - 69) / 12)
def norm(x, p=0.98): return x / (np.abs(x).max() + 1e-12) * p
def fade(x, n_in=0, n_out=0):
    x = x.copy()
    if n_in: x[:n_in] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(n_in) / n_in)
    if n_out: x[-n_out:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(1, n_out + 1) / n_out)
    return x
def fft_shape(x, gain, circular=False):
    """zero-phase filter; gain(f) -> magnitude"""
    n = len(x); m = n if circular else int(2 ** np.ceil(np.log2(n * 2)))
    X = np.fft.rfft(x, m); f = np.fft.rfftfreq(m, 1 / SR)
    return np.fft.irfft(X * gain(f), m)[:n]
def lp(fc, order=2): return lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order))
def hp(fc, order=2): return lambda f: (np.maximum(f, 1e-9) / fc) ** order / np.sqrt(1 + (f / fc) ** (2 * order))
def bp(lo, hi, o=2): return lambda f: hp(lo, o)(f) * lp(hi, o)(f)
def peak(fc, g, q=1.0): return lambda f: 1 + (g - 1) * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / fc) * q * 2) ** 2)
def noise(n): return rng.standard_normal(n)
def reverb_ir(sec, tau, lo=300, hi=7000, pre=0.004):
    n = int(sec * SR); t = np.arange(n) / SR
    ir = noise(n) * np.exp(-t / tau) * np.minimum(1, t / 0.006)
    ir = fft_shape(ir, bp(lo, hi, 1)); ir = np.concatenate([np.zeros(int(pre * SR)), ir])
    return ir / np.sqrt((ir ** 2).sum())
def convolve(x, ir, n=None):
    n = n or len(x) + len(ir); m = int(2 ** np.ceil(np.log2(len(x) + len(ir))))
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:n]

def best_period(root, sr):
    f0 = f_of(root); P0 = sr / f0; best = None
    for P in range(max(8, int(P0 * 0.93)), int(P0 * 1.08) + 2):
        q = (12 * np.log2(f0 * P / 8363) + 60 - root) * 16
        e = abs(q - round(q)) + 0.02 * abs(P / P0 - 1)
        if best is None or e < best[0]: best = (e, P)
    return best[1]
def snapped_root(root, rate=SR):
    """root (float) so that a one-shot rendered at that pitch needs an exact 1/16-semitone finetune"""
    off = 12 * np.log2(rate / 8363) + 60 - root
    return root + off - round(off * 16) / 16

# ---------------------------------------------------------------- oscillator bank with perfect loops
def bank(root, cycles, voices, attack=0.0, tone=None, fmax=17000, blip=None, fenv=None, drive=0, sr=SR):
    """voices: list of (detune_cycles, phase, kind, gain, duty)  duty may be (center, depth, lfo_cycles, lfo_phase)
    Returns (data, loop_start, loop_len, rate)."""
    f0 = f_of(root); P = best_period(root, sr); rate = f0 * P
    L = cycles * P; A = int(attack * rate); n = A + L
    t = np.arange(n) - A           # t<0 : attack region, t>=0 : loop
    y = np.zeros(n)
    bl = np.zeros(n)
    if blip and A:
        semis, tau = blip; ta = np.arange(A) / rate
        dev = f0 * (2 ** (semis * np.exp(-ta / tau) / 12) - 1)   # Hz deviation
        w = np.ones(A); m = min(A, int(0.25 * A)); w[-m:] = 0.5 + 0.5 * np.cos(np.pi * np.arange(m) / m)
        ph = np.cumsum(dev * w) / rate; bl[:A] = ph - ph[-1]
    if fenv is not None:
        fs, fe, tau, q = fenv
        ta = np.arange(A) / rate; e = np.zeros(n)
        e[:A] = np.clip((np.exp(-ta / tau) - np.exp(-A / rate / tau)) / (1 - np.exp(-A / rate / tau)), 0, 1)
        fc = fe * (fs / fe) ** e
    for (d, ph, kind, g, duty) in voices:
        c = cycles + d if not isinstance(d, tuple) else d[0] * cycles + d[1]
        base = c * t / L + ph + bl * c / cycles
        fv = f0 * c / cycles
        if kind == 'pulse':
            if isinstance(duty, tuple):
                dc, dd, lc, lp_ = duty; dt = dc + dd * np.sin(2 * np.pi * (lc * t / L + lp_))
            else: dt = duty
        H = int(fmax // fv)
        for h in range(1, H + 1):
            if kind == 'saw': a = 1.0 / h
            elif kind == 'sine':
                if h > 1: break
                a = 1.0
            elif kind == 'square': a = (1.0 / h) if h & 1 else 0
            elif kind == 'tri': a = (1.0 / h ** 2) * (1 if (h % 4 == 1) else -1) if h & 1 else 0
            elif kind == 'pulse': a = 1.0 / h
            else: raise ValueError(kind)
            if isinstance(a, int) and a == 0: continue
            w = g * (tone(h * fv) if tone else 1.0)
            if fenv is not None:
                r = h * fv / fc; w = w / np.sqrt((1 - r * r) ** 2 + (r / q) ** 2)
            if kind == 'pulse':
                y += a * w * np.sin(np.pi * h * dt) * np.cos(2 * np.pi * h * base)
            else:
                y += a * w * np.sin(2 * np.pi * h * base)
    if drive: y = np.tanh(y / np.abs(y).max() * drive)
    return y, A, L, rate

def zones(roots, make, name, peak_=0.9, pan=128, vol=64, common=True):
    """make(root)->(data,ls,ll,rate); returns samples and keymap choosing nearest root"""
    out = []; raws = [make(r) for r in roots]
    for r, (d, a, l, rate) in zip(roots, raws):
        rms = np.sqrt((d[a:a + l] ** 2).mean()) if l else np.sqrt((d[:int(0.15 * rate)] ** 2).mean())
        out.append((d / rms, a, l, rate, r))
    pk = max(np.abs(o[0]).max() for o in out)
    ss = [Sample(d / pk * peak_, f'{name} {r}', rate, r, vol, pan, (a, l, 1) if l else None) for d, a, l, rate, r in out]
    rs = np.array(roots)
    km = lambda m: int(np.argmin(np.abs(rs - m + 0.01)))
    return ss, km

# ---------------------------------------------------------------- drums
def kick():
    n = int(0.34 * SR); t = np.arange(n) / SR
    f = 55 + 120 * np.exp(-t / 0.034) + 260 * np.exp(-t / 0.010) + 1600 * np.exp(-t / 0.0022)
    ph = 2 * np.pi * np.cumsum(f) / SR
    amp = np.where(t < 0.045, 1, np.exp(-(t - 0.045) / 0.062))
    y = np.sin(ph) * amp
    y = np.tanh(2.8 * y) / np.tanh(2.8)
    c = fft_shape(noise(n), bp(2500, 9000)) * np.exp(-t / 0.0035)
    y = np.clip(y + 0.60 * c / np.abs(c).max(), -1, 1)
    return fade(norm(y, 0.99), 4, 1500)

def snare(tail=1.0, bright=1.0):
    n = int(0.36 * SR); t = np.arange(n) / SR
    b1 = np.sin(2 * np.pi * np.cumsum(220 + 110 * np.exp(-t / 0.010)) / SR) * np.exp(-t / 0.046)
    b2 = np.sin(2 * np.pi * np.cumsum(330 + 60 * np.exp(-t / 0.010)) / SR) * np.exp(-t / 0.030)
    nz = fft_shape(noise(n), lambda f: bp(1000, 7200, 1.5)(f) * peak(3300, 1.5)(f)); nz /= np.abs(nz).max()
    nz2 = fft_shape(noise(n), bp(450, 2600, 2)); nz2 /= np.abs(nz2).max()
    y = 0.80 * b1 + 0.40 * b2 + bright * nz * (1.70 * np.exp(-t / 0.050) + 0.55 * np.exp(-t / 0.13)) + 0.60 * nz2 * np.exp(-t / 0.045)
    y = np.tanh(1.7 * y)
    ir = reverb_ir(0.26, 0.085, 500, 8000)
    y = y + tail * 0.42 * convolve(y * np.exp(-t / 0.05), ir, n)
    return fade(norm(np.tanh(2.0 * norm(y))), 4, 3000)

def big_snare():
    n = int(1.25 * SR); a = snare(0.6); b = clap(); y = np.zeros(n); y[:len(a)] += a; y[:len(b)] += .55 * b
    t = np.arange(n) / SR; ir = reverb_ir(1.1, 0.30, 350, 6500, pre=0.012)
    w = convolve(y, ir, n); w = w / np.abs(w).max()
    y = np.tanh(1.3 * norm(y)) + 0.62 * w
    return fade(norm(y), 4, 14000)

def clap(seed=0):
    n = int(0.30 * SR); t = np.arange(n) / SR; e = np.zeros(n)
    for k, d in enumerate([0, 0.0095, 0.0205, 0.0315]):
        i = int(d * SR); m = n - i; tt = t[:m]
        e[i:] = np.maximum(e[i:], np.exp(-tt / (0.0045 if k < 3 else 0.062)) * (0.8 if k < 3 else 1.0))
    y = fft_shape(noise(n), lambda f: bp(850, 6500, 2)(f) * peak(1700, 2.0, 1.5)(f)); y = y / np.abs(y).max() * e
    y = y + 0.35 * convolve(y, reverb_ir(0.22, 0.07, 700, 7000), n)
    return fade(norm(np.tanh(2.6 * norm(y))), 4, 2000)

def metal(n, base=1.0):
    t = np.arange(n) / SR; y = np.zeros(n)
    for fr in [205.3, 304.4, 369.6, 522.7, 540.0, 800.0]:
        f = fr * 1.62 * base; ph = rng.random()
        for h in range(1, int(20000 // f) + 1, 2): y += np.sin(2 * np.pi * (h * f * t + ph * h)) / h
    return y / np.abs(y).max()

def hat(dec, length, mix=0.5, lo=7200):
    n = int(length * SR); t = np.arange(n) / SR
    y = fft_shape(mix * metal(n) + (1 - mix) * 0.35 * noise(n), bp(lo, 15000, 3))
    y = y / np.abs(y).max() * (0.75 * np.exp(-t / dec) + 0.25 * np.exp(-t / (dec * 2.4)))
    return fade(norm(np.tanh(2.6 * norm(y))), 3, int(0.25 * n))

def shaker():
    n = int(0.10 * SR); t = np.arange(n) / SR
    e = np.minimum(1, t / 0.012) * np.exp(-np.maximum(0, t - 0.012) / 0.020)
    return fade(norm(fft_shape(noise(n), bp(5200, 12500, 2)) * e), 3, 600)

def ride():
    n = int(0.75 * SR); t = np.arange(n) / SR
    y = fft_shape(metal(n, 1.31), bp(3800, 14000, 2)); y /= np.abs(y).max()
    b = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate([2093 * 1.5, 4471, 5933])) / 3
    y = 0.8 * y * (0.6 * np.exp(-t / 0.05) + 0.4 * np.exp(-t / 0.22)) + 0.35 * b * np.exp(-t / 0.12)
    return fade(norm(y), 3, 4000)

def crash(sec=1.9, tau=0.52):
    n = int(sec * SR); t = np.arange(n) / SR
    nz = fft_shape(noise(n), lambda f: bp(2600, 13500, 1.5)(f)); nz /= np.abs(nz).max()
    mt = fft_shape(metal(n, 0.83 + 0.05 * rng.random()), bp(3000, 13000, 2)); mt /= np.abs(mt).max()
    y = (0.75 * nz + 0.5 * mt) * (0.45 * np.exp(-t / 0.07) + 0.55 * np.exp(-t / tau))
    return fade(norm(np.tanh(1.3 * norm(y))), 4, int(0.3 * n))

def rev_crash(sec=1.6):
    n = int(sec * SR); t = np.arange(n) / SR
    nz = fft_shape(noise(n), bp(1800, 12000, 1.5)); nz /= np.abs(nz).max()
    y = nz * (np.exp((t - sec) / 0.36))
    return fade(norm(y), 400, 250)

def riser(sec):
    """noise riser: band sweeps upward"""
    n = int(sec * SR); hop = 512; y = np.zeros(n + 4096); w = np.hanning(1024)
    nz = noise(n + 4096)
    for i in range(0, n, hop):
        p = i / n; fc = 500 * (9500 / 500) ** p
        seg = nz[i:i + 1024] * w; X = np.fft.rfft(seg); f = np.fft.rfftfreq(1024, 1 / SR)
        g = np.exp(-0.5 * (np.log2(np.maximum(f, 20) / fc) / 0.75) ** 2) + 0.15 * (f > fc)
        y[i:i + 1024] += np.fft.irfft(X * g, 1024)
    y = y[:n]; t = np.arange(n) / n
    y = y * (0.08 + 0.92 * t ** 2.2)
    return fade(norm(y), 800, 300)

def impact():
    n = int(1.5 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(36 + 70 * np.exp(-t / 0.05)) / SR) * np.exp(-t / 0.38)
    nz = fft_shape(noise(n), lp(900, 1)); nz = nz / np.abs(nz).max() * np.exp(-t / 0.20)
    y = np.tanh(1.5 * s) + 0.5 * nz
    y = y + 0.4 * convolve(nz * np.exp(-t / 0.05), reverb_ir(1.2, 0.35, 150, 3500), n)
    return fade(norm(y), 20, 12000)

def tom():
    n = int(0.36 * SR); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * np.cumsum(130.8 * (1 + 0.9 * np.exp(-t / 0.028))) / SR) * np.exp(-t / 0.10)
    nz = fft_shape(noise(n), bp(700, 6000, 1)); y = np.tanh(1.6 * y) + 0.25 * nz / np.abs(nz).max() * np.exp(-t / 0.018)
    return fade(norm(y), 5, 3000)

def zap(f1=4200, f2=160, tau=0.045, sec=0.24, duty=0.25):
    n = int(sec * SR); t = np.arange(n) / SR
    f = f2 + (f1 - f2) * np.exp(-t / tau); ph = np.cumsum(f) / SR; y = np.zeros(n)
    for h in range(1, 40):
        a = np.sin(np.pi * h * duty) / h; y += a * np.sin(2 * np.pi * h * ph) * (h * f < 17000)
    return fade(norm(y * np.exp(-t / (sec * 0.5))), 10, 1500)

# ---------------------------------------------------------------- tonal one shots
def bell(root):
    f = f_of(snapped_root(root)); sec = 1.7; n = int(sec * SR); t = np.arange(n) / SR
    y = np.zeros(n)
    for det, g in ((0.0, 0.78), (0.0016, 0.22)):
        ff = f * (1 + det)
        mod = (1.9 * np.exp(-t / 0.16) + 0.35 * np.exp(-t / 0.7)) * np.sin(2 * np.pi * 3.0 * ff * t)
        y += g * np.sin(2 * np.pi * ff * t + mod) * np.exp(-t / 0.55)
        y += g * 0.22 * np.sin(2 * np.pi * 7.02 * ff * t) * np.exp(-t / 0.045) * (7.02 * ff < 18000)
        y += g * 0.28 * np.sin(2 * np.pi * 2.0 * ff * t) * np.exp(-t / 0.40)
    y = norm(y); ir = reverb_ir(1.1, 0.40, 500, 7500)
    y = y + 0.30 * convolve(y, ir, n)
    return fade(norm(y), 30, 14000), 0, 0, SR
