import numpy as np, wave, os, json, math

SR = 44100
OUT = '/workspace/work/samples'
os.makedirs(OUT, exist_ok=True)
BASE_RATE = 44172.06  # C4 playback rate at relnote 28, finetune 104

def write_wav(name, x, sr=SR, peak=None):
    x = np.asarray(x, dtype=np.float64)
    if peak is not None:
        m = np.max(np.abs(x))
        if m > 0: x = x * (peak / m)
    x = np.clip(x, -1.0, 1.0)
    y = np.round(x * 32767.0).astype('<i2')
    p = os.path.join(OUT, name + '.wav')
    with wave.open(p, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes())
    return p

def fade_edges(x, fin=0.001, fout=0.01):
    x = x.copy(); n = len(x)
    ni = min(int(fin*SR), n//2); no = min(int(fout*SR), n//2)
    if ni > 0: x[:ni] *= np.linspace(0, 1, ni, endpoint=False)**1.0
    if no > 0: x[-no:] *= np.linspace(1, 0, no, endpoint=False)**1.0
    return x

def fft_filter(x, lo=None, hi=None, slope=3):
    n = len(x)
    nfft = 1 << int(np.ceil(np.log2(max(2, n*2))))
    pad = np.zeros(nfft); pad[:n] = x
    X = np.fft.rfft(pad)
    f = np.fft.rfftfreq(nfft, 1/SR)
    H = np.ones_like(f)
    if lo is not None:
        H *= 1.0 / np.sqrt(1.0 + (lo/np.maximum(f, 1e-9))**(2*slope))
    if hi is not None:
        H *= 1.0 / np.sqrt(1.0 + (f/hi)**(2*slope))
    y = np.fft.irfft(X*H, n=nfft)[:n]
    return y

def normalize(x, peak=0.9):
    m = np.max(np.abs(x))
    return x * (peak/m) if m > 0 else x

def lowpass_tv(x, fc, sr=SR, poles=2):
    a = 1.0 - np.exp(-2*np.pi*np.asarray(fc)/sr)
    y = np.zeros_like(x)
    s1 = 0.0; s2 = 0.0
    for i in range(len(x)):
        s1 += a[i]*(x[i]-s1)
        if poles == 2:
            s2 += a[i]*(s1-s2)
            y[i] = s2
        else:
            y[i] = s1
    return y

def add_harmonic_saw(ph, K, sign=True):
    # ph: array of phase in radians (base)
    x = np.zeros_like(ph)
    for k in range(1, K+1):
        amp = (1.0/k)
        if sign and (k % 2 == 0): amp = -amp
        x += amp * np.sin(k*ph)
    return x * (2/np.pi)

def add_harmonic_square(ph, K):
    x = np.zeros_like(ph)
    for k in range(1, K+1, 2):
        x += (1.0/k) * np.sin(k*ph)
    return x * (4/np.pi)

rng = np.random.default_rng(20240517)

# ---------- DRUMS ----------
def make_kick():
    dur = 0.46; n = int(SR*dur); t = np.arange(n)/SR
    f = 48.0 + 135.0*np.exp(-t/0.035) + 600.0*np.exp(-t/0.0035)
    ph = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(ph) * np.exp(-t/0.155)
    # second harmonic / punch
    body += 0.25*np.sin(2*ph) * np.exp(-t/0.035)
    click = fft_filter(rng.normal(0,1,n), lo=1200, hi=9000, slope=2) * np.exp(-t/0.003) * 0.45
    x = body + click
    x = np.tanh(1.55*x) / np.tanh(1.55)
    x = fade_edges(x, 0.0005, 0.035)
    return normalize(x, 0.94)

def make_snare():
    dur = 0.36; n = int(SR*dur); t = np.arange(n)/SR
    # tonal body with slight pitch drop
    f = 182.0 + 55.0*np.exp(-t/0.018)
    tone = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t/0.075) * 0.85
    tone += 0.32*np.sin(2*np.pi*332.0*t) * np.exp(-t/0.04)
    # snare noise
    noise = rng.normal(0,1,n)
    n1 = fft_filter(noise, lo=1300, hi=9500, slope=2) * np.exp(-t/0.115)
    # clap bursts layered
    clap_env = np.zeros(n)
    for off in [0.0, 0.012, 0.024, 0.036]:
        clap_env += (t >= off) * np.exp(-(t-off)/0.012) * (t < off+0.05)
    clap = fft_filter(rng.normal(0,1,n), lo=900, hi=5200, slope=2) * clap_env * 0.55
    # tail
    tail = fft_filter(rng.normal(0,1,n), lo=1800, hi=7500, slope=2) * (t >= 0.03) * np.exp(-(t-0.03)/0.085) * 0.42
    x = tone + 0.72*n1 + clap + tail
    x = fft_filter(x, lo=90, hi=12000, slope=2)
    x = np.tanh(1.25*x) / np.tanh(1.25)
    x = fade_edges(x, 0.0005, 0.04)
    return normalize(x, 0.90)

