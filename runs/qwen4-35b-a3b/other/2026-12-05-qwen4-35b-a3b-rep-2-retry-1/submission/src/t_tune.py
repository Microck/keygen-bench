import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
def mk(path,x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
# pure sine at 440 content, played at various notes -> check tuning
n=int(rate*1.0); t=np.arange(n)/rate
mk('/tmp/s440.wav', 0.9*np.sin(2*math.pi*440*t))
names=['C-4','C#4','D-4','D#4','E-4','F-4','F#4','G-4','G#4','A-4','A#4','B-4','C-5']
for nm in names:
    try:
        mcp.call('module_new', channels=2, name='tn')
        mcp.call('song_set', bpm=150, speed=6, length=1)
        mcp.call('sample_load', path='/tmp/s440.wav', instrument=1, sample=0)
        mcp.call('pattern_set_length', pattern=0, rows=2)
        mcp.call('pattern_set_cell', pattern=0,row=0,channel=0,note=nm,instrument=1,volume=64)
        mcp.call('order_set',position=0,pattern=0)
        mcp.call('module_render', path='/workspace/tmp/tn.wav', amp=16)
        a,fs,ch=W.read_wav('/workspace/tmp/tn.wav'); m=a.mean(axis=1) if a.ndim==2 else a
        seg=m[int(fs*0.05):int(fs*0.9)]
        sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)))); fr=np.fft.rfftfreq(len(seg),1/fs)
        i=int(np.argmax(sp[2:]))+2
        al,be,ga=sp[i-1],sp[i],sp[i+1]; den=al-2*be+ga
        d=0.5*(al-ga)/den if den else 0
        print('%-5s %.2f Hz'%(nm, fr[i]+d*(fr[1]-fr[0])))
    except Exception as e:
        print(nm,'ERR',e)
# test alternate spellings
for nm in ['B#3','Cb5','A#4','Ab4','H-4','C-1','B-0','C-6','B#5','D#-1']:
    try:
        r=mcp.call('pattern_set_cell', pattern=0,row=0,channel=0,note=nm,instrument=1,volume=64)
        print(nm,'->',W.text_of(r) if hasattr(W,'text_of') else mcp.text_of(r))
    except Exception as e:
        print(nm,'ERR',str(e)[:80])
