import numpy as np, wave, os
SR=44100
OUT='/workspace/work/samples2'
os.makedirs(OUT, exist_ok=True)
rng=np.random.default_rng(1234)

def save(name, data, peak=0.9):
    data=np.asarray(data,dtype=float)
    m=np.max(np.abs(data)) if len(data) else 0
    if m>0: data=data/m*peak
    ints=(np.clip(data,-1,1)*32767).astype(np.int16)
    path=os.path.join(OUT,name)
    with wave.open(path,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(ints.tobytes())
    print(f"{name}: {len(ints)} frames {len(ints)/SR:.3f}s peak_in={m:.3f} rms={np.sqrt(np.mean(data**2)):.3f}")
    return path

def fft_filter(x, fn):
    X=np.fft.rfft(x); freqs=np.fft.rfftfreq(len(x),1/SR)
    H=fn(freqs); H=np.clip(H,0,1)
    y=np.fft.irfft(X*H, len(x))
    return y

def hp(x,fc,q=300):
    return fft_filter(x, lambda f: 1/(1+np.exp(-(f-fc)/q)))
def lp(x,fc,q=300):
    return fft_filter(x, lambda f: 1/(1+np.exp((f-fc)/q)))
def bp(x,lo,hi):
    return hp(lp(x,hi,250),lo,250)

def tsec(dur): return np.arange(int(SR*dur))/SR

# KICK 0.4s
t=tsec(0.45)
freq=47+135*np.exp(-t*22)
phase=2*np.pi*np.cumsum(freq)/SR
kick=np.sin(phase)*np.exp(-t*10)
kick[kick.shape[0]//50:]=kick[kick.shape[0]//50:]  # noop
noise=rng.standard_normal(len(t))
click=hp(noise,3000)*np.exp(-t*220)*0.7
save('kick.wav', kick*1.0+click, peak=0.92)

# SNARE 0.25s
t=tsec(0.28)
noise=rng.standard_normal(len(t))
sn=bp(noise,1200,7500)*np.exp(-t*16)
body=np.sin(2*np.pi*185*t)*np.exp(-t*32)*0.7
snap=hp(noise,5000)*np.exp(-t*90)*0.5
save('snare.wav', sn*0.9+body+snap, peak=0.88)

# CLAP 0.35s
t=tsec(0.38)
noise=rng.standard_normal(len(t))
env=np.zeros_like(t)
for tb in [0.0,0.019,0.037]:
    env+=np.exp(-np.abs(t-tb)*160)*(t>=tb*0.9)
env+= (t>=0.037)*np.exp(-(t-0.037)*11)*0.6
cl=bp(noise,900,4200)*env
save('clap.wav', cl, peak=0.85)

# HAT CLOSED
t=tsec(0.09); noise=rng.standard_normal(len(t))
save('hatc.wav', hp(noise,7500)*np.exp(-t*95), peak=0.75)

# HAT OPEN
t=tsec(0.42); noise=rng.standard_normal(len(t))
save('hato.wav', hp(noise,6800)*np.exp(-t*13), peak=0.78)

# SHAKER
t=tsec(0.16); noise=rng.standard_normal(len(t))
env=(1-np.exp(-t*90))*np.exp(-t*26)
save('shaker.wav', bp(noise,5200,11000)*env, peak=0.7)

# CRASH 1.9s
t=tsec(1.9); noise=rng.standard_normal(len(t))
cr=hp(noise,5200)*(np.exp(-t*2.6)*0.9+0.08*np.exp(-t*0.8))
# metallic partials
for f in [5230,7410,9870]:
    cr+=np.sin(2*np.pi*f*t+rng.uniform(0,6))*np.exp(-t*4.5)*0.06
save('crash.wav', cr, peak=0.8)

# RISER exactly 16 rows at bpm140 speed6: 16*6*2.5/140=1.7142857s =75600 frames
N_RISER=75600
t=np.arange(N_RISER)/SR; T=N_RISER/SR
noise=rng.standard_normal(N_RISER)
# one-pole hp time-varying in blocks
out=np.zeros(N_RISER); lpstate=0.0
block=1024
for i in range(0,N_RISER,block):
    frac=i/N_RISER
    fc=400+7600*(frac**1.6)
    # one-pole lowpass coeff for fc
    a=np.exp(-2*np.pi*fc/SR)
    seg=noise[i:i+block]; o=np.empty_like(seg)
    s=lpstate
    for j,x in enumerate(seg):
        s = a*s + (1-a)*x
        o[j]=x-s
    lpstate=s
    out[i:i+block]=o
amp=(t/T)**1.7*0.95+0.02
gliss_freq=180*(2**((t/T)*3.2))  # ~180->1650
gliss=np.sin(2*np.pi*np.cumsum(gliss_freq)/SR)*(t/T)*0.25
save('riser.wav', out*amp+gliss, peak=0.82)

# LOOPED WAVEFORMS N=16384, 97 cycles fundamental
N=16384; CYC=97; n=np.arange(N)
base_phase=2*np.pi*CYC*n/N
def harm(amps, phases=None):
    y=np.zeros(N)
    for k,a in amps.items():
        y+=a*np.sin(base_phase*k + (phases.get(k,0) if phases else 0))
    return y
# BASS loop: saw-ish harmonics 1..24
amps={k:(1.0/(k**0.85))*np.exp(-k/26) for k in range(1,25)}
bass=harm(amps)
bass=np.tanh(bass*1.15)
save('bass_loop.wav', bass, peak=0.85)

# PAD loop: detuned saw soft
pad=np.zeros(N)
for k in range(1,13):
    a=(1.0/k)*np.exp(-k/13)
    pad+=a*np.sin(base_phase*k)
    if k<=5:
        pad+=a*0.5*np.sin(base_phase*k + 2*np.pi*n/N)      # +1 cycle per loop
        pad+=a*0.5*np.sin(base_phase*k - 2*np.pi*n/N)      # -1
        pad+=a*0.28*np.sin(base_phase*k + 4*np.pi*n/N*1)   # +2 cycles? phase term 2 cycles: use below
# fix last detune: redo cleanly
pad=np.zeros(N)
for k in range(1,13):
    a=(1.0/k)*np.exp(-k/13)
    pad+=a*np.sin(base_phase*k)
    if k<=5:
        pad+=a*0.5*np.sin((base_phase*k) + 2*np.pi*n/N)
        pad+=a*0.5*np.sin((base_phase*k) - 2*np.pi*n/N)
pad=np.tanh(pad*0.9)
save('pad_loop.wav', pad, peak=0.8)

# ARP square loop
amps={}
for k in range(1,20):
    if k%2==1: amps[k]=(1.0/k)*np.exp(-k/24)
    else: amps[k]=0.12/k
arp=harm(amps); arp=np.tanh(arp*1.1)
save('arp_loop.wav', arp, peak=0.82)

# LEAD PLUCK non-loop, fundamental 261.17 (44100*97/16384)
f0=SR*97/16384
t=tsec(0.95)
lead=np.zeros(len(t))
bright=np.zeros(len(t))
for cents in [-4,4]:
    ff=f0*2**(cents/1200)
    for k in range(1,29):
        a=(1.0/k)*np.exp(-k/20)
        s=np.sin(2*np.pi*ff*k*t)
        lead+=a*s*0.5
        if k>8: bright+=a*s*0.5
env=np.exp(-t*3.1)
envb=np.exp(-t*9)
sig=lead*env + bright*envb*0.7
# gentle attack smoothing first 2ms
sig[:88]*=np.linspace(0,1,88)
save('lead_pluck.wav', sig, peak=0.88)

print("f0 loop fundamental at C4 rel28:", f0)
