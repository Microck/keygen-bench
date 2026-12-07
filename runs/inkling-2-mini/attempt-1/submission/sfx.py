"""Original sound design: synthesized samples for the KEYFORGE tune."""
import numpy as np, base64

SR = 62469

def b64_int16(samples):
    arr = np.asarray(samples, dtype=np.float32)
    arr = np.clip(arr, -1.0, 1.0)
    return base64.b64encode((arr*32767).astype(np.int16).tobytes()).decode('ascii')

def one_pole_lp(y, fc, sr=SR):
    k = 1.0 - np.exp(-2*np.pi*fc/sr)
    out = np.zeros_like(y)
    acc = 0.0
    for i in range(len(y)):
        acc += k*(y[i]-acc)
        out[i] = acc
    return out

def one_pole_hp(y, fc, sr=SR):
    return y - one_pole_lp(y, fc, sr)

def kick(sr=SR):
    t = np.arange(int(sr*0.36))/sr
    phase = 2*np.pi*(37*t + (130-37)*(np.exp(-t/0.085)-1)/(np.log(0.05)*0.085+1e-9)*0)  # placeholder
    # pitch drop curve 160 -> 42
    f = 42.0 + (160.0-42.0)*np.exp(-t/0.055)
    phase = 2*np.pi*np.cumsum(f)/sr
    body = np.sin(phase) * np.exp(-t/0.085)
    click = np.random.default_rng(1).standard_normal(len(t)) * np.exp(-t/0.004) * 0.7
    out = body*0.9 + click
    out = out - np.mean(out)
    scale = 0.95 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def snare(sr=SR):
    t = np.arange(int(sr*0.24))/sr
    noise = np.random.default_rng(2).standard_normal(len(t))
    body = np.sin(2*np.pi*185*t) * np.exp(-t/0.008) * 0.85
    n = one_pole_hp(noise, 1800, sr)*0.9 + one_pole_lp(noise, 1800, sr)*0.35
    n = n * np.exp(-t/0.075)
    out = body + n
    scale = 0.88 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def open_snare(sr=SR):
    t = np.arange(int(sr*0.42))/sr
    noise = np.random.default_rng(3).standard_normal(len(t))
    n = one_pole_hp(noise, 1200, sr)
    n = n * np.exp(-t/0.16)
    out = n
    scale = 0.85 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def closed_hat(sr=SR):
    t = np.arange(int(sr*0.06))/sr
    noise = np.random.default_rng(4).standard_normal(len(t))
    n = one_pole_hp(noise, 9500, sr)
    n = n * np.exp(-t/0.018)
    scale = 0.85 / max(np.max(np.abs(n)), 1e-9)
    return (n*scale).astype(np.float32)

def open_hat(sr=SR):
    t = np.arange(int(sr*0.30))/sr
    noise = np.random.default_rng(5).standard_normal(len(t))
    n = one_pole_hp(noise, 7500, sr)
    n = n * np.exp(-t/0.09)
    scale = 0.75 / max(np.max(np.abs(n)), 1e-9)
    return (n*scale).astype(np.float32)

def bass(sr=SR):
    """Saw bass at native A2=110 Hz."""
    dur = 0.42
    t = np.arange(int(sr*dur))/sr
    freq = 110.0
    saw = (2*(freq*t - np.floor(freq*t + 0.5)))
    sub = np.sin(2*np.pi*freq*t)*0.55
    s = one_pole_lp(saw*0.85 + sub*0.5, 900, sr)
    env = np.exp(-t/0.30)
    out = s * env
    scale = 0.9 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def lead(sr=SR):
    """Bright detuned saw lead at native A4=440 Hz."""
    dur = 0.55
    t = np.arange(int(sr*dur))/sr
    freq = 440.0
    phases = np.cumsum(np.array([freq*(1-0.006)*t, freq*(1+0.006)*t]), axis=0)
    saw = np.sign(np.sin(np.pi*2*(freq*0.9997*t)))*0  # unused placeholder
    f1 = freq*(1-0.005); f2 = freq*(1+0.005)
    saw = (2*(f1*t - np.floor(f1*t+0.5)) + 2*(f2*t - np.floor(f2*t+0.5)))/2
    s = one_pole_lp(saw, 4500, sr)
    # bright top chirp
    chirp = np.sin(2*np.pi*(freq*4 - (t*300.0))*t)*0.05
    env = np.exp(-t/0.32)
    out = s*0.75 + chirp
    out = out * np.exp(-t/0.32)
    scale = 0.85 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def arp(sr=SR):
    """Short pluck at native A5=880 Hz."""
    dur = 0.22
    t = np.arange(int(sr*dur))/sr
    freq = 880.0
    f1 = freq*(1-0.004); f2 = freq*(1+0.004)
    saw = (2*(f1*t - np.floor(f1*t+0.5)) + 2*(f2*t - np.floor(f2*t+0.5)))/2
    s = one_pole_lp(saw, 3500, sr)
    env = np.exp(-t/0.075)
    out = s * env
    scale = 0.8 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def pad(sr=SR):
    """Slow pad at native A3=220 Hz."""
    dur = 1.7
    t = np.arange(int(sr*dur))/sr
    freq = 220.0
    saw1 = 2*(freq*0.997*t - np.floor(freq*0.997*t+0.5))
    saw2 = 2*(freq*1.003*t - np.floor(freq*1.003*t+0.5))
    saw3 = 2*(freq*1.02*t - np.floor(freq*1.02*t+0.5))  # fifth-ish
    s = one_pole_lp((saw1+saw2+saw3)/3*1.5, 1500, sr)
    env = np.exp(-t/1.15)
    atk = np.minimum(1.0, t/0.08)
    out = s * env * atk
    scale = 0.55 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def crash(sr=SR):
    """Short crash/impact at native scale."""
    t = np.arange(int(sr*0.62))/sr
    noise = np.random.default_rng(6).standard_normal(len(t))
    n = one_pole_hp(noise, 2800, sr)
    body = np.sin(2*np.pi*60*t)*np.exp(-t/0.18)*0.9
    out = n*0.75 + body
    out = out*np.exp(-t/0.30)
    scale = 0.92 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

def perc(sr=SR):
    """Short rim/maraca blip for texture."""
    t = np.arange(int(sr*0.09))/sr
    tone = np.sin(2*np.pi*2100*t) * np.exp(-t/0.012)
    noise = np.random.default_rng(7).standard_normal(len(t)) * np.exp(-t/0.008)
    out = tone + noise*0.6
    scale = 0.7 / max(np.max(np.abs(out)), 1e-9)
    return (out*scale).astype(np.float32)

ALL = {
    'kick': (kick, (32,)),       # rel note placeholder -> 32? no
    'snare': (snare, ()),
    'open_snare': (open_snare, ()),
    'closed_hat': (closed_hat, ()),
    'open_hat': (open_hat, ()),
    'bass': (bass, ()),
    'lead': (lead, ()),
    'arp': (arp, ()),
    'pad': (pad, ()),
    'crash': (crash, ()),
    'perc': (perc, ()),
}

def get(name):
    maker, _ = ALL[name]
    return maker()

if __name__ == '__main__':
    for name in ALL:
        w = get(name)
        print(name, len(w), 'peak', np.max(np.abs(w)), 'sec', round(len(w)/SR,3))
