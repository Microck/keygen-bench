import numpy as np, base64, json, os
SR=8363
C4=261.6255653005986
rng=np.random.default_rng(12345)
def env_adsr(n, attack=0.005, decay_tau=0.08, sustain=0.5, release_start=None, release_tau=0.03, sr=SR):
    t=np.arange(n)/sr
    a=int(attack*sr); 
    e=np.ones(n)
    # attack linear
    if a>0: e[:a]=np.linspace(0,1,a)
    # decay exp towards sustain
    # e = sustain + (1-sustain)*exp(-(t-attack)/tau)
    tt=np.maximum(0,t-attack)
    e[a:]=sustain+(1-sustain)*np.exp(-tt[a:]/decay_tau)
    if release_start is not None:
        rs=int(release_start*sr)
        # fade last part
        if rs<n:
            # exp decay from current level
            e[rs:]=e[rs]*np.exp(-(t[rs:]-release_start)/release_tau)
    return e
def env_pluck(n, attack=0.003, tau=0.07, sr=SR):
    t=np.arange(n)/sr
    e=np.exp(-t/tau)
    a=int(attack*sr)
    if a>0: e[:a]*=np.linspace(0,1,a)
    # final fade 5ms to zero
    f=int(0.005*sr)
    if f>0: e[-f:]*=np.linspace(1,0,f)
    return e
def additive(freq, harmonics, n, sr=SR):
    # harmonics: list of (mult, amp)
    t=np.arange(n)/sr
    y=np.zeros(n)
    for m,a in harmonics:
        f=freq*m
        if f>=sr/2-100: continue
        y+=a*np.sin(2*np.pi*f*t)
    return y
def norm_peak(y, peak):
    m=np.abs(y).max()
    if m==0: return y
    return y*(peak/m)
def to_pcm(y, peak):
    y=norm_peak(y, peak)
    return (y*1.0).astype(np.int16)  # y already scaled to peak int value? norm_peak scales to peak (e.g. 14000) so convert directly
    # note: norm_peak multiplies by peak/m, values in [-peak,peak]

