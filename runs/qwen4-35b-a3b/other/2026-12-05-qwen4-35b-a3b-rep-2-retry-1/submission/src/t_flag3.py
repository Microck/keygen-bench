import sys, math, wave, numpy as np, os
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100; n=int(rate*0.2)
w=wave.open('/tmp/ln.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
w.writeframes((0.9*np.sin(2*math.pi*440*np.arange(n)/rate)*32767).astype('<i2').tobytes()); w.close()
def run(label, do_set, flags=None, loopsamp=False):
    mcp.call('module_new', channels=2, name='f')
    mcp.call('song_set', bpm=150, speed=6, length=1)
    mcp.call('sample_load', path='/tmp/ln.wav', instrument=1, sample=0)
    if do_set:
        mcp.call('sample_set', instrument=1, sample=0, loop_start=(0 if loopsamp else 0),
                 loop_length=(n if loopsamp else 0), flags=flags, volume=64)
    mcp.call('pattern_set_length', pattern=0, rows=8)
    mcp.call('pattern_set_cell', pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64)
    mcp.call('order_set',position=0,pattern=0)
    mcp.call('module_save', path='/workspace/tmp/fz.xm', format='xm')
    sz=os.path.getsize('/workspace/tmp/fz.xm')
    mcp.call('module_render', path='/workspace/tmp/fz.wav', amp=16)
    a,fs,ch=W.read_wav('/workspace/tmp/fz.wav'); m=a.mean(axis=1) if a.ndim==2 else a
    r1=float(np.sqrt((m[int(fs*0.05):int(fs*0.15)]**2).mean()))
    r2=float(np.sqrt((m[int(fs*0.40):int(fs*0.75)]**2).mean()))
    print('%-28s filesize=%-6d early=%.4f late=%.4f peak=%.4f'%(label,sz,r1,r2,np.abs(m).max()))
run('load only', False)
for fl in [0x10, 0x11, 0x12, 0x13, 0x14, 0x15]:
    run('set flags=0x%02x noloop'%fl, True, flags=fl, loopsamp=False)
for fl in [0x10, 0x11, 0x12, 0x13, 0x14, 0x15]:
    run('set flags=0x%02x loop'%fl, True, flags=fl, loopsamp=True)
