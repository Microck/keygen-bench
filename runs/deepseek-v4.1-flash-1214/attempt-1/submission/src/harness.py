import sys, struct, numpy as np, subprocess, wave, json
sys.path.insert(0,'/workspace/work')
import xmwrite as X

def build(path, samples, cells, rows=64, bpm=160, speed=6, order=None, npat=1):
    m = X.Module('t', channels=8, bpm=bpm, speed=speed, linear=True)
    m.order = order or list(range(npat))
    pats = [m.new_pattern(rows) for _ in range(npat)]
    for (pat, r, c, n, i, v, fx, pm) in cells:
        pats[pat].set(r, c, note=n, instr=i, vol=v, fx=fx, param=pm)
    m.instruments=[X.Instrument('I%d'%k,[s]) for k,s in enumerate(samples)]
    open(path,'wb').write(m.to_bytes())

def render(xm, wav, amp=16, loops=1, rate=44100, bits=16):
    subprocess.run(['ft2','call','module_load',json.dumps({"path":xm})],capture_output=True,text=True)
    subprocess.run(['ft2','call','module_render',json.dumps({"path":wav,"rate":rate,"bits":bits,"amp":amp,"loops":loops})],capture_output=True,text=True)
    w=wave.open(wav); n=w.getnframes(); sr=w.getframerate()
    d=np.frombuffer(w.readframes(n),dtype='<i2').reshape(-1,2).astype(float)
    return d, sr

def freq(seg, sr):
    seg = seg - seg.mean()
    if np.abs(seg).max() < 1: return 0.0
    sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)),1<<18)); fr=np.fft.rfftfreq(1<<18,1/sr)
    k=np.argmax(sp)
    a,b,c=sp[k-1],sp[k],sp[k+1]
    dk=0.5*(a-c)/(a-2*b+c) if (a-2*b+c)!=0 else 0
    return float((k+dk)*sr/(1<<18))
