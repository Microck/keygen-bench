import numpy as np, wave, os, json
SR=44100; OUT="/workspace/work/samplesF"; os.makedirs(OUT,exist_ok=True)
F0=261.625565
def write(p,x):
    x=np.clip(x,-0.99,0.99)
    with wave.open(p,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype(np.int16).tobytes())
def cycles_len(dur):
    k=int(round(dur*F0)); return int(round(k*SR/F0)), k
def finish(wave,env,peak):
    wave=wave-wave.mean()
    x=wave*env; x[0]=0; p=np.max(np.abs(x)); return x/p*peak
def lead():
    Na,_=cycles_len(0.04); Ns,_=cycles_len(0.80); N=Na+Ns; t=np.arange(N)/SR
    ph=(F0*t)%1.0; saw=2*ph-1; pulse=np.where(ph<0.28,1.0,-1.0); sq=np.where(ph<0.5,1.0,-1.0)
    # softer: less saw, more sine body
    wave=0.34*saw+0.38*pulse+0.14*sq+0.28*np.sin(2*np.pi*2*F0*t)+0.10*np.sin(2*np.pi*3*F0*t)+0.18*np.sin(2*np.pi*F0*t)
    wave=np.convolve(wave,np.ones(7)/7,mode='same')
    env=np.ones(N); env[:Na]=np.linspace(0,1,Na)**1.5
    return finish(wave,env,0.84),Na,Ns
def bass():
    Na,_=cycles_len(0.008); Ns,_=cycles_len(0.60); N=Na+Ns; t=np.arange(N)/SR
    mod=np.full(N,0.6)
    wave=np.sin(2*np.pi*F0*t+mod*np.sin(2*np.pi*2*F0*t))
    ph=(F0*t)%1.0; saw=2*ph-1; wave=0.70*wave+0.28*saw+0.32*np.sin(2*np.pi*F0*t)
    wave=np.convolve(wave,np.ones(9)/9,mode='same')
    env=np.ones(N); env[:Na]=np.linspace(0,1,Na)
    return finish(wave,env,0.88),Na,Ns
def pad():
    Na,_=cycles_len(0.07); Ns,_=cycles_len(1.0); N=Na+Ns; t=np.arange(N)/SR
    def saw_at(m):
        ph=(F0*m*t)%1.0; return 2*ph-1
    wave=0.32*saw_at(1)+0.32*saw_at(1)+0.30*np.sin(2*np.pi*F0*t)+0.16*np.sin(2*np.pi*2*F0*t)+0.08*np.sin(2*np.pi*3*F0*t)+0.10*saw_at(2)
    wave=np.convolve(wave,np.ones(15)/15,mode='same')
    env=np.ones(N); env[:Na]=np.linspace(0,1,Na)**2
    return finish(wave,env,0.58),Na,Ns
def sub():
    Na,_=cycles_len(0.008); Ns,_=cycles_len(0.70); N=Na+Ns; t=np.arange(N)/SR
    wave=np.sin(2*np.pi*F0*t)
    env=np.ones(N); env[:Na]=np.linspace(0,1,Na)
    return finish(wave,env,0.86),Na,Ns
def fade_ends(x,f=2):
    ff=int(SR*f/1000); x=x.copy()
    if len(x)>2*ff: x[:ff]*=np.linspace(0,1,ff); x[-ff:]*=np.linspace(1,0,ff)
    x[0]=0; return x
def oneshot(x,peak):
    x=x-x.mean(); p=np.max(np.abs(x)); x=x/p*peak; return fade_ends(x,2)
def kick():
    sr=SR; N=int(sr*0.26); t=np.arange(N)/sr; freq=46+110*np.exp(-t*30); phase=2*np.pi*np.cumsum(freq)/sr; x=np.sin(phase)+0.35*np.sin(2*np.pi*900*t)*np.exp(-t*90); return oneshot(x*np.exp(-t*8.5),0.95),0,0
