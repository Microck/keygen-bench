import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
def mk(path,x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
rate=44100
n=int(rate*0.05); t=np.arange(n)/rate
mk('/tmp/clk.wav', np.sign(np.sin(2*math.pi*800*t))*0.8*np.exp(-t*60))
def build(orders, loop_start=None, extra_cells=()):
    mcp.call('module_new', channels=2, name='lp')
    mcp.call('song_set', bpm=150, speed=6, length=len(orders))
    if loop_start is not None: mcp.call('song_set', loop_start=loop_start)
    mcp.call('sample_load', path='/tmp/clk.wav', instrument=1, sample=0)
    for p in range(4): mcp.call('pattern_set_length', pattern=p, rows=8)
    for i,p in enumerate(orders): mcp.call('order_set', position=i, pattern=p)
    cells=[dict(pattern=p,row=r,channel=0,note='C-5',instrument=1,volume=64) for p,r in extra_cells]
    for c in cells: mcp.call('pattern_set_cell', **c)
def go(label, **kw):
    build(**kw)
    for lp in (1,2):
        try:
            mcp.call('module_render', path='/workspace/tmp/L.wav', rate=44100, bits=16, amp=16, loops=lp)
            a,fs,ch=W.read_wav('/workspace/tmp/L.wav'); m=a.mean(axis=1) if a.ndim==2 else a
            o,_=W.onsets(m,fs,0.05)
            print('%-28s loops=%d dur=%.3f onsets=%s'%(label,lp,len(m)/fs,np.round(o[:20],2)))
        except Exception as e:
            print(label,'loops',lp,'ERR',e)
go('orders[0,1] no loopstart', orders=(0,1), extra_cells=[(0,0),(1,0)])
go('orders[0,1] ls=1', orders=(0,1), loop_start=1, extra_cells=[(0,0),(1,0)])
go('orders[0,1,2] ls=1', orders=(0,1,2), loop_start=1, extra_cells=[(0,0),(1,0),(2,0)])
go('orders[0,1] Bxx->1 at row0 of p1', orders=(0,1), extra_cells=[(0,0),(1,0)], )
# add Bxx
build(orders=(0,1), extra_cells=[(0,0),(1,0)])
mcp.call('pattern_set_cell', pattern=1, row=0, channel=0, note='C-5', instrument=1, volume=64, effect=0xB, effect_param=1)
for lp in (1,2):
    try:
        mcp.call('module_render', path='/workspace/tmp/L2.wav', rate=44100, bits=16, amp=16, loops=lp)
        a,fs,ch=W.read_wav('/workspace/tmp/L2.wav'); m=a.mean(axis=1) if a.ndim==2 else a
        o,_=W.onsets(m,fs,0.05)
        print('Bxx jump loops=%d dur=%.3f onsets=%s'%(lp,len(m)/fs,np.round(o[:25],2)))
    except Exception as e: print('Bxx ERR',lp,e)
