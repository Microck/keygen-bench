"""Sample synthesis helpers for the keygen tune."""
import numpy as np, wave, json, math

RATE = 44100
NOTE_NAMES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
REF_HZ = 261.6256          # engine note 'C-4' -> content frequency heard at native rate
REF_NOTE_INT = 49          # 'C-4' == note integer 49 in this engine (C-0 == 1)

# ---------------------------------------------------------------- note utils
def note_int(name):
    """'F#3' -> integer note number using the engine convention (C-0 = 1)."""
    s = name.strip().replace(' ', '')
    if not s or s[0] not in 'ABCDEFG':
        raise ValueError('bad note %r' % name)
    letter = s[0]; i = 1; acc = 0
    while i < len(s) and s[i] in '#b':
        acc += 1 if s[i] == '#' else -1
        i += 1
    try:
        oct_ = int(s[i:].replace('-', ''))
    except ValueError:
        raise ValueError('bad octave in %r' % name)
    idx = NOTE_NAMES.index(letter) + acc
    n = idx + 1 + 12*oct_
    if n < 1 or n > 96:
        raise ValueError('note out of range %r' % name)
    return n

def shift(note, semis):
    """transpose a note (name or int) by semitones -> integer note number"""
    n = note_int(note) if isinstance(note, str) else int(note)
    n += semis
    if n < 1 or n > 96:
        raise ValueError('out of range %s %+d' % (note, semis))
    return n

def nm(n):
    """integer note number -> display name like 'F#3'"""
    return '%s%s%d' % (NOTE_NAMES[(n-1) % 12], '', (n-1)//12)

def ni(x):
    return note_int(x) if isinstance(x, str) else int(x)

def hz(note):
    """frequency that a note implies if content were tuned to REF_HZ at C-4"""
    return REF_HZ * 2.0 ** ((ni(note) - REF_NOTE_INT) / 12.0)

def rate_of(note):
    """playback rate multiplier for a note"""
    return 2.0 ** ((ni(note) - REF_NOTE_INT) / 12.0)

def choose_offset(sounding, allow=(-36,-24,-12,0,12,24,36), cap=9000.0, min_bw=3000.0):
    """pick the instrument octave offset that yields the most usable harmonics
    while keeping playback alias-free (bandwidth limited by the extreme rates)."""
    best = None
    for off in allow:
        try:
            wr = [shift(n, off) for n in sounding]
        except ValueError:
            continue
        rs = [rate_of(w) for w in wr]
        bw = 0.45*RATE*min(min(r, 1.0/r) for r in rs)
        if bw < min_bw:
            continue
        fc = REF_HZ * 2.0 ** (-off/12.0)
        nh = min(bw, cap)/fc
        score = (round(nh, 3), round(bw, 1), -abs(off))
        if best is None or score > best[0]:
            best = (score, off, bw, wr, fc, nh)
    if best is None:
        raise ValueError('no valid offset for %r' % (sounding,))
    _, off, bw, wr, fc, nh = best
    return off, bw, wr


def choose_offset2(sounding, **kw):
    off, bw, wr = choose_offset(sounding, **kw)
    fc = REF_HZ * 2.0 ** (-off/12.0)
    return off, bw, wr, fc

# ---------------------------------------------------------------- dsp utils
def norm(x, peak=0.95):
    m = np.max(np.abs(x))
    if m <= 0: return x
    return x * (peak/m)

def write_wav(path, x, rate=RATE):
    x = np.clip(np.asarray(x, dtype=np.float64), -1.0, 1.0)
    d = (x*32767.0).astype('<i2')
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes(d.tobytes()); w.close()
    return len(d)

def soft(x, drive=1.6):
    return np.tanh(x*drive)/math.tanh(drive)

def fft_shape(x, curve_fn, zero=0.0):
    """shape the spectrum of x with a smooth curve given in Hz"""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0/RATE)
    X *= curve_fn(f)
    y = np.fft.irfft(X, n=len(x))
    if zero:
        y[:zero] = 0.0
    return y

def lp(fcut, order=4):
    def c(f):
        return 1.0/np.sqrt(1.0+(f/max(fcut,1e-6))**(2*order))
    return c

def hp(fcut, order=4):
    def c(f):
        return 1.0/np.sqrt(1.0+(max(fcut,1e-6)/np.maximum(f,1e-6))**(2*order))
    return c

def bp(lo, hi, order=3):
    def c(f):
        return (1.0/np.sqrt(1.0+(lo/np.maximum(f,1e-6))**(2*order))) * (1.0/np.sqrt(1.0+(f/max(hi,1e-6))**(2*order)))
    return c

def peak_at(fc, q=2.0, gain=1.0):
    def c(f):
        x = (f - fc)/(fc/q if fc else 1.0)
        return gain/np.sqrt(1.0+x*x*4)
    return c

def noise(n, seed=0):
    rng = np.random.default_rng(seed)
    return rng.standard_normal(n)

def adsr(n, a, d, s, r, rate=RATE, sustain_level=1.0, total=None):
    """simple AD(S)R envelope over n samples; a,d,r in seconds"""
    t = np.arange(n)/rate
    na, nd, nr = int(a*rate), int(d*rate), int(r*rate)
    e = np.ones(n)
    if na > 0:
        e[:na] = np.linspace(0, 1, na)**1.2
    if nd > 0 and na+nd <= n:
        seg = np.linspace(1, sustain_level, nd)
        e[na:na+nd] = seg
    if na+nd < n:
        e[na+nd:] = sustain_level
    if nr > 0 and nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)**1.5
    return e

def decay_env(n, tau, rate=RATE, attack=0.002, floor=0.0):
    t = np.arange(n)/rate
    e = np.exp(-t/tau)
    na = max(1, int(attack*rate))
    e[:na] *= np.linspace(0, 1, na)
    e = np.maximum(e, floor*e)
    return e

def harm_sum(f0, nh, amps, phases, n, rate=RATE, sweep=None):
    """sum of harmonics; amps/phases lists; sweep optional callable(k,t)->gain"""
    t = np.arange(n)/rate
    out = np.zeros(n)
    for k in range(1, nh+1):
        f = f0*k
        if f >= rate*0.499: break
        a = amps[k-1] if k-1 < len(amps) else 0.0
        if a <= 0: continue
        p = phases[k-1] if k-1 < len(phases) else 0.0
        s = np.sin(2*math.pi*f*t + p)
        if sweep is not None:
            s = s*sweep(k, t)
        out += a*s
    return out

def best_loop(f0, dur_min=1.5, dur_max=3.4, rate=RATE):
    """find integer loop length L (samples) with tiny phase slip; prefers longer loops"""
    lo, hi = int(dur_min*rate), int(dur_max*rate)
    Ls = np.arange(lo, hi+1, dtype=np.float64)
    x = f0*Ls/rate
    err = np.abs(x - np.round(x))
    emin = float(err.min())
    thr = max(emin*4.0, 2e-5)
    cand = np.nonzero(err <= thr)[0]
    i = int(cand[-1])
    return int(Ls[i]), int(round(x[i])), float(err[i])
