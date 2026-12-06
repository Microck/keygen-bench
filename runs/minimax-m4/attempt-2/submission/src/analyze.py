import sys, wave, numpy as np
def load(path):
    w=wave.open(path); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').reshape(-1,2).astype(np.float64)/32768.0
    return x, w.getframerate()
def db(v): return 20*np.log10(max(v,1e-9))
if __name__=='__main__':
    x,sr=load(sys.argv[1])
    row=6*2.5/140
    print('dur %.3f s  rows %.2f  peak %.3f (%.1f dB)  rms %.3f (%.1f dB)' % (len(x)/sr, len(x)/sr/row, np.abs(x).max(), db(np.abs(x).max()), np.sqrt((x**2).mean()), db(np.sqrt((x**2).mean()))))
    clip=(np.abs(x)>=0.999).sum()
    print('clipped samples', clip)
    names=['intro','a1','a2','a3','brk','b1','b2','c1','c2','out']
    np_=10
    for i in range(int(len(x)/sr/row/64)+0):
        a=int(i*64*row*sr); b=int((i+1)*64*row*sr)
        if b>len(x): break
        seg=x[a:b]
        rms=np.sqrt((seg**2).mean()); pk=np.abs(seg).max()
        # band energies
        m=seg.mean(axis=1); sp=np.abs(np.fft.rfft(m*np.hanning(len(m))))**2; fr=np.fft.rfftfreq(len(m),1/sr)
        def band(lo,hi): return 10*np.log10(sp[(fr>=lo)&(fr<hi)].sum()/sp.sum()+1e-12)
        print('%-6s rms %6.1f dB peak %6.1f dB  <120:%5.1f 120-500:%5.1f 500-2k:%5.1f 2k-6k:%5.1f 6k+:%5.1f  L/R %.2f' % (names[i%np_], db(rms), db(pk), band(20,120), band(120,500), band(500,2000), band(2000,6000), band(6000,20000), np.sqrt((seg[:,0]**2).mean())/max(1e-9,np.sqrt((seg[:,1]**2).mean()))))