def make_clap():
    dur = 0.36; n = int(SR*dur); t = np.arange(n)/SR
    env = np.zeros(n)
    for off in [0.0, 0.011, 0.023, 0.035]:
        env += (t >= off) * np.exp(-(t-off)/0.011) * (t < off+0.045)
    env += (t >= 0.035) * np.exp(-(t-0.035)/0.085) * 0.75
    x = fft_filter(rng.normal(0,1,n), lo=1000, hi=6000, slope=2) * env
    x = fade_edges(x, 0.0005, 0.04)
    return normalize(x, 0.86)

def make_hat(open_=False):
    dur = 0.28 if open_ else 0.075
    n = int(SR*dur); t = np.arange(n)/SR
    noise = rng.normal(0,1,n)
    hi = fft_filter(noise, lo=7000, hi=16500, slope=2)
    # metallic partials
    met = np.zeros(n)
    for f in ([5233, 6781, 8123, 9677, 11321] if open_ else [5431, 6899, 8317, 9821, 11471]):
        met += np.sin(2*np.pi*f*t + rng.uniform(0,2*np.pi))
    met = met / 5.0
    env = (1 - np.exp(-t/0.0008)) * np.exp(-t/(0.075 if open_ else 0.018))
    x = hi + 0.25*met
    x *= env
    x = fade_edges(x, 0.0003, 0.015 if open_ else 0.008)
    return normalize(x, 0.72 if open_ else 0.66)

def make_shaker():
    dur = 0.11; n = int(SR*dur); t = np.arange(n)/SR
    noise = fft_filter(rng.normal(0,1,n), lo=3800, hi=11000, slope=2)
    env = (1 - np.exp(-t/0.004)) * np.exp(-t/0.028)
    x = noise*env
    x = fade_edges(x, 0.0005, 0.02)
    return normalize(x, 0.64)

def make_crash():
    dur = 1.65; n = int(SR*dur); t = np.arange(n)/SR
    noise = fft_filter(rng.normal(0,1,n), lo=3800, hi=15000, slope=2)
    met = np.zeros(n)
    for f in [3187, 4219, 5323, 6473, 7517, 8831, 10321, 11987]:
        met += np.sin(2*np.pi*f*t + rng.uniform(0,2*np.pi)) * np.exp(-t/(0.35 + 0.2*rng.random()))
    met /= 8.0
    env = (1 - np.exp(-t/0.0015)) * np.exp(-t/0.42)
    x = (noise*0.85 + met*0.8) * env
    x = fade_edges(x, 0.0005, 0.2)
    return normalize(x, 0.76)

