"""Helper library: build XM modules via ft2 tools, with numpy sample synthesis."""
import numpy as np, base64, json, subprocess, wave, os

SR = 8363  # XM native sample rate

def call(tool, args):
    r = subprocess.run(['ft2','call',tool,json.dumps(args)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{tool} failed: {r.stdout} {r.stderr}")
    out = r.stdout.strip()
    try:
        return json.loads(out)
    except Exception:
        return out

def pcm_b64(data, encoding='int16'):
    if encoding == 'int16':
        pcm = (np.clip(data,-1,1) * 32767).astype('<i2')
    else:
        pcm = np.clip(data,-1,1).astype('<f4')
    return base64.b64encode(pcm.tobytes()).decode()

def new_module(channels=16, name="tune"):
    call('module_new', {"channels": channels, "name": name})

def make_sample(instrument, slot, data, name, volume=64, panning=128,
                loop=False, loop_start=0, loop_length=None, relative_note=0,
                finetune=0, encoding='int16', flags=None):
    if loop_length is None:
        loop_length = len(data) - loop_start if loop else 0
    if flags is None:
        flags = 1 if loop else 0   # XM: 1 = loop, 2 = 16-bit? (we'll verify)
    call('sample_create_from_pcm', {"instrument": instrument, "sample": slot,
        "pcm": pcm_b64(data, encoding), "encoding": encoding, "name": name})
    args = {"instrument": instrument, "sample": slot, "name": name,
            "volume": volume, "panning": panning, "finetune": finetune,
            "relative_note": relative_note, "loop_start": loop_start,
            "loop_length": loop_length, "flags": flags}
    call('sample_set', args)
    call('instrument_set', {"instrument": instrument, "name": name})

def set_pattern(pattern, rows=64):
    call('pattern_clear', {"pattern": pattern})
    call('pattern_set_length', {"pattern": pattern, "rows": rows})

def put(pattern, row, channel, note=None, instrument=None, volume=None, effect=None, param=None):
    args = {"pattern": pattern, "row": row, "channel": channel}
    if note is not None: args["note"] = note
    if instrument is not None: args["instrument"] = instrument
    if volume is not None: args["volume"] = volume
    if effect is not None: args["effect"] = effect
    if param is not None: args["effect_param"] = param
    call('pattern_set_cell', args)

def set_song(name=None, bpm=125, speed=6, length=1, loop_start=0, channels=None):
    args = {"bpm": bpm, "speed": speed, "length": length, "loop_start": loop_start}
    if name: args["name"] = name
    if channels: args["channels"] = channels
    call('song_set', args)

def set_order(pos, pattern):
    call('order_set', {"position": pos, "pattern": pattern})

def save(path, fmt='xm'):
    call('module_save', {"path": path, "format": fmt})

def render(path, rate=44100, bits=16, amp=1, loops=1, start=0, stop=0):
    return call('module_render', {"path": path, "rate": rate, "bits": bits,
        "amp": amp, "loops": loops, "start": start, "stop": stop})

def load_wav(path):
    w = wave.open(path); sr = w.getframerate(); n = w.getnframes(); ch = w.getnchannels()
    d = np.frombuffer(w.readframes(n), dtype='<i2').astype(float)/32768
    if ch == 2: d = d.reshape(-1,2)
    return sr, d

# ---------- synthesis helpers ----------
def env_ad(n, sr, attack=0.005, decay=0.2, sustain=0.0, release=0.05, curve=2.0):
    """Simple ADSR-ish envelope, n samples."""
    t = np.arange(n)/sr
    dur = n/sr
    e = np.ones(n)
    a = max(1, int(attack*sr)); e[:a] = np.linspace(0,1,a)
    d = max(1, int(decay*sr))
    if a+d < n:
        e[a:a+d] = np.linspace(1, sustain, d)**curve if sustain>0 else np.linspace(1,0,d)**curve
        e[a+d:] = sustain
    # release at end
    r = max(1, int(release*sr))
    if r < n: e[-r:] *= np.linspace(1,0,r)
    return e

def adsr(n, sr, a=0.005, d=0.1, s=0.7, r=0.1):
    t = np.arange(n)/sr; dur = n/sr
    e = np.zeros(n)
    ai = min(n, max(1,int(a*sr)))
    e[:ai] = np.linspace(0,1,ai)
    di = min(n-ai, max(1,int(d*sr)))
    if di>0: e[ai:ai+di] = np.linspace(1,s,di)
    e[ai+di:] = s
    ri = min(n, max(1,int(r*sr)))
    if ri>0: e[n-ri:] *= np.linspace(1,0,ri)
    return e

def saw(freq, n, sr, phase=0.0):
    t = np.arange(n)/sr
    ph = (t*freq + phase) % 1.0
    return 2*ph - 1

def square(freq, n, sr, duty=0.5, phase=0.0):
    t = np.arange(n)/sr
    ph = (t*freq + phase) % 1.0
    return np.where(ph < duty, 1.0, -1.0)

def sine(freq, n, sr, phase=0.0):
    t = np.arange(n)/sr
    return np.sin(2*np.pi*(t*freq + phase))

def noise(n, seed=0):
    rng = np.random.default_rng(seed)
    return rng.uniform(-1,1,n)

def lowpass(x, cutoff, sr, order=2):
    """Simple one-pole cascade lowpass."""
    y = x.copy()
    alpha = 1 - np.exp(-2*np.pi*cutoff/sr)
    for _ in range(order):
        out = np.empty_like(y); acc = 0.0
        # vectorized-ish via lfilter-like recursion (use scipy-free approach)
        # use np.frompyfunc? Simpler: use scipy if available
        try:
            from scipy.signal import lfilter
            b = [alpha]; a = [1, -(1-alpha)]
            y = lfilter(b, a, y)
        except Exception:
            # manual loop (slow but ok for short samples)
            out = np.empty_like(y)
            for i in range(len(y)):
                acc += alpha*(y[i]-acc); out[i]=acc
            y = out
    return y

def highpass(x, cutoff, sr, order=1):
    lp = lowpass(x, cutoff, sr, order)
    return x - lp

def bandpass(x, lo, hi, sr):
    return lowpass(highpass(x, lo, sr), hi, sr)

def soft_clip(x, drive=1.0):
    return np.tanh(x*drive)/np.tanh(drive)

def normalize(x, peak=0.9):
    m = np.abs(x).max()
    return x*(peak/m) if m>0 else x

def fade(x, sr, fin=0.002, fout=0.01):
    n = len(x); y = x.copy()
    a = min(n, max(1,int(fin*sr))); y[:a] *= np.linspace(0,1,a)
    b = min(n, max(1,int(fout*sr))); y[n-b:] *= np.linspace(1,0,b)
    return y

# note name -> midi number (C-1 = 0? FT2: C-1 is lowest). We'll map using semitone names.
NOTES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def note_to_midi(name):
    """FT2 style: C-1 = midi 0? Actually FT2 C-1 = note 1 in 1-based. We'll use C-4 = 60 (midi) convention?"""
    name = name.strip()
    if name in ('','...'): return None
    if name.lower() in ('off','==='): return 'off'
    letter = name[0].upper()
    if letter not in NOTES: return None
    idx = NOTES.index(letter)
    rest = name[1:]
    # accidental
    if rest and rest[0] in '#b':
        if rest[0]=='#': idx += 1
        else: idx -= 1
        rest = rest[1:]
    octave = int(rest)
    # FT2: C-1 is the lowest note; MIDI C-1 = 0? In FT2, C-1 corresponds to sample rate base.
    # We'll define midi = (octave+1)*12 + idx  (so C-4 = 60)
    return (octave+1)*12 + idx

def midi_to_freq(m):
    return 440.0 * 2**((m-69)/12)