def snare():
    sr=SR; N=int(sr*0.20); t=np.arange(N)/sr; rng=np.random.RandomState(42); noise=rng.randn(N); noise=np.convolve(noise,np.ones(5)/5,mode='same'); noise=np.diff(noise,prepend=0); tone=np.sin(2*np.pi*190*t)*np.exp(-t*28); return oneshot(noise*0.6*np.exp(-t*13)+tone*0.45,0.84),0,0
def clap():
    sr=SR; N=int(sr*0.28); t=np.arange(N)/sr; rng=np.random.RandomState(7); noise=rng.randn(N); noise=np.convolve(noise,np.ones(6)/6,mode='same'); noise=np.diff(noise,prepend=0); env=np.zeros(N)
    for s in [0,0.011,0.022]:
        i=int(s*sr); env[i:]=np.maximum(env[i:],np.exp(-(t[i:]-s)*15))
    env=np.maximum(env,0.5*np.exp(-t*9)); return oneshot(noise*env+0.12*np.sin(2*np.pi*1100*t)*env,0.78),0,0
def hatc():
    sr=SR; N=int(sr*0.06); t=np.arange(N)/sr; rng=np.random.RandomState(123); noise=rng.randn(N); noise=np.convolve(noise,np.ones(3)/3,mode='same'); noise=np.diff(noise,prepend=0); noise=np.diff(noise,prepend=0); return oneshot(noise*np.exp(-t*55),0.62),0,0
def hato():
    sr=SR; N=int(sr*0.32); t=np.arange(N)/sr; rng=np.random.RandomState(321); noise=rng.randn(N); noise=np.convolve(noise,np.ones(3)/3,mode='same'); noise=np.diff(noise,prepend=0); noise=np.diff(noise,prepend=0); return oneshot(noise*np.exp(-t*10),0.62),0,0
def crash():
    sr=SR; N=int(sr*1.1); t=np.arange(N)/sr; rng=np.random.RandomState(999); noise=rng.randn(N); noise=np.convolve(noise,np.ones(5)/5,mode='same'); noise=np.diff(noise,prepend=0); return oneshot(noise*np.exp(-t*3.5),0.60),0,0
def riser():
    sr=SR; N=int(sr*0.95); t=np.arange(N)/sr; freq=180+1700*(t/0.95)**2; phase=2*np.pi*np.cumsum(freq)/sr; rng=np.random.RandomState(55); noise=rng.randn(N); noise=np.convolve(noise,np.ones(12)/12,mode='same'); x=0.4*np.sin(phase)+0.3*noise; return oneshot(x*(t/0.95)**1.5,0.66),0,0
def arp():
    sr=SR; N=int(sr*0.26); t=np.arange(N)/sr; ph=(F0*t)%1.0; sq=np.where(ph<0.5,1.0,-1.0); x=np.convolve(sq,np.ones(5)/5,mode='same')+0.25*np.sin(2*np.pi*F0*t); return oneshot(x*np.exp(-t*6.5),0.74),0,0
def stab():
    sr=SR; N=int(sr*0.30); t=np.arange(N)/sr; ph=(F0*t)%1.0; saw=2*ph-1; pulse=np.where(ph<0.22,1.0,-1.0); x=0.5*saw+0.42*pulse+0.28*np.sin(2*np.pi*2*F0*t); x=np.convolve(x,np.ones(5)/5,mode='same'); return oneshot(x*np.exp(-t*8.5),0.80),0,0

funcs={"lead":lead,"bass":bass,"pad":pad,"sub":sub,"kick":kick,"snare":snare,"clap":clap,"hatc":hatc,"hato":hato,"crash":crash,"riser":riser,"arp":arp,"stab":stab}
info={}
for name,fn in funcs.items():
    x,ls,ll=fn(); write(f"{OUT}/{name}.wav",x); info[name]=(len(x),ls,ll)
    print(name, f"len={len(x)} ls={ls} ll={ll} rms={np.sqrt((x**2).mean()):.3f} peak={np.max(np.abs(x)):.2f}")
with open(f"{OUT}/info.json","w") as f: json.dump(info,f,indent=1)