def make_tom():
    dur = 0.23; n = int(SR*dur); t = np.arange(n)/SR
    f0 = 130.81 / 1.001633  # native C3, compensated
    f = f0 * (1.0 + 0.45*np.exp(-t/0.032))
    ph = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(ph) * np.exp(-t/0.060)
    body += 0.3*np.sin(2*ph) * np.exp(-t/0.028)
    click = fft_filter(rng.normal(0,1,n), lo=600, hi=5000, slope=2) * np.exp(-t/0.004) * 0.25
    x = np.tanh(1.2*(body+click)) / np.tanh(1.2)
    x = fade_edges(x, 0.0005, 0.03)
    return normalize(x, 0.90)

# ---------- PITCHED ----------
def make_bass(short=False):
    target_f = 65.406391
    f0 = target_f / (BASE_RATE/44100.0)
    # Short enough that the lowest bass notes finish before the next 8th/16th trigger.
    dur = 0.092 if short else 0.185
    n = int(SR*dur); t = np.arange(n)/SR
    ph = 2*np.pi*f0*t
    saw = add_harmonic_saw(ph, 55)
    sq = add_harmonic_square(ph, 55)
    raw = 0.58*saw + 0.42*sq + 0.5*np.sin(ph)
    if short:
        fc = 500 + 2600*np.exp(-t/0.020)
        env = (1 - np.exp(-t/0.0016)) * (0.10 + 0.90*np.exp(-t/0.043))
        fout = 0.016
    else:
        fc = 350 + 2300*np.exp(-t/0.045)
        env = (1 - np.exp(-t/0.0022)) * (0.20 + 0.80*np.exp(-t/0.085))
        fout = 0.030
    y = lowpass_tv(raw, fc, SR, poles=2)
    # transient click for definition
    y += 0.16*np.sin(2*np.pi*1400*t)*np.exp(-t/0.003)
    x = y*env
    x = fade_edges(x, 0.0005, fout)
    return normalize(x, 0.94)

def make_sub():
    # loop 3377 samples, 5 cycles -> native ~65.29 Hz, rel=52, fin=104 -> 65.406
    N = 3377; K = 5
    n = np.arange(N)
    ph = 2*np.pi*K*n/N
    x = 0.86*np.sin(ph) + 0.14*np.sin(2*ph + 0.35) + 0.04*np.sin(3*ph)
    # tiny soft saturation
    x = np.tanh(1.1*x)/np.tanh(1.1)
    return normalize(x, 0.86), {'loop': True, 'loop_start':0, 'loop_length':N, 'rel':52, 'fin':104}

def make_pluck():
    target_f = 523.251131
    f0 = target_f / (BASE_RATE/44100.0)
    # ~0.11 s at C5, so even the lowest arp note finishes before a 16th-note retrigger.
    dur = 0.11; n = int(SR*dur); t = np.arange(n)/SR
    x = np.zeros(n)
    # detuned oscillators, harmonic amplitudes decaying faster with k
    for det, amp in [(-0.004, 0.55), (0.004, 0.55), (0.0, 0.35)]:
        fd = f0 * (1+det)
        ph = 2*np.pi*fd*t
        for k in range(1, 15):
            if k % 2 == 1 or k % 4 == 2:
                a = (1.0/k) * np.exp(-t*(20 + 1.0*k))
                x += amp * a * np.sin(k*ph + 0.13*k)
    # envelope
    env = (1 - np.exp(-t/0.0014)) * np.exp(-t/0.038)
    x *= env
    x = fade_edges(x, 0.0003, 0.022)
    return normalize(x, 0.90)

