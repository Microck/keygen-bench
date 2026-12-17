import sys, os
sys.path.insert(0,'/workspace/work')
from lib import wav_write
import numpy as np

SR = 22050
rng = np.random.default_rng(20240607)
OUT = '/workspace/work/samples3'
os.makedirs(OUT, exist_ok=True)

# THE ENGINE'S PITCH RULE (measured precisely):
#   freq(note_byte N, relnote R) = sample_freq * 2^((N - 77.7844 + R)/12)
# Standard pitch for XM byte N is 440 * 2^((N-58)/12).
# => Authoring every pitched sample at F0 = 440*2^((77.7844-58)/12) = 1379.62 Hz
#    makes all notes play in standard tuning with relnote=0.
F0 = 440.0 * 2**((65.78429420506488 - 58)/12)
print("F0 =", F0)

def t_of(n): return np.arange(n)/SR

def fade(x, ms=6):
    n = int(SR*ms/1000)
    if 0 < n < len(x):
        x[-n:] *= np.linspace(1,0,n)
    return x

def norm(x, peak=0.85):
    m = np.abs(x).max()
    if m > 0: x = x/m*peak
    return x

def save(name, x, peak=0.85):
    x = norm(np.asarray(x, dtype=np.float64), peak)
    x = fade(x)
    # store as int8 numpy array (what the XM writer expects)
    i8 = np.clip(np.round(x*127), -128, 127).astype(np.int8)
    np.save(f'{OUT}/{name}.npy', i8)
    print(f"  {name:12s} {len(x):6d} samples  {len(x)/SR:5.3f}s  peak={np.abs(i8).max()}")

def lowpass(x, a):
    y=np.zeros(len(x)); acc=0.0
    for i in range(len(x)):
        acc += a*(x[i]-acc); y[i]=acc
    return y

def saw_stack(dur, f, nharm=12, detune=0.0):
    n=int(dur*SR); t=t_of(n)
    x=np.zeros(n)
    for h in range(1, nharm+1):
        fh = f*(1+detune)*h
        if fh > SR*0.45: break
        x += np.sin(2*np.pi*fh*t + rng.uniform(0,6.28))/h
    return x

# ================= DRUMS (unpitched, authored freely) =================
print("drums:")
def kick(dur=0.30, f0=180, f1=55, pdec=0.035, adec=0.10):
    n=int(dur*SR); t=t_of(n)
    f = f1 + (f0-f1)*np.exp(-t/pdec)
    ph = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(ph)*np.exp(-t/adec)
    click = rng.normal(0,1,n)*np.exp(-t/0.0025)*0.7
    return np.tanh((body*1.5+click)*1.9)
save('kick', kick(), 0.92)

def snare(dur=0.22, tone=195):
    n=int(dur*SR); t=t_of(n)
    nz = rng.normal(0,1,n)
    for _ in range(3):
        nz = np.diff(np.concatenate([[0],nz]))
    e = np.exp(-t/0.065)
    body = np.sin(2*np.pi*tone*t)*np.exp(-t/0.035)*0.45
    return np.tanh((nz*0.8*e + body)*1.4)
save('snare', snare(), 0.8)

def hat(dur=0.055, dec=0.016):
    n=int(dur*SR); t=t_of(n)
    nz = rng.normal(0,1,n)
    for _ in range(4):
        nz = np.diff(np.concatenate([[0],nz]))
    return nz*np.exp(-t/dec)*0.5
save('hat', hat(), 0.85)

def ohat(dur=0.28, dec=0.09):
    n=int(dur*SR); t=t_of(n)
    nz = rng.normal(0,1,n)
    for _ in range(4):
        nz = np.diff(np.concatenate([[0],nz]))
    return nz*np.exp(-t/dec)*0.45
save('ohat', ohat(), 0.85)

def clap(dur=0.26):
    n=int(dur*SR); t=t_of(n)
    nz = rng.normal(0,1,n)
    for _ in range(3):
        nz = np.diff(np.concatenate([[0],nz]))
    e = np.zeros(n)
    for k,off in enumerate([0.0,0.009,0.019,0.030]):
        i0=int(off*SR)
        e[i0:] += np.exp(-(t[i0:]-off)/0.030)*(0.9 if k<3 else 0.6)
    return nz*np.clip(e,0,1.2)*0.5
save('clap', clap(), 0.9)

def wood(dur=0.09, f=1500):
    n=int(dur*SR); t=t_of(n)
    x = np.sin(2*np.pi*f*t)*np.exp(-t/0.016)
    x += 0.5*np.sin(2*np.pi*f*1.7*t)*np.exp(-t/0.009)
    x += rng.normal(0,1,n)*np.exp(-t/0.0025)*0.3
    return x*0.6
save('wood', wood(), 0.85)

def tom(dur=0.26, f0=220, f1=115):
    n=int(dur*SR); t=t_of(n)
    f = f1+(f0-f1)*np.exp(-t/0.045)
    ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)*np.exp(-t/0.12)
    x+= rng.normal(0,1,n)*np.exp(-t/0.007)*0.2
    return np.tanh(x*1.3)
save('tom', tom(), 0.75)

# ================= PITCHED SAMPLES (authored at F0) =================
print("pitched (F0 = %.2f Hz):" % F0)
def bass_saw(dur=0.28):
    n=int(dur*SR); t=t_of(n)
    # fundamental + a few harmonics only (keeps it in the bass register)
    x = np.zeros(n)
    for h in range(1, 6):
        fh = F0*h
        if fh > SR*0.45: break
        x += np.sin(2*np.pi*fh*t + rng.uniform(0,6.28)) / (h**1.3)
    x = lowpass(x, 0.12)
    e = np.minimum(1,t/0.004)*np.exp(-t/0.22)
    # sub-octave sine for weight
    sub = np.sin(2*np.pi*(F0/2)*t)*0.7
    return np.tanh((x*e*1.4 + sub*e)*1.1)
