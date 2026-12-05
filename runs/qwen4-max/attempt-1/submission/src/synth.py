import numpy as np, wave, os
rng = np.random.default_rng(42)
OUT = os.path.join(os.path.dirname(__file__), 'samples')
os.makedirs(OUT, exist_ok=True)

def wr(name, sr, x):
    x = np.asarray(x, float)
    x = np.clip(x, -1, 1)
    w = wave.open(os.path.join(OUT, name), 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()

def dcf(x):
    x = np.asarray(x, float); return x - x.mean()

def norm(x, p=0.85):
    return x / np.abs(x).max() * p

def pulse(n, duty):
    k = int(round(n * duty))
    return dcf(np.concatenate([np.ones(k), -np.ones(n - k)]))

def tri(n):
    ph = np.arange(n) / n
    return 4 * np.abs(ph - 0.5) - 1

# --- chip loops (rate 8363 -> C-4 native) ---
wr('lead.wav',   8363, norm(pulse(32, 0.25), 0.8))
wr('double.wav', 8363, norm(pulse(32, 0.25), 0.8))
wr('arp.wav',    8363, norm(pulse(32, 0.125), 0.8))
wr('pad.wav',    8363, norm(tri(32), 0.8))
# bass: 64-sample 2-cycle PWM pulse+triangle at 16726 -> C-4 = 261.3
cA = norm(0.62 * pulse(32, 0.5) + 0.38 * tri(32), 1.0)
cB = norm(0.62 * pulse(32, 0.375) + 0.38 * tri(32), 1.0)
wr('bass.wav', 16726, norm(np.concatenate([cA, cB]), 0.85))


# --- drums ---
def fade(x, n):
    x = x.copy(); x[-n:] *= np.linspace(1, 0, n); return x

def metal(t, freqs, amp):
    m = np.zeros(len(t))
    for fq in freqs:
        m += np.sign(np.sin(2 * np.pi * fq * t + rng.uniform(0, 6))) * amp
    return m

sr = 16726
t = np.arange(int(sr * 0.24)) / sr
f = 47 + 118 * np.exp(-t / 0.026)
ph = np.cumsum(2 * np.pi * f / sr)
kick = np.sin(ph) * np.exp(-t / 0.072)
click = rng.standard_normal(len(t)) * np.exp(-t / 0.0012) * 0.5
kick = np.tanh(1.4 * (kick + click))
wr('kick.wav', sr, fade(norm(kick, 0.92), 120))

t = np.arange(int(sr * 0.20)) / sr
n = rng.standard_normal(len(t))
k = np.ones(10) / 10
nbp = n - np.convolve(n, k, 'same')   # gentler HP -> more mid body
tone = np.sin(2 * np.pi * 192 * t) * np.exp(-t / 0.030) * 0.6
body = np.sin(2 * np.pi * 334 * t) * np.exp(-t / 0.020) * 0.3
snare = 0.85 * nbp * np.exp(-t / 0.045) + tone + body
wr('snare.wav', sr, fade(norm(snare, 0.9), 150))

sr = 33452
t = np.arange(int(sr * 0.09)) / sr
n = rng.standard_normal(len(t))
ns = np.convolve(n, np.ones(3)/3, 'same')
hat = (0.45 * ns + metal(t, (2900, 4200, 5600, 7100), 0.22)) * np.exp(-t / 0.014)
wr('hat.wav', sr, fade(norm(hat, 0.85), 100))

t = np.arange(int(sr * 0.42)) / sr
n = rng.standard_normal(len(t))
ns = np.convolve(n, np.ones(3)/3, 'same')
oh = (0.45 * ns + metal(t, (2900, 4200, 5600, 7100), 0.2)) * np.exp(-t / 0.095)
wr('openhat.wav', sr, fade(norm(oh, 0.8), 500))

t = np.arange(int(sr * 1.1)) / sr
n = rng.standard_normal(len(t))
hp = np.diff(np.concatenate([[0], n]))
ns = np.convolve(n, np.ones(3)/3, 'same')
crash = (0.5 * ns + metal(t, (700, 1100, 1600, 2200, 2900, 3700, 4800, 6100), 0.13)) * np.exp(-t / 0.27)
wr('crash.wav', sr, fade(norm(crash, 0.8), 1500))
print("samples written to", OUT)
for fn in sorted(os.listdir(OUT)):
    w = wave.open(os.path.join(OUT, fn)); print(fn, w.getframerate(), w.getnframes())
