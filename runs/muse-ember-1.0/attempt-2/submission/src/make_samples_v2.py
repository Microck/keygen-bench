import numpy as np, wave, os
sr=44100
os.makedirs("/workspace/work/samples2", exist_ok=True)
def save(name, x):
    xi=(np.clip(x,-1,1)*32767).astype(np.int16)
    with wave.open(f"/workspace/work/samples2/{name}.wav",'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(xi.tobytes())
    print(f"{name}: {len(x)/sr:.3f}s peak {np.max(np.abs(x)):.3f} rms {np.sqrt(np.mean(x**2)):.3f}")
rng=np.random.default_rng(7)
f0_lead=261.63

# LEAD looped v2: 1.0s, attack 8ms, sustain loop from 0.05s to 1.0s (bidirectional). Sustain: fundamental + harmonics steady, slight decay to 70% then flat (loop region flat to avoid loop amplitude jump; bidirectional loop will ping-pong, amplitude discontinuity at loop point if sustain still decaying - make loop region FLAT amplitude).
dur=1.0; t=np.arange(int(sr*dur))/sr
o1=np.sin(2*np.pi*f0_lead*t)
o2=np.sin(2*np.pi*f0_lead*2*t)*0.45
o3=np.sin(2*np.pi*f0_lead*3*t)*0.22
o4=np.sin(2*np.pi*f0_lead*4*t)*0.12
o5=np.sin(2*np.pi*f0_lead*5*t)*0.06
sq=np.sign(np.sin(2*np.pi*f0_lead*t))*0.12
x=o1*0.55+o2*0.35+o3*0.18+o4*0.10+o5*0.05+sq
env=np.ones_like(t)
env[:int(0.008*sr)]=np.linspace(0,1,int(0.008*sr))
# decay from 1.0 to 0.75 over first 0.05s (attack transient), then flat 0.75 for loop region
m=t<0.05
env[m]=1.0-0.25*(t[m]/0.05)
env[~m]=0.75
# No release fade (loop sustains; release via retrigger/mute in patterns)
peak=np.max(np.abs(x*env)); x=x*env*(0.6/peak)
save("lead", x)
# loop params: loop_start 2205 (0.05s), loop_length 41895 (0.95s), flags 18. File: lead.wav

# LEAD2 looped v2 (square bright): 0.9s
dur=0.9; t=np.arange(int(sr*dur))/sr
sq=np.sign(np.sin(2*np.pi*f0_lead*t))
y=np.zeros_like(sq); a=0.55
for i in range(len(sq)):
    y[i]=a*sq[i]+(1-a)*(y[i-1] if i>0 else 0)
o1=np.sin(2*np.pi*f0_lead*t)*0.25
o3=np.sin(2*np.pi*f0_lead*3*t)*0.12
x=y*0.55+o1+o3
env=np.ones_like(t)
env[:int(0.006*sr)]=np.linspace(0,1,int(0.006*sr))
m=t<0.05; env[m]=1.0-0.2*(t[m]/0.05); env[~m]=0.8
peak=np.max(np.abs(x*env)); x=x*env*(0.6/peak)
save("lead2", x)
# loop: start 2205, length 37485 (0.85s)

# ARP brightened v2: add octave + 3rd harmonic, slightly longer decay tail for continuity (0.22s)
f0=523.25
dur=0.22; t=np.arange(int(sr*dur))/sr
tri=2*np.abs(2*((f0*t)%1)-1)-1
x=tri*0.4+np.sin(2*np.pi*f0*t)*0.35+np.sin(2*np.pi*f0*2*t)*0.25+np.sin(2*np.pi*f0*3*t)*0.10
env=np.exp(-t*16)
env[:int(0.002*sr)]*=np.linspace(0,1,int(0.002*sr))
x=x*env
peak=np.max(np.abs(x)); x=x*(0.6/peak)
save("arp", x)

# PAD v2: darker (lower alpha), less octave, 2.0s looped bidirectional (keep loop params same as v1: start 13230 len 61740)
f0=130.81
dur=2.0; t=np.arange(int(sr*dur))/sr
def saw_at(f,tt): return 2*((f*tt)%1)-1
x=saw_at(f0,t)*0.4+saw_at(f0*1.005,t)*0.4+saw_at(f0*2,t)*0.08
y=np.zeros_like(x); a=0.12
for i in range(len(x)):
    y[i]=a*x[i]+(1-a)*(y[i-1] if i>0 else 0)
env=np.ones_like(t)
env[:int(0.3*sr)]=np.linspace(0,1,int(0.3*sr))**1.5
x=y*env
peak=np.max(np.abs(x)); x=x*(0.45/peak)
save("pad", x)

# BASS v2: keep v1 design but peak 0.65 (was 0.7), slightly brighter (alpha 0.3)
f0=65.41
dur=0.45; t=np.arange(int(sr*dur))/sr
saw=2*((f0*t)%1)-1
sq=np.sign(np.sin(2*np.pi*f0*t))
x=0.5*saw+0.3*sq
y=np.zeros_like(x); a=0.3
for i in range(len(x)):
    y[i]=a*x[i]+(1-a)*(y[i-1] if i>0 else 0)
env=np.exp(-t*6)*0.7+0.3*np.exp(-t*1.5)
env[:int(0.003*sr)]*=np.linspace(0,1,int(0.003*sr))
fade=int(0.03*sr); env[-fade:]*=np.linspace(1,0,fade)
x=y*env; peak=np.max(np.abs(x)); x=x*(0.65/peak)
save("bass", x)

# BASS2 v2: peak 0.6
dur=0.35; t=np.arange(int(sr*dur))/sr
saw=2*((f0*t)%1)-1
sq=np.sign(np.sin(2*np.pi*f0*t))
x=0.35*saw+0.45*sq
y=np.zeros_like(x); a=0.4
for i in range(len(x)):
    y[i]=a*x[i]+(1-a)*(y[i-1] if i>0 else 0)
env=np.exp(-t*8)*0.75+0.25
env[:int(0.002*sr)]*=np.linspace(0,1,int(0.002*sr))
fade=int(0.02*sr); env[-fade:]*=np.linspace(1,0,fade)
x=y*env; peak=np.max(np.abs(x)); x=x*(0.6/peak)
save("bass2", x)

# Drums: keep peaks but slightly lower: kick 0.85, snare 0.8, hats 0.65, crash 0.65 (renormalize existing files? Regenerate quickly by loading and scaling)
import wave as wv
def rescale(name,target):
    with wv.open(f"/workspace/work/samples2/{name}.wav") as w:
        n=w.getnframes(); d=np.frombuffer(w.readframes(n),dtype=np.int16).astype(float)/32768
    p=np.max(np.abs(d))
    if p>0: d=d*(target/p)
    save(name,d)
rescale("kick",0.85); rescale("snare",0.8); rescale("hatc",0.65); rescale("hato",0.65); rescale("crash",0.65); rescale("riser",0.55)
print("v2 samples done")
