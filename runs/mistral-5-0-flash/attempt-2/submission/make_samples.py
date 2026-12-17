"""Generate all original sample material for NEON KEYGEN (NumPy synthesis, 8-bit mono @ 8363 Hz).
Run this first, then `python3 build_tune.py` (which drives the FT2 tool API) to rebuild tune.xm.
"""
import numpy as np, wave, os

SR = 8363
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'samples')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(23)

def save8(name, sig, peak=118, loopfade=0.0):
    sig = np.asarray(sig, dtype=float)
    if loopfade > 0:
        tt = np.arange(len(sig)) / len(sig)
        sig = sig * np.minimum(1, tt / loopfade) * np.minimum(1, (1 - tt) / loopfade)
    m = np.abs(sig).max()
    if m > 0:
        sig = sig / m * peak
    u = (np.clip(np.round(sig), -128, 127).astype(np.int16) + 128).astype(np.uint8)
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(1); w.setframerate(SR); w.writeframes(u.tobytes())

CY, N = 128, 8192          # 128 cycles in 8192 frames -> 130.67 Hz at C-4 (seamless loop)
t = np.arange(N) / SR

# ---- tonal, looped instruments ----
sig = np.zeros(N)
for h in range(1, 11):
    sig += np.sin(2*np.pi*CY*h*np.arange(N)/N) / h**0.75
sig *= (0.55 + 0.45*np.exp(-t*3.0)) * np.minimum(1, t/0.004)
save8('n_lead.wav', sig, 112, 0.02)

sig = np.zeros(N)
for h, a in [(1,1.0),(2,0.35),(3,0.5),(4,0.2),(5,0.3),(7,0.15)]:
    sig += a*np.sin(2*np.pi*CY*h*np.arange(N)/N)
sig *= np.exp(-t*6.5) * np.minimum(1, t/0.0015)
save8('n_pluck.wav', sig, 110, 0.01)

sig = np.zeros(N)
for h in range(1, 9):
    sig += np.sin(2*np.pi*CY*h*np.arange(N)/N) / h**0.95
sig *= (0.35 + 0.65*np.exp(-t*5.0)) * np.minimum(1, t/0.002)
save8('n_stab.wav', sig, 112, 0.02)

sig = np.zeros(N)
for h, a in [(1,1.0),(2,0.3),(3,0.18),(4,0.1),(5,0.05)]:
    sig += a*np.sin(2*np.pi*CY*h*np.arange(N)/N + 0.6*h)
save8('n_pad.wav', sig, 96, 0.05)

sig = np.zeros(N)
for h, a in [(1,1.0),(2,0.5),(3,0.25),(4,0.12)]:
    sig += a*np.sin(2*np.pi*CY*h*np.arange(N)/N + 0.2*h)
sig *= (0.45 + 0.55*np.exp(-t*3.2)) * np.minimum(1, t/0.003)
save8('n_bass.wav', sig, 120, 0.015)

sig = np.sin(2*np.pi*CY*np.arange(N)/N) + 0.2*np.sin(2*np.pi*2*CY*np.arange(N)/N)
sig *= (0.6 + 0.4*np.exp(-t*2.0)) * np.minimum(1, t/0.004)
save8('n_sub.wav', sig, 116, 0.02)

sig = np.zeros(N)
for ratio, a, dec in [(1,1.0,1.8),(2.76,0.4,2.6),(5.4,0.22,3.8),(8.93,0.12,5.0)]:
    sig += a*np.sin(2*np.pi*CY*ratio*np.arange(N)/N) * np.exp(-t*dec)
sig *= np.minimum(1, t/0.001)
save8('n_bell.wav', sig, 100, 0.02)

# ---- one-shot drums / fx ----
n = 4096; td = np.arange(n)/SR
f = 46 + 120*np.exp(-td*40); ph = np.cumsum(2*np.pi*f/SR)
kick = np.sin(ph)*np.exp(-td*10.5) + 0.3*rng.standard_normal(n)*np.exp(-td*300)
kick *= np.minimum(1, td/0.0012); save8('m_kick.wav', kick, 122)

nz = rng.standard_normal(n); nz = np.diff(np.r_[0, nz])
sn = 0.9*nz/np.abs(nz).max()*np.exp(-td*24) + 0.5*np.sin(2*np.pi*180*td)*np.exp(-td*28)
sn *= np.minimum(1, td/0.0008); save8('m_snare.wav', sn, 118)

m2 = 1024; th = np.arange(m2)/SR
hz = rng.standard_normal(m2); hz = np.diff(np.r_[0, hz]); hz = np.diff(np.r_[0, hz])
save8('m_hat.wav', hz/np.abs(hz).max()*np.exp(-th*100)*np.minimum(1, th/0.0003), 90)

ho = rng.standard_normal(n); ho = np.diff(np.r_[0, ho]); ho = np.diff(np.r_[0, ho])
save8('m_openhat.wav', ho/np.abs(ho).max()*np.exp(-td*12)*np.minimum(1, td/0.0003), 86)

cl = rng.standard_normal(n); cl = np.diff(np.r_[0, cl])
e = np.zeros(n)
for d, g in [(0.0,1.0),(0.010,0.85),(0.021,0.7),(0.032,0.55)]:
    e += g*np.exp(-np.maximum(0, td-d)*75)*(td >= d)
save8('m_clap.wav', cl/np.abs(cl).max()*e*np.minimum(1, td/0.0006), 112)

rs = rng.standard_normal(N); lp = np.zeros(N); acc = 0.0
for i in range(N):
    acc = acc + (rs[i]-acc)*(0.02 + 0.55*(i/N)); lp[i] = acc
rs = 0.45*rs/np.abs(rs).max() + 0.85*lp/np.abs(lp).max()
rs *= (np.arange(N)/SR/(N/SR))**2 * np.minimum(1, (N/SR - np.arange(N)/SR)/0.02)
save8('m_riser.wav', rs, 100)

im = rng.standard_normal(N); im = np.diff(np.r_[0, im])
im = im/np.abs(im).max()*np.exp(-np.arange(N)/SR*3.6)
im += 0.55*np.sin(2*np.pi*52*np.arange(N)/SR)*np.exp(-np.arange(N)/SR*5.5)
im *= np.minimum(1, np.arange(N)/SR/0.001)
save8('m_impact.wav', im, 116)

print('wrote', len(os.listdir(OUT)), 'samples to', OUT)
