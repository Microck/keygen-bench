import sys, json, subprocess, wave, numpy as np
sys.path.insert(0,'/workspace/work')
import song

def ft2(name, args):
    r = subprocess.run(['ft2','call',name,json.dumps(args)],capture_output=True,text=True)
    return r.stdout

def render(xm, wav, amp=16):
    ft2('module_load', {"path": xm})
    ft2('module_render', {"path": wav, "rate":44100, "bits":16, "amp":amp, "loops":1})
    w = wave.open(wav); n = w.getnframes(); sr = w.getframerate()
    d = np.frombuffer(w.readframes(n), dtype='<i2').reshape(-1,2).astype(np.float64)
    return d, sr

if __name__ == '__main__':
    song.build(out='/workspace/work/full.xm', verbose=False)
    d, sr = render('/workspace/work/full.xm', '/workspace/work/full.wav')
    L = d[:,0]
    print('FULL: dur %.3f peak %.0f rms %.0f  clipped samples %d' % (len(L)/sr, np.abs(L).max(), np.sqrt(np.mean(L**2)), int(np.sum(np.abs(L)>=32766))))
    names = ['kick','snare','hat','bass','lead','arp1','arp2','crash','stab','pad','echo','spare']
    for ch in range(12):
        song.build(solo=ch, out='/workspace/work/solo%d.xm'%ch, verbose=False)
        d, sr = render('/workspace/work/solo%d.xm'%ch, '/workspace/work/solo%d.wav'%ch)
        L = d[:,0]
        print('  ch%d %-9s peak %6.0f  rms %6.0f  (rms/peak %.2f)' % (ch, names[ch], np.abs(L).max(), np.sqrt(np.mean(L**2)), np.sqrt(np.mean(L**2))/max(1,np.abs(L).max())))
