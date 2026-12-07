import sys, math
sys.path.insert(0,'/workspace/src')
import numpy as np
import wavtool as W
import score as SC

FS=44100
SCALE_PCS = {0:'C',1:'C#',2:'D',3:'D#',4:'E',5:'F',6:'F#',7:'G',8:'G#',9:'A',10:'A#',11:'B'}
# F# minor scale pitch classes: F# G# A B C# D E  -> 6,8,9,11,1,3,4
IN_SCALE = {6,8,9,11,1,3,4}

a, fs, ch = W.read_wav('/workspace/wav/preview.wav')
mono = a.mean(axis=1) if a.ndim==2 else a
order, P = SC.build_score()
row_sec = 2.5*SC.SPEED/SC.BPM

def analyse(t0, t1, label):
    seg = mono[int(t0*fs):int(t1*fs)]
    hits = {}
    tot = 0
    st = 0.0
    win = 0.2
    while st + win <= (t1-t0):
        s = seg[int(st*fs):int((st+win)*fs)]
        N = len(s)*8
        sp = np.abs(np.fft.rfft(s*np.hanning(len(s)), N))
        fr = np.fft.rfftfreq(N, 1/fs)
        thr = sp.max()*0.06
        for i in range(2, len(sp)-1):
            if sp[i] > thr and sp[i] > sp[i-1] and sp[i] >= sp[i+1] and fr[i] > 60:
                # parabolic
                al,be,ga = sp[i-1],sp[i],sp[i+1]
                den = al-2*be+ga
                d = 0.5*(al-ga)/den if den != 0 else 0
                f = fr[i] + d*(fr[1]-fr[0])
                midi = 69 + 12*math.log2(f/440.0)
                pc = int(round(midi)) % 12
                amp = float(sp[i]/sp.max())
                hits[pc] = hits.get(pc, 0) + amp
                tot += amp
        st += win
    inscale = sum(v for k,v in hits.items() if k in IN_SCALE)
    frac = inscale/max(tot,1e-9)
    top = sorted(hits.items(), key=lambda kv:-kv[1])[:8]
    print('%-10s in-scale energy %.1f%%   top pcs: %s' % (label, 100*frac,
          [(SCALE_PCS[k], round(v,1)) for k,v in top]))

t=0.0
secs=[]
for pos,pat in enumerate(order):
    p=P[pat]; secs.append((t, t+p.rows*row_sec)); t += p.rows*row_sec
names=['HOOK A1','HOOK A2','HOOK B1','HOOK B2','BREAK','BUILD','VERSE1','VERSE2','TENSION',
       'SOLO1','SOLO2','GROOVE','CLIM A1','CLIM A2','CLIM B1','CLIM B2','FINAL A','FINAL B','OUTRO']
for i,(t0,t1) in enumerate(secs):
    analyse(t0+0.2, t1-0.1, names[i])
