import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
n=int(rate*0.2); t=np.arange(n)/rate
w=wave.open('/tmp/ln.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
w.writeframes((0.9*np.sin(2*math.pi*440*t)*32767).astype('<i2').tobytes()); w.close()
for flags in [0,1,2,3,0x10,0x11,0x12,0x13,0x04,0x08,0x20]:
    mcp.call('module_new', channels=2, name='f%d'%flags)
    mcp.call('song_set', bpm=150, speed=6, length=1)
    mcp.call('sample_load', path='/tmp/ln.wav', instrument=1, sample=0)
    mcp.call('sample_set', instrument=1, sample=0, loop_start=0, loop_length=n, flags=flags, volume=64)
    mcp.call('pattern_set_length', pattern=0, rows=8)
    mcp.call('pattern_set_cell', pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64)
    mcp.call('order_set',position=0,pattern=0)
    mcp.call('module_render', path='/workspace/tmp/f2.wav', amp=16)
    a,fs,ch=W.read_wav('/workspace/tmp/f2.wav'); m=a.mean(axis=1) if a.ndim==2 else a
    r1=float(np.sqrt((m[int(fs*0.05):int(fs*0.15)]**2).mean()))
    r2=float(np.sqrt((m[int(fs*0.40):int(fs*0.75)]**2).mean()))
    print('flags=%-5d (0x%02x) rms_early=%.4f rms_late=%.4f peak=%.4f'%(flags,flags,r1,r2,np.abs(m).max()))
