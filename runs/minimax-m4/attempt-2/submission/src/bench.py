import sys, struct, json, subprocess, wave
sys.path.insert(0,'/workspace/src')
import numpy as np, xm

def render(path_xm, wav='/workspace/build/t/bench.wav', loops=1, rate=44100):
    calls=[{"name":"module_load","arguments":{"path":path_xm}},
           {"name":"module_info","arguments":{}},
           {"name":"module_render","arguments":{"path":wav,"rate":rate,"bits":16,"amp":32,"loops":loops}}]
    json.dump(calls,open('/workspace/build/t/calls.json','w'))
    p=subprocess.run(['ft2','batch','/workspace/build/t/calls.json'],capture_output=True,text=True)
    lines=p.stdout.strip().split('\n')
    info=json.loads(json.loads(lines[1])['content'][0]['text'])
    w=wave.open(wav); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').reshape(-1,2).astype(float)
    return info, x

def zc_freq(seg, sr=44100):
    seg=np.asarray(seg)
    if np.abs(seg).max() < 1e-6: return 0.0
    s=np.sign(seg); idx=np.nonzero(np.diff(s)!=0)[0]
    if len(idx)<2: return 0.0
    # linear interp
    t=[]
    for i in idx:
        a,b=seg[i],seg[i+1]
        t.append(i + a/(a-b))
    t=np.array(t)
    return 0.5*(len(t)-1)/((t[-1]-t[0])/sr)

def row_track(x, row_dur, rows, sr=44100, ch=0):
    out=[]
    for r in range(rows):
        a=int(r*row_dur*sr); b=int((r+1)*row_dur*sr)
        seg=x[a:b,ch]
        out.append((round(zc_freq(seg,sr),1), int(np.abs(seg).max())))
    return out