save('bass_saw', bass_saw(), 0.82)

def sub(dur=0.42):
    n=int(dur*SR); t=t_of(n)
    x = np.sin(2*np.pi*F0*t)
    e = np.minimum(1,t/0.006)*np.exp(-t/0.36)
    return x*e
save('sub', sub(), 0.88)

def pluck(dur=0.40):
    n=int(dur*SR)
    N = max(2,int(round(SR/F0)))
    buf = rng.uniform(-1,1,N)
    for _ in range(3):
        buf = 0.5*(buf+np.roll(buf,1))
    out=np.zeros(n); idx=0; prev=0.0
    for i in range(n):
        v=buf[idx]; out[i]=v
        nv=0.996*0.5*(v+prev); prev=v
        buf[idx]=nv; idx=(idx+1)%N
    e=np.minimum(1,np.arange(n)/(0.002*SR))
    return out*e
save('pluck', pluck(), 0.95)

def lead(dur=0.50):
    n=int(dur*SR); t=t_of(n)
    x=np.zeros(n)
    for d in (-0.006, 0.0, 0.006):
        x += saw_stack(dur, F0, nharm=9, detune=d)
    x/=3
    x = lowpass(x, 0.28)
    e = np.minimum(1,t/0.008)*np.exp(-t/0.40)
    return np.tanh(x*e*1.9)
save('lead', lead(), 0.75)

def pad(dur=1.4):
    n=int(dur*SR); t=t_of(n)
    x=np.zeros(n)
    for d in (-0.004,0,0.004):
        x += saw_stack(dur, F0, nharm=7, detune=d)
    x/=3
    x = lowpass(x, 0.09)
    e = np.minimum(1,t/0.20)*np.minimum(1,(dur-t)/0.30)
    return x*np.clip(e,0,1)
save('pad', pad(), 0.7)

def stab(dur=0.30):
    n=int(dur*SR); t=t_of(n)
    x=np.zeros(n)
    for d in (-0.003,0.003):
        x += saw_stack(dur, F0, nharm=10, detune=d)
    x/=2
    x = lowpass(x, 0.38)
    e=np.minimum(1,t/0.003)*np.exp(-t/0.08)
    return np.tanh(x*e*2.1)
save('stab', stab(), 0.75)

def bell(dur=0.40):
    # bell partials authored relative to F0*4 (two octaves up) then compensated with relnote=-24
    n=int(dur*SR); t=t_of(n)
    f=F0*4
    x = np.sin(2*np.pi*f*t)*np.exp(-t/0.16)
    x += 0.4*np.sin(2*np.pi*f*2.01*t)*np.exp(-t/0.08)
    x += 0.2*np.sin(2*np.pi*f*3.02*t)*np.exp(-t/0.045)
    x += 0.1*np.sin(2*np.pi*f*4.98*t)*np.exp(-t/0.025)
    return x*np.minimum(1,t/0.002)
save('bell', bell(), 0.9)

def sinelead(dur=0.40):
    n=int(dur*SR); t=t_of(n)
    x = np.sin(2*np.pi*F0*t) + 0.22*np.sin(2*np.pi*F0*2*t)
    e=np.minimum(1,t/0.01)*np.exp(-t/0.32)
    return x*e
save('sinelead', sinelead(), 0.8)

def brass(dur=0.42):
    n=int(dur*SR); t=t_of(n)
    x=np.zeros(n)
    for h in range(1,14):
        fh=F0*h
        if fh>SR*0.45: break
        x += np.sin(2*np.pi*fh*t)/h*(1 if h<5 else 0.6)
    x/=4
    x=lowpass(x,0.20)
    e=np.minimum(1,t/0.03)*np.exp(-t/0.35)
    return np.tanh(x*e*1.7)
save('brass', brass(), 0.75)

def square(dur=0.26, duty=0.5):
    n=int(dur*SR); t=t_of(n)
    ph=(F0*t)%1.0
    x=np.where(ph<duty,1.0,-1.0)
    x=np.convolve(x, np.ones(4)/4, mode='same')
    e=np.minimum(1,t/0.003)*np.exp(-t/0.22)
    return x*e
save('square', square(), 0.6)

# ================= FX (unpitched) =================
print("fx:")
def riser(dur=1.6):
    n=int(dur*SR); t=t_of(n)
    nz=rng.normal(0,1,n)
    y=np.zeros(n); acc=0.0
    for i in range(n):
        a = 0.02 + 0.6*(i/n)**2
        acc += a*(nz[i]-acc); y[i]=acc
    return y*(t/dur)**1.5
save('riser', riser(), 0.95)

def downlifter(dur=1.3):
    n=int(dur*SR); t=t_of(n)
    nz=rng.normal(0,1,n)
    y=np.zeros(n); acc=0.0
    for i in range(n):
        a = 0.6*(1-i/n)+0.01
        acc += a*(nz[i]-acc); y[i]=acc
    return y*(1-t/dur)**1.2
save('downlifter', downlifter(), 0.95)

def impact(dur=1.0):
    n=int(dur*SR); t=t_of(n)
    f = 95*np.exp(-t/0.22)+32
    ph = 2*np.pi*np.cumsum(f)/SR
    x = np.sin(ph)*np.exp(-t/0.40)
    x += rng.normal(0,1,n)*np.exp(-t/0.10)*0.3
    return np.tanh(x*1.6)
save('impact', impact(), 0.85)
