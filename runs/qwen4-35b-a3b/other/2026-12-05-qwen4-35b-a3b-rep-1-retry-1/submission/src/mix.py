import sys,json
sys.path.insert(0,'/workspace/proj')
from fk import ft
import numpy as np, wave
VOL=dict(kick=50,snare=48,hatc=42,hato=40,crash=38,riser=42,impact=52,stab=44,
         bass=50,bassl=48,arp1=42,arp2=38,lead=50,harm=40,padL=32,padR=32)
IN=dict(lead=1,harm=2,arp1=3,arp2=4,bass=5,bassl=6,padL=7,padR=8,kick=9,snare=10,hatc=11,hato=12,crash=13,riser=14,impact=15,stab=16)
def apply(vols=None):
    v=vols or VOL
    calls=[{"name":"sample_set","arguments":{"instrument":i,"sample":0,"volume":vol}} for k,i in IN.items() for vol in [v[k]]]
    ft(calls)
def stats(path='/tmp/qc/mix.wav'):
    ft({"name":"module_render","arguments":{"path":path,"rate":44100,"bits":16}})
    w=wave.open(path); sr=w.getframerate(); n=w.getnframes()
    raw=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)/32768
    d=raw.reshape(-1,w.getnchannels())
    m=d.mean(1)
    clip=int((np.abs(d)>=0.999).sum())
    pk=float(np.abs(d).max())
    rms=float(np.sqrt((m**2).mean()))
    # l/r balance
    lr=float(np.abs(d[:,0]).mean()/(np.abs(d[:,1]).mean()+1e-9)) if d.shape[1]>1 else 1
    print(f"peak={pk:.3f} rms={rms:.3f} clips={clip} L/R={lr:.3f} dur={len(m)/sr:.1f}")
    return pk,rms,clip
if __name__=='__main__':
    apply()
    stats('/workspace/proj/mix.wav')
