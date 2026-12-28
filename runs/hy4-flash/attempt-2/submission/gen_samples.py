import numpy as np, wave, os
sr=44100
outdir='/workspace/samples'
f0=261.625565

def write(name, x, peak=0.82):
    x=np.asarray(x,dtype=np.float64)
    x=x-np.mean(x)
    m=np.max(np.abs(x))+1e-12
    x=x/m*peak
    pcm=np.clip(np.round(x*32767),-32768,32767).astype('<i2')
    path=os.path.join(outdir,name+'.wav')
    with wave.open(path,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print(name, len(pcm), 'peak', round(float(np.max(np.abs(pcm))/32768),3))

def env_ar(t, atk, tau, floor=0.0, tail=0.0, dur=None):
    e=np.ones_like(t)
    e*=1-np.exp(-t/atk)
    e*=np.exp(-t/tau)
    if floor: e=np.maximum(e, floor*np.exp(-t/(tau*4)))
    if tail and dur is not None:
        e*=np.clip((dur-t)/tail,0,1)
    return e

# 1. Volt Lead: bright saw/square hybrid, fast attack + decaying brightness
dur=0.26; t=np.arange(int(sr*dur))/sr
ph=2*np.pi*f0*t*(1+0.0035*np.sin(2*np.pi*5.2*t))
saw=np.zeros_like(t); sq=np.zeros_like(t)
for n in range(1,21):
    roll=np.exp(-n/11.0)
    saw+=(1.0/n)*roll*np.sin(n*ph)
    if n%2: sq+=(1.0/n)*roll*np.sin(n*ph)
# second slightly detuned voice
ph2=2*np.pi*(f0*1.004)*t
det=np.sum([(1.0/n)*np.exp(-n/13.0)*np.sin(n*ph2) for n in range(1,17)],axis=0)
raw=0.62*saw+0.28*sq+0.22*det
a=env_ar(t,0.002,0.060,0.008,0.055,dur)
# brightness decay on upper harmonics approximated by blending in a sine
blend=np.exp(-t*5.0)
x=(raw*(0.55+0.45*blend) + 0.35*np.sin(ph)*(1-blend))*a
write('lead',x,0.92)

# 2. Ice Bell: FM inharmonic bell
dur=0.50; t=np.arange(int(sr*dur))/sr
fmod=f0*2.01
idx=6.0*np.exp(-t*10.0)
carrier=2*np.pi*f0*t
mod=idx*np.sin(2*np.pi*fmod*t)
x=np.sin(carrier+mod)
x+=0.45*np.sin(2*np.pi*f0*2.76*t)*np.exp(-t*3.2)
x+=0.25*np.sin(2*np.pi*f0*5.41*t)*np.exp(-t*5.0)
x*= (1-np.exp(-t/0.002))*np.exp(-t*5.0)
x*=np.clip((dur-t)/0.13,0,1)
write('bell',x,0.90)

# 3. Arp pluck: bright plucked string with fast decay
dur=0.14; t=np.arange(int(sr*dur))/sr
pluck=np.zeros_like(t)
for n in range(1,19):
    amp=(1.0/(n**0.72))*np.exp(-n/16.0)
    decay=np.exp(-t*(22.0+4.0*n))
    pluck+=amp*decay*np.sin(2*np.pi*f0*n*t+0.15*n)
noise=np.random.default_rng(123).normal(0,1,len(t))
noise=noise-np.roll(noise,1)
pluck+=0.12*noise*np.exp(-t*160)*np.clip((dur-t)/0.03,0,1)
write('arp',pluck,0.88)

# 4. Sub bass: sine with saturated harmonics
dur=0.28; t=np.arange(int(sr*dur))/sr
p=2*np.pi*f0*t
b=0.75*np.sin(p)+0.28*np.sin(2*p)*np.exp(-t*2.0)+0.13*np.sin(3*p)*np.exp(-t*3.5)+0.07*np.sin(4*p)*np.exp(-t*5.0)
b=np.tanh(b*1.4)
e=(1-np.exp(-t/0.003))*np.exp(-t*0.070)*0.90+0.10*np.exp(-t*0.035)
e*=np.clip((dur-t)/0.075,0,1)
write('bass',b*e,0.72)

# 5. Kick
dur=0.34; t=np.arange(int(sr*dur))/sr
f=52+105*np.exp(-t/0.032)
phase=2*np.pi*np.cumsum(f)/sr
k=np.sin(phase)*np.exp(-t*11.0)
rng=np.random.default_rng(7); nz=rng.normal(0,1,len(t))
k+=0.22*nz*np.exp(-t*120)
k*=np.clip((dur-t)/0.05,0,1)
write('kick',k,0.95)

# 6. Snare
dur=0.26; t=np.arange(int(sr*dur))/sr
rng=np.random.default_rng(99); nz=rng.normal(0,1,len(t))
hp=nz-np.roll(nz,1)*0.85
s=0.72*hp*np.exp(-t*17.0)+0.32*np.sin(2*np.pi*185*t)*np.exp(-t*23.0)
s+=0.18*np.sin(2*np.pi*330*t)*np.exp(-t*30.0)
s*=np.clip((dur-t)/0.02,0,1)
write('snare',s,0.92)

# 7. Closed hat
dur=0.10; t=np.arange(int(sr*dur))/sr
rng=np.random.default_rng(31); nz=rng.normal(0,1,len(t))
hp=nz-np.roll(nz,1)
hp=hp-np.roll(hp,1)*0.5
h=hp*np.exp(-t*65.0)*np.clip((dur-t)/0.008,0,1)
write('hat_closed',h,0.75)

# 8. Open hat
dur=0.36; t=np.arange(int(sr*dur))/sr
rng=np.random.default_rng(32); nz=rng.normal(0,1,len(t))
hp=nz-np.roll(nz,1)
hp=hp-np.roll(hp,1)*0.5
h=hp*np.exp(-t*11.0)*np.clip((dur-t)/0.03,0,1)
write('hat_open',h,0.68)

# 9/10. Chord pads (minor and major voicings), played from root note
def chord(name, ratios):
    dur=1.55; t=np.arange(int(sr*dur))/sr
    sig=np.zeros_like(t)
    for j,r in enumerate(ratios):
        p=2*np.pi*f0*r*t
        v=0.55*np.sin(p)+0.2*np.sin(2*p)+0.1*np.sin(3*p)
        v*=np.exp(-t*(0.9+0.12*j))
        sig+=v*(0.9**j)
    # slowish attack, long tail
    e=(1-np.exp(-t/0.055))*np.clip((dur-t)/0.45,0,1)
    write(name,sig*e,0.68)
chord('pad_minor',[1.0,1.189207,1.498307,2.0])
chord('pad_major',[1.0,1.259921,1.498307,2.0])
