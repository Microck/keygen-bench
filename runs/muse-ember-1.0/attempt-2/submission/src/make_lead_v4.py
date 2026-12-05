import numpy as np, wave
sr=44100
def save(name,x):
    xi=(np.clip(x,-1,1)*32767).astype(np.int16)
    with wave.open(f"/workspace/work/samples2/{name}.wav",'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(xi.tobytes())
    print(name, f"peak {np.max(np.abs(x)):.2f} rms {np.sqrt(np.mean(x**2)):.3f}")
f0=261.63
# Lead v4 brighter: stronger harmonics
dur=1.0; t=np.arange(int(sr*dur))/sr
x=(np.sin(2*np.pi*f0*t)*0.5+
   np.sin(2*np.pi*f0*2*t)*0.38+
   np.sin(2*np.pi*f0*3*t)*0.25+
   np.sin(2*np.pi*f0*4*t)*0.16+
   np.sin(2*np.pi*f0*5*t)*0.09+
   np.sin(2*np.pi*f0*6*t)*0.05+
   np.sign(np.sin(2*np.pi*f0*t))*0.10)
env=np.ones_like(t)
env[:int(0.008*sr)]=np.linspace(0,1,int(0.008*sr))
m=t<0.05; env[m]=1.0-0.25*(t[m]/0.05); env[~m]=0.75
x=x*env; x=x*(0.55/np.max(np.abs(x)))
save("lead",x)
# Lead2 v4: keep but slightly brighter (more o3)
dur=0.9; t=np.arange(int(sr*dur))/sr
sq=np.sign(np.sin(2*np.pi*f0*t))
y=np.zeros_like(sq); a=0.6
for i in range(len(sq)):
    y[i]=a*sq[i]+(1-a)*(y[i-1] if i>0 else 0)
x=y*0.5+np.sin(2*np.pi*f0*t)*0.25+np.sin(2*np.pi*f0*3*t)*0.18+np.sin(2*np.pi*f0*5*t)*0.06
env=np.ones_like(t)
env[:int(0.006*sr)]=np.linspace(0,1,int(0.006*sr))
m=t<0.05; env[m]=1.0-0.2*(t[m]/0.05); env[~m]=0.8
x=x*env; x=x*(0.55/np.max(np.abs(x)))
save("lead2",x)
print("lead v4 done")
