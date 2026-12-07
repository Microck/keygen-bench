import numpy as np, base64

def make_kick(sr=44100, dur=0.13, f0=170.0, f1=45.0):
    t = np.arange(int(sr*dur))/sr
    k = (f0 - f1) / dur
    phase = 2*np.pi*(f0*t - 0.5*k*t*t)
    env = np.exp(-t/0.022)
    s = np.sin(phase) * env
    noise = np.random.randn(len(t)) * np.exp(-t/0.004) * (t < 0.012)
    s = s + 0.18*noise*2.2
    return (s/np.max(np.abs(s))*0.95).astype(np.float32)

def make_snare(sr=44100, dur=0.18):
    t = np.arange(int(sr*dur))/sr
    noise = np.random.randn(len(t))
    # high crack component
    noise_spec = np.fft.fft(noise)
    freqs = np.fft.fftfreq(len(t), 1/sr)
    crack = np.fft.ifft(noise_spec * ((freqs > 1500) & (freqs < 5000))).real
    f = np.linspace(260, 145, len(t))
    phase = 2*np.pi*np.cumsum(f)/sr
    body = np.sin(phase)
    noise_env = np.exp(-t/0.035)
    body = body * np.exp(-t/0.025)
    s = 0.7*noise*noise_env + 0.3*body + 0.35*crack*np.exp(-t/0.012)
    return (s/np.max(np.abs(s))*0.9).astype(np.float32)

def make_hat(sr=44100, dur=0.045):
    t = np.arange(int(sr*dur))/sr
    noise = np.random.randn(len(t))
    n_spec = np.fft.fft(noise)
    freqs = np.fft.fftfreq(len(t), 1/sr)
    bp = (freqs > 6000) & (freqs < 12000)
    n_filt = np.fft.ifft(n_spec * bp).real
    s = n_filt * np.exp(-t/(dur*0.25))
    return (s/np.max(np.abs(s))*0.8).astype(np.float32)

def make_bass(sr=44100, dur=0.24):
    t = np.arange(int(sr*dur))/sr
    s = 0.0
    for h in [1,2,3,4]:
        s += (1.0/h) * np.sin(2*np.pi*440.0*h*t)
    s /= np.max(np.abs(s))
    s = s * np.exp(-t/0.08)
    return (s*0.82).astype(np.float32)

def make_punchy(sr=44100, dur=0.14):
    t = np.arange(int(sr*dur))/sr
    s = 0.0
    for h in [1,2,3]:
        s += (1.0/h) * np.sin(2*np.pi*440.0*h*t)
    s /= np.max(np.abs(s))
    s = s * np.exp(-t/0.04)
    return (s*0.85).astype(np.float32)

def make_arp(sr=44100, dur=0.11):
    t = np.arange(int(sr*dur))/sr
    s = 0.0
    for h in [1,2,3,4,5,6]:
        s += (1.0/h) * np.sin(2*np.pi*440.0*h*t + h*0.3)
    s /= np.max(np.abs(s))
    s = s * np.exp(-t/0.028)
    return (s*0.8).astype(np.float32)

def make_stab(sr=44100, dur=0.17):
    t = np.arange(int(sr*dur))/sr
    s = 0.0
    for h in [1,2,3]:
        s += (1.0/h) * np.sin(2*np.pi*440.0*h*t)
    s /= np.max(np.abs(s))
    s = s * np.exp(-t/0.055)
    return (s*0.85).astype(np.float32)

def make_pad(sr=44100, dur=1.6):
    t = np.arange(int(sr*dur))/sr
    s = 0.0
    for h in [1,2,3,4,5]:
        s += (1.0/h) * np.sin(2*np.pi*440.0*h*t + h*0.2)
    # slow-attack chord, gentle release
    s /= np.max(np.abs(s))
    e = np.clip(t/0.12, 0, 1)
    e = np.minimum(e, np.clip((dur - t)/0.4, 0, 1))
    s = s * e * 0.55
    return (s*0.75).astype(np.float32)

def make_lead(sr=44100, dur=0.38):
    t = np.arange(int(sr*dur))/sr
    phase = 2*np.pi*440.0*t + 0.45*np.sin(2*np.pi*5.5*t)
    s = 0.72*np.sin(phase) + 0.22*np.sin(2*phase) + 0.08*np.sin(4*phase)
    s /= np.max(np.abs(s))
    # fast attack, hold, gentle decay
    s = s * np.minimum(1.0, t/0.012)
    s = s * np.exp(-t/0.10)
    return (s*0.8).astype(np.float32)

def make_pluck(sr=44100, dur=0.13):
    t = np.arange(int(sr*dur))/sr
    s = 0.0
    for h in [1,2,3,4,6]:
        s += (1.4/h) * np.sin(2*np.pi*440.0*h*t + h*0.7)
    s /= np.max(np.abs(s))
    s = s * np.exp(-t/0.038)
    return (s*0.8).astype(np.float32)

def to_int16_b64(s):
    return base64.b64encode((s*32767).astype(np.int16).tobytes()).decode()

if __name__ == '__main__':
    samples = {
        'kick':   make_kick(),
        'snare':  make_snare(),
        'hat':    make_hat(),
        'bass':   make_bass(),
        'punchy': make_punchy(),
        'arp':    make_arp(),
        'stab':   make_stab(),
        'pad':    make_pad(),
        'lead':   make_lead(),
        'pluck':  make_pluck(),
    }
    for name, s in samples.items():
        with open(f'sample_{name}.pcm.b64', 'w') as f:
            f.write(to_int16_b64(s))
        print(name, 'dur', round(len(s)/44100, 3), 'max', np.max(np.abs(s)))
