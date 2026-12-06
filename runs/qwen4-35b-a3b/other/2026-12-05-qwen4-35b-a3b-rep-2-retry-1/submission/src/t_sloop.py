import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
def mk(path,x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
# 0.2 s sine with attack only (no decay) -> if not looping, sound ends at 0.2s
n=int(rate*0.2); t=np.arange(n)/rate
x=0.9*np.sin(2*math.pi*440*t)
mk('/tmp/ln.wav', x)
mcp.call('module_new', channels=2, name='sl')
mcp.call('song_set', bpm=150, speed=6, length=1)
mcp.call('sample_load', path='/tmp/ln.wav', instrument=1, sample=0)
mcp.call('pattern_set_length', pattern=0, rows=8)   # 0.8 s
mcp.call('order_set',position=0,pattern=0)
for flags in [0,1,2,3,4,5,6,7,8,16,17,20,0x11,0x14,0x15]:
    try:
        mcp.call('sample_set', instrument=1, sample=0, loop_start=0, loop_length=n, flags=flags, volume=64)
        mcp.call('pattern_set_cell', pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64)
        mcp.call('module_render', path='/workspace/tmp/sl.wav', amp=16)
        a,fs,ch=W.read_wav('/workspace/tmp/sl.wav'); m=a.mean(axis=1) if a.ndim==2 else a
        r1=float(np.sqrt((m[int(fs*0.05):int(fs*0.15)]**2).mean()))
        r2=float(np.sqrt((m[int(fs*0.40):int(fs*0.75)]**2).mean()))
        print('flags=%-5d early_rms=%.4f late_rms=%.4f ratio=%.2f'%(flags,r1,r2,r2/max(r1,1e-9)))
    except Exception as e:
        print('flags',flags,'ERR',str(e)[:100])