def make_lead_loop():
    # C5 native: N/K = 44172/523.251 = 84.419; choose K=261 cycles
    Kc = 261
    N = int(round(BASE_RATE*Kc/523.251131))
    cycles = [Kc-2, Kc-1, Kc, Kc+1, Kc+2]
    amps = [0.55, 0.75, 1.0, 0.75, 0.55]
    shifts = [0.0, 0.7, 1.4, 2.1, 2.8]
    A = 260  # attack ~5.9 ms
    # Build one period at 4x oversampling so soft saturation stays band-limited.
    OS = 4
    N4 = N * OS
    n4 = np.arange(N4)
    x4 = np.zeros(N4)
    Kmax = 14
    for cyc, amp, sh in zip(cycles, amps, shifts):
        ph = 2*np.pi*cyc*n4/N4 + sh
        for k in range(1, Kmax+1):
            x4 += amp * (1.0/k) * np.sin(k*ph) * (1 if k%2 else -1)
    phc = 2*np.pi*Kc*n4/N4 + 0.2
    for k in range(1, 10, 2):
        x4 += 0.22 * (1.0/k) * np.sin(k*phc)
    x4 /= np.max(np.abs(x4))
    y4 = np.tanh(2.0 * x4)
    # anti-alias low-pass before downsampling (also limits playback aliasing at high notes)
    X = np.fft.rfft(y4)
    f = np.fft.rfftfreq(N4, 1.0/(SR*OS))
    H = 1.0 / np.sqrt(1.0 + (f/6800.0)**12)
    y4 = np.fft.irfft(X*H, n=N4)
    y = y4[::OS]
    y = y / np.max(np.abs(y)) * 0.95
    # attack segment uses the start of the period, then loop segment starts at phase A
    attack = y[:A] * np.linspace(0, 1, A, endpoint=False)
    loop_seg = np.concatenate([y[A:], y[:A]])
    x = np.concatenate([attack, loop_seg])
    return x, {'loop': True, 'loop_start': A, 'loop_length': N, 'rel':16, 'fin':104}

def make_pad(variant=0):
    Kc = 261
    N = int(round(BASE_RATE*Kc/261.625565))
    if variant == 0:
        cycles = [Kc-4, Kc-2, Kc, Kc+2, Kc+4]
        phases = [0.0, 0.7, 1.3, 2.1, 2.8]
        amps = [0.45, 0.75, 1.0, 0.75, 0.45]
    else:
        cycles = [Kc-3, Kc-1, Kc, Kc+1, Kc+3]
        phases = [0.4, 1.6, 2.4, 0.2, 1.1]
        amps = [0.5, 0.8, 1.0, 0.8, 0.5]
    A = int(0.22*SR)
    total = A + N
    n = np.arange(total)
    x = np.zeros(total)
    Kmax = 22
    for cyc, ph0, amp in zip(cycles, phases, amps):
        ph = 2*np.pi*cyc*n/N + ph0
        for k in range(1, Kmax+1):
            # warm rolloff
            a = (1.0/k) * np.exp(-(k/13.0)**2)
            x += amp * a * np.sin(k*ph) * (1 if k%2 else -1)
    # slow amplitude shimmer periodic with loop (1 cycle)
    x *= 1.0 + 0.045*np.sin(2*np.pi*n/N + 0.5)
    ramp = np.ones(total)
    # cosine-ish attack
    ramp[:A] = 0.5 - 0.5*np.cos(np.linspace(0, np.pi, A))
    x *= ramp
    # equal-RMS normalization for the stereo pad pair
    rms = np.sqrt(np.mean(x[A:A+N]**2))
    x *= (0.24 / rms)
    x = np.clip(x, -0.98, 0.98)
    return x, {'loop': True, 'loop_start': A, 'loop_length': N, 'rel':28, 'fin':104}

def make_bell():
    target_f = 523.251131
    f0 = target_f / (BASE_RATE/44100.0)
    dur = 0.95; n = int(SR*dur); t = np.arange(n)/SR
    # FM bell with inharmonic modulator + second partial; crisp decay so repeated notes stay clean
    mod_ratio = 3.5
    I = 3.8*np.exp(-t/0.085) + 0.45*np.exp(-t/0.25)
    carrier = np.sin(2*np.pi*f0*t + I*np.sin(2*np.pi*f0*mod_ratio*t + 0.3))
    # second bell partial
    I2 = 1.8*np.exp(-t/0.05)
    p2 = np.sin(2*np.pi*f0*2.01*t + I2*np.sin(2*np.pi*f0*5.03*t)) * 0.25
    # attack click / tine
    tine = np.sin(2*np.pi*f0*6.0*t) * np.exp(-t/0.012) * 0.18
    x = (carrier + p2 + tine) * np.exp(-t/0.16)
    x = (1 - np.exp(-t/0.0015)) * x
    x = fade_edges(x, 0.0005, 0.08)
    return normalize(x, 0.84)