samples={}  # instr -> (pcm, name, vol, pan)
# 1 LeadSquare: square-ish odd harmonics
n=int(0.55*SR); y=additive(C4, [(1,1.0),(3,0.55),(5,0.28),(7,0.13),(9,0.07)], n)
y*=env_adsr(n, attack=0.004, decay_tau=0.10, sustain=0.55, release_start=0.42, release_tau=0.04)
samples[1]=(to_pcm(y,14000), "LeadSquare", 60, 128)
# 2 LeadSaw: saw harmonics + detuned voice
n=int(0.65*SR); harm=[(k,1.0/k) for k in range(1,13)]
y=additive(C4, harm, n)+0.35*additive(C4*1.0018, harm, n)
y*=env_adsr(n, attack=0.004, decay_tau=0.12, sustain=0.6, release_start=0.50, release_tau=0.04)
samples[2]=(to_pcm(y,12500), "LeadSaw", 60, 128)
# 3 BassSquare
n=int(0.30*SR); y=additive(C4, [(1,1.0),(3,0.45),(5,0.18),(7,0.07)], n)
y*=env_pluck(n, attack=0.003, tau=0.085)
samples[3]=(to_pcm(y,15000), "BassSquare", 62, 128)
# 4 BassSub
n=int(0.35*SR); y=additive(C4, [(1,1.0),(2,0.25)], n)
y*=env_pluck(n, attack=0.004, tau=0.16)
samples[4]=(to_pcm(y,12000), "BassSub", 62, 128)
# 5 PluckArp triangle-ish
n=int(0.22*SR); y=additive(C4, [(1,1.0),(2,0.12),(3,0.14),(5,0.05)], n)
y*=env_pluck(n, attack=0.002, tau=0.048)
samples[5]=(to_pcm(y,11500), "PluckArp", 56, 128)
# 6 PadCheese non-loop 2.2s, detuned saws, slow attack
n=int(2.2*SR); harm=[(k,1.0/k) for k in range(1,9)]
y=additive(C4, harm, n)+0.7*additive(C4*1.0025, harm, n)+0.7*additive(C4*0.9975, harm, n)
t=np.arange(n)/SR
am=0.8+0.2*np.sin(2*np.pi*4.5*t)  # 4.5Hz *2.2s = 9.9 cycles, ends near zero? fade handles
y*=am
# env: slow attack 0.35, sustain, release last 0.5s
e=np.ones(n); a=int(0.35*SR); e[:a]=np.linspace(0,1,a)
rs=int(1.7*SR); e[rs:]=np.linspace(1,0,n-rs)
y*=e
samples[6]=(to_pcm(y,9500), "PadCheese", 52, 128)
# 7 Kick
n=int(0.30*SR); t=np.arange(n)/SR
f=np.exp(np.linspace(np.log(165), np.log(48), n))
phase=np.cumsum(2*np.pi*f/SR)
y=np.sin(phase)*np.exp(-t/0.085)
# click
click=rng.standard_normal(n)*np.exp(-t/0.004)*0.5
# hp click approx: difference
click=np.diff(np.concatenate([[0],click]))
y=y+click*0.6
# fade end
f2=int(0.01*SR); y[-f2:]*=np.linspace(1,0,f2)
samples[7]=(to_pcm(y,20000), "Kick", 64, 128)
# 8 Snare
n=int(0.20*SR); t=np.arange(n)/SR
noise=rng.standard_normal(n)
# simple bandpass-ish: noise - lowpassed noise (one-pole)
lp=np.zeros(n); alpha=0.25
for i in range(1,n): lp[i]=lp[i-1]+alpha*(noise[i]-lp[i-1])
hp=noise-lp
body=np.sin(2*np.pi*190*t)*np.exp(-t/0.05)*0.5
y=hp*np.exp(-t/0.055)+body
y*= (1-np.exp(-t/0.0015))  # fast attack smoothing? Actually attack ramp
f2=int(0.008*SR); y[-f2:]*=np.linspace(1,0,f2)
samples[8]=(to_pcm(y,15000), "Snare", 60, 128)
# 9 HatClosed
n=int(0.07*SR); t=np.arange(n)/SR
noise=rng.standard_normal(n)
lp=np.zeros(n); alpha=0.18
for i in range(1,n): lp[i]=lp[i-1]+alpha*(noise[i]-lp[i-1])
hp=noise-lp
y=hp*np.exp(-t/0.014)
f2=int(0.004*SR); y[-f2:]*=np.linspace(1,0,f2)
samples[9]=(to_pcm(y,11000), "HatClosed", 54, 128)
# 10 HatOpen
n=int(0.32*SR); t=np.arange(n)/SR
noise=rng.standard_normal(n)
lp=np.zeros(n); alpha=0.18
for i in range(1,n): lp[i]=lp[i-1]+alpha*(noise[i]-lp[i-1])
hp=noise-lp
y=hp*np.exp(-t/0.085)
f2=int(0.01*SR); y[-f2:]*=np.linspace(1,0,f2)
samples[10]=(to_pcm(y,10000), "HatOpen", 54, 128)
# 11 Riser
n=int(1.5*SR); t=np.arange(n)/SR
noise=rng.standard_normal(n)
# lowpass with rising alpha
lp=np.zeros(n); y_noise=np.zeros(n)
for i in range(1,n):
    alpha=0.02+0.45*(i/n)  # rising cutoff
    lp[i]=lp[i-1]+alpha*(noise[i]-lp[i-1])
    y_noise[i]=noise[i]-lp[i]  # hp component grows? Instead use lp as body + hp hiss?
# body = lp (sweep up) + hiss
y=lp*1.2 + (noise-lp)*0.25
# sine sweep 380->2200
f=np.exp(np.linspace(np.log(380), np.log(2200), n))
phase=np.cumsum(2*np.pi*f/SR)
y+=np.sin(phase)*0.6
e=np.linspace(0,1,n)**1.8
e[-int(0.03*SR):]*=np.linspace(1,0.3,int(0.03*SR))
# Actually riser should end abruptly? fade slightly
y*=e
samples[11]=(to_pcm(y,12000), "Riser", 58, 128)
# 12 Tom
n=int(0.26*SR); t=np.arange(n)/SR
f=np.exp(np.linspace(np.log(150), np.log(92), n))
phase=np.cumsum(2*np.pi*f/SR)
y=np.sin(phase)*np.exp(-t/0.075)
y+=np.sin(phase*2)*np.exp(-t/0.04)*0.2
f2=int(0.008*SR); y[-f2:]*=np.linspace(1,0,f2)
samples[12]=(to_pcm(y,14000), "Tom", 60, 128)

for k,(pcm,name,vol,pan) in samples.items():
    print(k,name,len(pcm), "peak", np.abs(pcm).max(), "rms", int(np.sqrt((pcm.astype(float)**2).mean())))
    # save pcm for batch builder
    np.save(f"/workspace/work/sample{k}.npy", pcm)
import pickle
meta={k:(name,vol,pan) for k,(pcm,name,vol,pan) in samples.items()}
open("/workspace/work/meta.json","w").write(json.dumps(meta))
