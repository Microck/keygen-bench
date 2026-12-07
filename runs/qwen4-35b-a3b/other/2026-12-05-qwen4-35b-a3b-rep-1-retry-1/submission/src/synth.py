import numpy as np, wave, os
SR=44100
OUT='/workspace/proj/smp'
def wav(fn,x,peak=0.95):
    x=np.asarray(x,dtype=float)
    m=np.abs(x).max()
    if m>0: x=x*(peak/m)
    x=np.clip(x,-1,1)
    w=wave.open(os.path.join(OUT,fn),'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
    return x
def env_adsr(n,a,d,s_lvl,r,total=None,sustain=None):
    """simple AD + optional sustain-hold + release; n total samples"""
    e=np.ones(n)
    ai=int(a*SR); di=int(d*SR)
    if ai>0: e[:ai]*=np.linspace(0,1,ai)**1.2
    if di>0 and ai+di<n: e[ai:ai+di]*=np.linspace(1,s_lvl,di)
    if ai+di<n: e[ai+di:]=s_lvl
    if r and r>0:
        ri=int(r*SR)
        if ri<n: e[n-ri:]*=np.linspace(1,0,ri)**1.5
    return e
def fft_band(x,lo,hi,soft=0.3):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR)
    g=np.ones_like(f)
    lo0,hi0=lo*(1-soft),hi*(1+soft)
    g[(f<lo0)|(f>hi0)]=0
    # smooth edges
    def ramp(mask_f,center,width):
        return np.clip(1-np.abs(f-center)/width,0,1)
    g*= np.where((f>=lo0)&(f<=lo+ (hi-lo)*0 ),1,1)
    # simple raised-cosine edges
    edge=(hi-lo)*0.25+1
    g=((f>=lo-edge)&(f<=lo+edge))*0+g
    m1=(f>=lo)&(f<lo+edge); g[m1]=0.5-0.5*np.cos(np.pi*(f[m1]-lo)/edge)
    m2=(f>hi-edge)&(f<=hi); g[m2]=0.5+0.5*np.cos(np.pi*(f[m2]-hi+edge)/edge)
    return np.fft.irfft(X*g,len(x))
rng=np.random.default_rng(7)

# ---------- LEAD: bright pulse-ish with detune + baked vibrato ----------
def make_lead(dur=1.5,vib_hz=5.6,vib_depth=0.10,bright=1.0,name='lead.wav'):
    n=int(dur*SR); t=np.arange(n)/SR
    f0=440.0
    ph=2*np.pi*f0*t
    # vibrato on instantaneous freq (semitone depth -> phase integral)
    vib=vib_depth*np.sin(2*np.pi*vib_hz*t)  # in semitones
    inst=f0*2**(vib/12.0)
    phv=2*np.pi*np.cumsum(inst)/SR
    x=np.zeros(n)
    # pulse-like: sum of odd+even harmonics with rolloff, 3 detuned voices
    for det,w in [(-6,0.33),(0,0.4),(6,0.33)]:
        fv=inst*2**(det/1200.)
        phv2=2*np.pi*np.cumsum(fv)/SR
        for k in range(1,14):
            a=(1.0/k**1.1)*(bright if k%2==0 else 1.0)*w
            x+=a*np.sin(k*phv2)
    x*=env_adsr(n,0.004,0.09,0.72,0.14)
    x=np.tanh(1.3*x/ (np.abs(x).max()+1e-9) *1.6)*0.8
    # tiny attack click shaping
    wav(name,x)
make_lead()
# softer lead (harm)
make_lead(dur=1.5,vib_hz=5.0,vib_depth=0.08,bright=0.55,name='leadsoft.wav')

# ---------- ARP pluck: fast decay bright ----------
def make_pluck(dur=0.4,tau=0.085,harm_max=16,name='arp.wav',tilt=1.0):
    n=int(dur*SR); t=np.arange(n)/SR
    x=np.zeros(n)
    for k in range(1,harm_max+1):
        a=(1.0/k**tilt)
        x+=a*np.sin(2*np.pi*440*k*t + rng.uniform(0,0.4))
    e=np.exp(-t/tau)
    atk=int(0.002*SR); e[:atk]*=np.linspace(0,1,atk)
    x*=e
    x=np.tanh(1.5*x/(np.abs(x).max()+1e-9)*1.4)*0.85
    wav(name,x)
make_pluck(name='arp.wav',tau=0.075,tilt=0.9)
make_pluck(dur=0.8,tau=0.22,harm_max=8,name='arpsoft.wav',tilt=1.3)

# ---------- BASS short ----------
def make_bass(dur=0.42,name='bass16.wav',sustain=0.5,decay=0.07,odrive=1.8):
    n=int(dur*SR); t=np.arange(n)/SR
    f0=440.0
    x=np.zeros(n)
    # bright saw (harmonics 1/k) + sub sine + slight 2nd voice detuned
    for k in range(1,15):
        x+=(1.0/k)*np.sin(2*np.pi*f0*k*t)
    x+=0.9*np.sin(2*np.pi*f0*t)
    x+=0.5*np.sin(2*np.pi*f0*2**(-5/1200.)*t)  # detuned -5 cents
    x+=0.5*np.sin(2*np.pi*f0*2**(5/1200.)*t)
    # filter env: brightness decays -> approximate by blending bright & mellow versions
    xb=np.zeros(n)
    for k in range(1,5):
        xb+=(1.0/k)*np.sin(2*np.pi*f0*k*t)
    blend=np.exp(-t/0.06)
    x=xb+(x-xb)*blend
    e=env_adsr(n,0.003,decay,sustain,0.05)
    x*=e
    x=np.tanh(odrive*x/(np.abs(x).max()+1e-9)*1.2)*0.9
    wav(name,x)
