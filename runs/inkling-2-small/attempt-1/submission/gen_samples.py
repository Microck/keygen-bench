import numpy as np, wave, os

SR = 44100
OUT = "/workspace/samples"
os.makedirs(OUT, exist_ok=True)

def save_wav(name, data, sr=SR):
    data = np.asarray(data, dtype=np.float64)
    peak = np.max(np.abs(data)) + 1e-9
    if peak > 0.98:
        data = data * (0.98 / peak)
    pcm = (data * 32767).astype('<i2')
    with wave.open(f"{OUT}/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print(name, len(data), "peak", round(float(np.max(np.abs(data))), 3))

def saw(kmax, amp=lambda k: 1.0/k):
    """additive saw harmonics list [(harmonic, amp)]"""
    return [(k, amp(k)) for k in range(1, kmax+1)]

def synth_tone(freq, dur, harmonics, sr=SR, phase=0.0):
    t = np.arange(int(sr*dur)) / sr
    sig = np.zeros_like(t)
    for k, a in harmonics:
        sig += a * np.sin(2*np.pi*freq*k*t + phase*k)
    return sig, t

# ---------------- KICK ----------------
dur = 0.45; t = np.arange(int(SR*dur))/SR
f0, f1 = 158.0, 47.0
phase = 2*np.pi*(f1*t + (f0-f1)/np.log(f0/f1) * (1 - np.exp(-t/0.055)) * 0.055 / 0.055)  # simpler below
# simpler: integrate instantaneous freq f(t) = f1 + (f0-f1)*exp(-t/tau)
tau = 0.055
instant = f1 + (f0 - f1)*np.exp(-t/tau)
ph = 2*np.pi*np.cumsum(instant)/SR
kick = np.sin(ph)
amp = np.exp(-t/0.155) * (1 - np.exp(-t/0.0018))
kick *= amp
# click transient
click = (np.random.RandomState(7).randn(len(t))) * np.exp(-t/0.0025) * 0.55
kick = kick*1.0 + click
kick = np.tanh(2.4*kick)/np.tanh(2.4)
save_wav("kick", kick)

# ---------------- SNARE ----------------
dur = 0.28; t = np.arange(int(SR*dur))/SR
rs = np.random.RandomState(11)
noise = rs.randn(len(t))
# crude bandpass: highpass then lowpass (one-pole)
hp = np.diff(noise, prepend=0.0)
out = np.empty_like(noise)
alpha = 0.28
acc = 0.0
for i in range(len(hp)):
    acc += alpha*(hp[i] - acc)
    out[i] = acc
noise_bp = out
noise_bp /= (np.max(np.abs(noise_bp)) + 1e-9)
tone = np.sin(2*np.pi*186*t) * 0.6 + np.sin(2*np.pi*278*t)*0.25
n_amp = np.exp(-t/0.105); t_amp = np.exp(-t/0.075)
snare = noise_bp*n_amp*0.9 + tone*t_amp*0.75
snare = np.tanh(1.8*snare)/np.tanh(1.8)
save_wav("snare", snare)

# ---------------- HAT (closed) ----------------
dur = 0.075; t = np.arange(int(SR*dur))/SR
rs = np.random.RandomState(23)
noise = rs.randn(len(t))
hp = noise.copy()
for i in range(1, len(hp)):
    hp[i] = noise[i] - 0.94*noise[i-1]
# metallic ping
ping = np.sin(2*np.pi*8200*t)*0.18 + np.sin(2*np.pi*11500*t)*0.12
hat = (hp*0.8 + ping) * np.exp(-t/0.014) * (1-np.exp(-t/0.0008))
save_wav("hat", hat)

# ---------------- OPEN HAT ----------------
dur = 0.42; t = np.arange(int(SR*dur))/SR
rs = np.random.RandomState(29)
noise = rs.randn(len(t))
hp = np.empty_like(noise)
for i in range(len(noise)):
    hp[i] = noise[i] - 0.93*(noise[i-1] if i else 0.0)
ping = np.sin(2*np.pi*8100*t)*0.16 + np.sin(2*np.pi*11200*t)*0.11
oh = (hp*0.72 + ping) * np.exp(-t/0.115) * (1-np.exp(-t/0.0008))
save_wav("ohat", oh)

# ---------------- BASS (one period, loops) ----------------
N = 64
x = np.arange(N)/N
wave_ideal = np.zeros(N)
for k in range(1, 26):
    a = (1.0/k) * np.exp(-0.085*k)
    if k == 1: a *= 1.35
    elif k == 2: a *= 1.25
    elif k == 3: a *= 1.1
    wave_ideal += a * np.sin(2*np.pi*k*x)
wave_ideal = np.tanh(1.7*wave_ideal)/np.tanh(1.7)
save_wav("bass", wave_ideal)

# ---------------- ARP (bright pluck, one-shot) ----------------
dur = 0.85; t = np.arange(int(SR*dur))/SR
f = 440.0
harm = []
for k in range(1, 34):
    if k <= 0: continue
    a = (1.0/k) * np.exp(-0.055*k)
    harm.append((k, a*0.85))
# extra odd-square layer
for k in range(1, 24, 2):
    harm.append((k, (1.0/k)*0.38*np.exp(-0.075*k)))
sig = np.zeros_like(t)
for k, a in harm:
    sig += a*np.sin(2*np.pi*f*k*t)
# slight dual detune for sheen (one-shot, ok)
sig += 0.35*np.sin(2*np.pi*(f*1.0012)*t) + 0.35*np.sin(2*np.pi*(f*0.9988)*t)
env = np.exp(-t/0.24) * (1 - np.exp(-t/0.002))
arp = sig*env
arp = np.tanh(1.5*arp)/np.tanh(1.5)
save_wav("arp", arp)

# ---------------- LEAD (supersaw, one-shot) ----------------
dur = 2.45; t = np.arange(int(SR*dur))/SR
f = 440.0
# vibrato: integrate instantaneous frequency; lfo 5.3 Hz, +/-8 cents
lfo = 5.3
vib_cents = 8.0
instant = f * 2**((vib_cents*np.sin(2*np.pi*lfo*t))/1200.0)
ph_base = 2*np.pi*np.cumsum(instant)/SR
det = [-13, -6.5, 0.0, 6.5, 13.0]  # cents
lead = np.zeros_like(t)
for dc in det:
    m = 2**(dc/1200.0)
    kmax = int(11000/(f*m))
    comp = np.zeros_like(t)
    for k in range(1, kmax+1):
        comp += (1.0/k)*np.exp(-0.045*k) * np.sin(k*ph_base*m)
    lead += comp*(0.62 if dc == 0 else 0.42)
# envelope: fast attack, slow decay, tail fade
env = (1-np.exp(-t/0.012)) * (0.78 - 0.20*(t/dur))
tail = np.clip((dur - t)/0.10, 0, 1)
lead = lead*env*tail
lead = np.tanh(1.35*lead)/np.tanh(1.35)
save_wav("lead", lead)

# ---------------- PAD (soft detuned saw, one-shot) ----------------
dur = 3.6; t = np.arange(int(SR*dur))/SR
f = 220.0
pad = np.zeros_like(t)
for dc, wgt in [(-7, 0.7), (0, 1.0), (7, 0.7)]:
    m = 2**(dc/1200.0)
    kmax = int(6500/(f*m))
    comp = np.zeros_like(t)
    for k in range(1, kmax+1):
        comp += (1.0/k)*np.exp(-0.16*k)*np.sin(2*np.pi*f*m*k*t)
    pad += comp*wgt
# soft attack & release
attack = 1/(1+np.exp(-(t-0.38)/0.10))
release = 1/(1+np.exp((t-(dur-0.55))/0.16))
pad = pad*attack*release*0.85
pad = np.tanh(1.2*pad)/np.tanh(1.2)
save_wav("pad", pad)

print("done")
