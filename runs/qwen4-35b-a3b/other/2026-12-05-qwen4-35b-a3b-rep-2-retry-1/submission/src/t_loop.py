import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
def mk(path,x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
n=int(rate*0.05); t=np.arange(n)/rate
mk('/tmp/clk.wav', np.sign(np.sin(2*math.pi*800*t))*0.8*np.exp(-t*60))
def build(rows=8, orders=(0,), loop_start=None):
    mcp.call('module_new', channels=2, name='lp')
    mcp.call('song_set', bpm=150, speed=6, length=len(orders))
    if loop_start is not None: mcp.call('song_set', loop_start=loop_start)
    mcp.call('sample_load', path='/tmp/clk.wav', instrument=1, sample=0)
    mcp.call('pattern_set_length', pattern=0, rows=rows)
    for i,p in enumerate(orders): mcp.call('order_set', position=i, pattern=p)
    mcp.call('pattern_set_cell', pattern=0,row=0,channel=0,note='C-5',instrument=1,volume=64)
for ls in (None, 1, 0):
    for lp in (1,2):
        build(loop_start=ls)
        try:
            r=mcp.call('module_render', path='/workspace/tmp/L.wav', rate=44100, bits=16, amp=16, loops=lp)
            a,fs,ch=W.read_wav('/workspace/tmp/L.wav')
            m=a.mean(axis=1) if a.ndim==2 else a
            o,_=W.onsets(m,fs,0.05)
            print('loop_start=%s loops=%d dur=%.3f nclick=%d onsets=%s'%(ls,lp,len(m)/fs,len(o),np.round(o[:14],3)))
        except Exception as e:
            print('loop_start=%s loops=%d ERR %s'%(ls,lp,e))