def make_riser():
    dur = 1.6; n = int(SR*dur); t = np.arange(n)/SR
    noise = rng.normal(0,1,n)
    # bands crossfaded
    b1 = fft_filter(noise, lo=250, hi=900, slope=2)
    b2 = fft_filter(noise, lo=700, hi=2600, slope=2)
    b3 = fft_filter(noise, lo=2200, hi=6500, slope=2)
    b4 = fft_filter(noise, lo=5500, hi=13000, slope=2)
    u = t/dur
    x = b1*(1-u)**2*0.6 + b2*(u**1.5)*(1-u)*1.0 + b3*(u**2.0)*1.0 + b4*(u**2.8)*0.8
    # sine sweep layer
    f = 140 * (1 + 8.0*u**2.2)
    sweep = np.sin(2*np.pi*np.cumsum(f)/SR) * (u**2.4) * 0.28
    x = x*(u**1.6) + sweep
    x = fade_edges(x, 0.01, 0.025)
    return normalize(x, 0.80)

def make_zap():
    dur = 0.28; n = int(SR*dur); t = np.arange(n)/SR
    f = 1900*np.exp(-t/0.055) + 180
    ph = 2*np.pi*np.cumsum(f)/SR
    x = np.sin(ph) * np.exp(-t/0.07) + 0.3*np.sin(2*ph)*np.exp(-t/0.035)
    x += fft_filter(rng.normal(0,1,n), lo=1500, hi=9000, slope=2)*np.exp(-t/0.02)*0.25
    x = fade_edges(x, 0.0005, 0.03)
    return normalize(x, 0.80)

# Generate all
samples = []
def add(name, x, meta=None):
    p = write_wav(name, x, peak=None)
    meta = meta or {'loop': False, 'rel':28, 'fin':104}
    meta['file'] = p; meta['name'] = name
    samples.append(meta)

add('kick', make_kick())
add('snare', make_snare())
add('clap', make_clap())
add('hat_c', make_hat(False))
add('hat_o', make_hat(True))
add('shaker', make_shaker())
add('crash', make_crash())
add('tom', make_tom(), {'loop': False, 'rel':40, 'fin':104})  # native C3
add('bass', make_bass(False), {'loop': False, 'rel':52, 'fin':104})  # native C2
add('bass_short', make_bass(True), {'loop': False, 'rel':52, 'fin':104})
x, m = make_sub(); add('sub', x, m)
add('pluck_a', make_pluck(), {'loop': False, 'rel':16, 'fin':104})  # native C5
add('pluck_b', make_pluck(), {'loop': False, 'rel':16, 'fin':104})
x, m = make_lead_loop(); add('lead', x, m)
x, m = make_pad(0); add('pad_a', x, m)
x, m = make_pad(1); add('pad_b', x, m)
add('bell', make_bell(), {'loop': False, 'rel':16, 'fin':104})  # native C5
add('riser', make_riser())
add('zap', make_zap())

json.dump(samples, open('/workspace/work/samples.json','w'), indent=2)
print('generated', len(samples), 'samples')
for s in samples:
    y = None
    with wave.open(s['file'],'rb') as w:
        nf = w.getnframes(); y = np.frombuffer(w.readframes(nf),dtype='<i2').astype(float)/32768
    print(f"{s['name']:10s} frames={nf:6d} peak={np.max(np.abs(y)):.3f} rms={np.sqrt(np.mean(y*y)):.3f} rel={s['rel']} loop={s['loop']} {s.get('loop_start','')} {s.get('loop_length','')}")