make_bass()
make_bass(dur=1.7,name='basslong.wav',sustain=0.62,decay=0.25,odrive=1.4)

# ---------- PAD: attack prefix + perfectly periodic loop ----------
def make_pad(name='pad.wav',loop_sec=0.4,fund=220.0):
    A=int(0.05*SR); L=int(loop_sec*SR)
    ta=np.arange(A)/SR; tl=np.arange(L)/SR
    harms=[(1,0.55),(2,0.34),(3,0.26),(4,0.16),(5,0.09),(6,0.055),(8,0.03)]
    def tone(t):
        s=np.zeros_like(t)
        for k,a in harms: s+=a*np.sin(2*np.pi*fund*k*t)
        return s
    atk=tone(ta)*np.linspace(0,1,A)**1.3
    lp=tone(tl)
    # ensure loop continuity: fund*loop_sec integer cycles => all harmonics periodic
    assert abs(fund*loop_sec-round(fund*loop_sec))<1e-6
    wav(name,np.concatenate([atk,lp]))
make_pad(fund=220.0,loop_sec=0.4)   # 88 cycles

# ---------- DRUMS ----------
# kick: pitch sweep 150->45 + click
n=int(0.34*SR); t=np.arange(n)/SR
f_inst=45+ (150-45)*np.exp(-t/0.028)
ph=2*np.pi*np.cumsum(f_inst)/SR
x=np.sin(ph)*np.exp(-t/0.11)
x+=0.5*np.sin(2*ph)*np.exp(-t/0.05)
click=rng.standard_normal(int(0.003*SR))*np.linspace(1,0,int(0.003*SR))
x[:len(click)]+=click*0.5
x=np.tanh(1.6*x)*0.95
wav('kick.wav',x)
# snare: noise + body
n=int(0.26*SR); t=np.arange(n)/SR
noise=rng.standard_normal(n)
nz=fft_band(noise,900,9000,soft=0.5)
body=(np.sin(2*np.pi*190*t)*0.6+np.sin(2*np.pi*331*t)*0.4)*np.exp(-t/0.045)
e=np.exp(-t/0.055)
x=nz*e*0.9+body*0.8
nz2=fft_band(rng.standard_normal(n),2500,12000,soft=0.4)*np.exp(-t/0.02)*0.35
x+=nz2
wav('snare.wav',np.tanh(1.3*x)*0.9)
# hat closed
n=int(0.08*SR); t=np.arange(n)/SR
x=fft_band(rng.standard_normal(n),6000,16000,soft=0.3)*np.exp(-t/0.014)
wav('hatc.wav',x,peak=0.8)
# hat open
n=int(0.42*SR); t=np.arange(n)/SR
x=fft_band(rng.standard_normal(n),5000,15000,soft=0.3)*(np.exp(-t/0.09)*0.8+np.exp(-t/0.02)*0.4)
wav('hato.wav',x,peak=0.75)
# crash
n=int(1.6*SR); t=np.arange(n)/SR
x=fft_band(rng.standard_normal(n),3000,15000,soft=0.35)*(np.exp(-t/0.4)*0.8+np.exp(-t/0.06)*0.5)
x[:int(0.004*SR)]*=np.linspace(0,1,int(0.004*SR))
wav('crash.wav',x,peak=0.7)
# riser: swelling bandpassed noise + chirp
n=int(1.8*SR); t=np.arange(n)/SR
prog=(t/t[-1])
nz=fft_band(rng.standard_normal(n),800,9000,soft=0.4)
# amplitude swell ^2.4
x=nz*(prog**2.4)
# add rising resonance chirp
f_c=180+900*prog**1.6
ch=np.sin(2*np.pi*np.cumsum(f_c)/SR)*(prog**3)*0.35
wav('riser.wav',x*0.8+ch,peak=0.75)
# impact: boom + noise thump
n=int(1.0*SR); t=np.arange(n)/SR
f_i=38+(95-38)*np.exp(-t/0.09)
x=np.sin(2*np.pi*np.cumsum(f_i)/SR)*np.exp(-t/0.28)
th=fft_band(rng.standard_normal(n),60,600,soft=0.4)*np.exp(-t/0.06)*0.8
sh=fft_band(rng.standard_normal(n),2000,9000,soft=0.3)*np.exp(-t/0.02)*0.3
wav('impact.wav',np.tanh(1.4*(x+th+sh))*0.95)
# stab: punchy brass-ish single note
n=int(0.5*SR); t=np.arange(n)/SR
f0=440.0
x=np.zeros(n)
for k in range(1,13):
    x+=(1.0/k**0.8)*np.sin(2*np.pi*f0*k*t+rng.uniform(0,0.3))*(1 if k%2 else 0.8)
x+=0.6*np.sin(2*np.pi*f0*2**(3/1200.)*t)
e=env_adsr(n,0.006,0.05,0.6,0.12)
x*=e
wav('stab.wav',np.tanh(1.6*x/(np.abs(x).max())*1.3)*0.9)
print("samples done:",sorted(os.listdir(OUT)))
