import sys, json, math
sys.path.insert(0,'/workspace/src')
import numpy as np
import wavtool as W
import score as SC

path = sys.argv[1] if len(sys.argv)>1 else '/workspace/wav/preview.wav'
a, fs, ch = W.read_wav(path)
mono = a.mean(axis=1) if a.ndim==2 else a
print('dur %.2f s  peak %.3f  rms %.4f  clipped samples %d (%.4f%%)' % (
    len(mono)/fs, np.abs(mono).max(), float(np.sqrt((mono**2).mean())),
    int((np.abs(mono)>=0.999).sum()), 100.0*(np.abs(mono)>=0.999).sum()/len(mono)))

row_sec = 2.5*SC.SPEED/SC.BPM     # seconds per row
bar = 16*row_sec
order, P = SC.build_score()
# cumulative time of each order entry
t = 0.0
print('\n%-4s %-6s %8s %8s %8s %8s %8s' % ('pos','rows','dur','peak','rms','low','high'))
for pos, pat in enumerate(order):
    p = P[pat]
    n = int(p.rows*row_sec*fs)
    seg = mono[int(t*fs):int(t*fs)+n]
    if len(seg) < 1000:
        print('pos %2d pat %2d  (short)' % (pos, pat)); t += p.rows*row_sec; continue
    sp = np.abs(np.fft.rfft(seg*np.hanning(len(seg))))
    fr = np.fft.rfftfreq(len(seg), 1/fs)
    low = sp[(fr>=30)&(fr<250)].sum()/sp.sum()
    mid = sp[(fr>=250)&(fr<2500)].sum()/sp.sum()
    high = sp[(fr>=2500)].sum()/sp.sum()
    print('%-4d %-6d %8.2f %8.3f %8.4f %8.3f %8.3f  mid=%.3f' % (
        pos, p.rows, len(seg)/fs, np.abs(seg).max(), float(np.sqrt((seg**2).mean())),
        low, high, mid))
    t += p.rows*row_sec

# stereo image
if a.ndim==2:
    L,R = a[:,0], a[:,1]
    print('\nstereo: L rms %.4f R rms %.4f  corr %.3f' % (
        float(np.sqrt((L**2).mean())), float(np.sqrt((R**2).mean())),
        float(np.corrcoef(L,R)[0,1])))
# loop seam
print('\nfirst 5 ms:', np.round(mono[:220:20],4))
print('last 5 ms :', np.round(mono[-220::20],4))
# transient map: energy per 0.25 s to see rhythm
win=int(fs*0.25)
env=[float(np.sqrt((mono[i:i+win]**2).mean())) for i in range(0,len(mono)-win,win)]
print('\nrms per 0.25s (first 40):', [round(e,3) for e in env[:40]])
