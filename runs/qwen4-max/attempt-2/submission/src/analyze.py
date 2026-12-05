import numpy as np, wave, sys
def load(fn):
    w=wave.open(fn); d=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64)/32768
    return d.reshape(-1,w.getnchannels()), w.getframerate()
def report(fn, bpm=132, speed=6, rows=16):
    d,sr=load(fn)
    rowdur=speed/(bpm*0.4); bardur=rows*rowdur
    print("file",fn,"dur",round(len(d)/sr,2),"peak",round(float(np.abs(d).max()),4),
          "clip",(np.abs(d)>=0.999).sum())
    m=d.mean(axis=1)
    rms=np.sqrt((m**2).mean())
    print("rms",round(float(rms),4),"crest",round(float(np.abs(d).max()/rms),2))
    nb=int(len(d)/sr/bardur)
    print("bar  rmsL   rmsR   peak   (section)")
    for b in range(nb):
        seg=d[int(b*bardur*sr):int((b+1)*bardur*sr)]
        if len(seg)==0: continue
        print(f"{b:3d} {np.sqrt((seg[:,0]**2).mean()):.3f}  {np.sqrt((seg[:,1]**2).mean()):.3f}  {np.abs(seg).max():.3f}")
if __name__=='__main__':
    report(*sys.argv[1:])
