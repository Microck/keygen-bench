import sys, json, math
sys.path.insert(0,'/workspace/src')
import numpy as np
import wavtool as W
import score as SC

path = sys.argv[1] if len(sys.argv)>1 else '/workspace/wav/preview.wav'
a, fs, ch = W.read_wav(path)
mono = a.mean(axis=1) if a.ndim==2 else a
row_sec = 2.5*SC.SPEED/SC.BPM
order, P = SC.build_score()
SECTIONS = ['HOOK A1','HOOK A2','HOOK B1','HOOK B2','BREAK','BUILD','VERSE1','VERSE2',
            'TENSION','SOLO1','SOLO2','GROOVE','CLIM A1','CLIM A2','CLIM B1','CLIM B2',
            'FINAL A','FINAL B','OUTRO']
bands = [(30,90),(90,250),(250,1000),(1000,4000),(4000,10000),(10000,20000)]
print('%-8s %s' % ('section', ' '.join('%9s'%('%d-%d'%b) for b in bands)))
t=0.0
for pos,pat in enumerate(order):
    p=P[pat]; n=int(p.rows*row_sec*fs)
    seg=mono[int(t*fs):int(t*fs)+n]
    sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg))))**2
    fr=np.fft.rfftfreq(len(seg),1/fs)
    vals=[]
    for lo,hi in bands:
        e=sp[(fr>=lo)&(fr<hi)].sum()
        vals.append(10*math.log10(e+1e-12))
    print('%-8s %s' % (SECTIONS[pos], ' '.join('%9.1f'%v for v in vals)))
    t += p.rows*row_sec

# beat alignment: low band energy envelope
low = np.abs(np.fft.rfft(mono))  # not used
# use a simple bandpass via FFT on short windows
win=int(fs*0.05)
env=[]
for i in range(0, len(mono)-win, win):
    seg=mono[i:i+win]*np.hanning(win)
    sp=np.abs(np.fft.rfft(seg)); fr=np.fft.rfftfreq(win,1/fs)
    env.append(float(sp[(fr>=35)&(fr<95)].sum()))
env=np.array(env)
beat=60.0/SC.BPM
# find peaks
peaks=[]
for i in range(1,len(env)-1):
    if env[i]>env[i-1] and env[i]>=env[i+1] and env[i]>env.mean()*1.3:
        peaks.append(i*win/fs)
print('\nlow-band transient count %d, first 24 times: %s' % (len(peaks), [round(x,3) for x in peaks[:24]]))
print('expected beat grid (first 12): %s' % [round(i*beat,3) for i in range(12)])
d=[round(peaks[i+1]-peaks[i],3) for i in range(min(20,len(peaks)-1))]
print('gaps:', d)
print('\nDC offset %.6f' % mono.mean())
print('crest factor %.2f' % (np.abs(mono).max()/np.sqrt((mono**2).mean())))
