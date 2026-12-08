import numpy as np

SR = 8363

def norm(x, peak=30000):
    x = np.asarray(x, dtype=np.float64)
    m = np.max(np.abs(x)) if len(x) else 0
    if m > 0:
        x = x * (peak / m)
    return np.clip(np.round(x), -32767, 32767).astype(np.int16)

def moving_avg(x, taps):
    if taps <= 1:
        return x
    k = np.ones(taps)/taps
    pad_l = taps//2
    pad_r = taps-1-pad_l
    y = np.convolve(np.pad(x, (pad_l, pad_r), mode='edge'), k, mode='valid')
    return y[:len(x)]

def base_wave(kind, phase):
    frac = phase - np.floor(phase)
    if kind=='saw':
        return 2*frac - 1
    if kind=='square':
        return np.where(frac < 0.5, 1.0, -1.0)
    if kind=='pulse':
        return np.where(frac < 0.25, 1.0, -1.0)
    if kind=='tri':
        return 2*np.abs(2*frac-1)-1
    if kind=='sine':
        return np.sin(2*np.pi*phase)
    if kind=='sawsoft':
        return (np.sin(2*np.pi*phase) + 0.45*np.sin(2*np.pi*phase*3) + 0.18*np.sin(2*np.pi*phase*5))
    if kind=='sqsoft':
        return (np.sin(2*np.pi*phase) + 0.33*np.sin(2*np.pi*phase*3))
    raise ValueError(kind)

def synth_tone(kind='saw', n_frames=8363, attack_s=0.01, decay_tau=0.35, sustain=0.55, chorus=0.0, smooth=1):
    """8 frames/cycle at tracker C-4 (1045.375 Hz).
    smooth: moving-average taps applied in frame domain (1=raw, 3=mellow)."""
    n = n_frames
    t = np.arange(n)/SR
    phase = np.arange(n)/8.0
    w = base_wave(kind, phase)
    if smooth > 1:
        w = moving_avg(w, smooth)
    if chorus > 0:
        w2 = base_wave(kind, phase*1.004+0.15)
        if smooth > 1:
            w2 = moving_avg(w2, smooth)
        w = w + chorus*w2
    env = np.ones(n)
    a = max(1,int(attack_s*SR))
    env[:a] = np.linspace(0,1,a)**1.5
    env *= sustain + (1-sustain)*np.exp(-t/decay_tau)
    return norm(w*env, 29000)

def make_kick():
    n = int(0.28*SR)
    t = np.arange(n)/SR
    f = 42 + (145-42)*np.exp(-t/0.045)
    phase = np.cumsum(f)/SR
    w = np.sin(2*np.pi*phase)
    env = np.exp(-t/0.085)
    click = np.exp(-t/0.004)*0.6*np.sin(2*np.pi*800*t)
    return norm(w*env*0.95 + click*0.25, 31000)

def make_snare(seed=7):
    rng = np.random.default_rng(seed)
    n = int(0.22*SR)
    t = np.arange(n)/SR
    noise = rng.standard_normal(n)
    smooth = np.convolve(noise, np.ones(5)/5, mode='same')
    hp = noise - np.convolve(noise, np.ones(9)/9, mode='same')
    nz = 0.65*hp + 0.45*smooth
    env = np.exp(-t/0.055)
    f = 120 + 65*np.exp(-t/0.03)
    ph = np.cumsum(f)/SR
    body = np.sin(2*np.pi*ph)*0.55*np.exp(-t/0.07)
    return norm(nz*env + body, 30000)

def make_hat(open_=False, seed=11):
    rng = np.random.default_rng(seed)
    dur = 0.20 if open_ else 0.055
    n = int(dur*SR)
    t = np.arange(n)/SR
    noise = rng.standard_normal(n)
    hp = noise - np.convolve(noise, np.ones(3)/3, mode='same')
    hp2 = np.convolve(hp, [0.5,-1,0.5], mode='same')*0.7
    env = np.exp(-t/(0.075 if open_ else 0.016))
    return norm((hp+hp2)*env, 24000)

def make_clap(seed=13):
    rng = np.random.default_rng(seed)
    n = int(0.28*SR)
    t = np.arange(n)/SR
    noise = rng.standard_normal(n)
    hp = noise - np.convolve(noise, np.ones(7)/7, mode='same')
    env = np.exp(-t/0.09)*0.8
    for c in [0.0, 0.018, 0.036]:
        env += 0.9*np.exp(-np.abs(t-c)/0.008)*(t>=c)
    return norm(hp*env, 27000)
