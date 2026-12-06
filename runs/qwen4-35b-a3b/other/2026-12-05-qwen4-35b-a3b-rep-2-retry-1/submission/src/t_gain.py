import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
# build a rich sustained test tone instrument with envelope baked? plain sine ok
def mk(path, x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
t=np.arange(int(rate*1.0))/rate
mk('/tmp/sq.wav', np.sign(np.sin(2*math.pi*220*t))*0.9)   # square, peak .9

def run(note='C-4', vol=64, chan=0, amp=16, extra=None, glb=64):
    mcp.call('module_new', channels=4, name='g')
    mcp.call('song_set', bpm=150, speed=6, length=1, global_volume=glb)
    mcp.call('sample_load', path='/tmp/sq.wav', instrument=1, sample=0)
    mcp.call('pattern_set_length', pattern=0, rows=2)
    c=mcp.call('pattern_set_cell', pattern=0, row=0, channel=chan, note=note, instrument=1, volume=vol)
    if extra:
        for e in extra: mcp.call('pattern_set_cell', pattern=0, row=e['row'], channel=chan, **{k:v for k,v in e.items() if k!='row'})
    mcp.call('order_set', position=0, pattern=0)
    mcp.call('module_render', path='/workspace/tmp/g.wav', rate=44100, bits=16, amp=amp, loops=1)
    a,fs,ch=W.read_wav('/workspace/tmp/g.wav')
    mono=a.mean(axis=1) if a.ndim==2 else a
    seg=mono[int(fs*0.02):int(fs*0.9)]
    return float(np.abs(seg).max()), float(np.sqrt((seg**2).mean())), len(a)/fs

print('base amp16 v64 ch0:', run())
print('amp 1:', run(amp=1))
print('amp 32:', run(amp=32))
print('global vol 32:', run(glb=32))
print('two chans loud:', end=' ')
mcp.call('module_new', channels=4, name='g'); mcp.call('song_set', bpm=150, speed=6, length=1)
mcp.call('sample_load', path='/tmp/sq.wav', instrument=1, sample=0)
mcp.call('pattern_set_length', pattern=0, rows=2)
mcp.call('pattern_set_cell', pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64)
mcp.call('pattern_set_cell', pattern=0,row=0,channel=1,note='E-4',instrument=1,volume=64)
mcp.call('pattern_set_cell', pattern=0,row=0,channel=2,note='G-4',instrument=1,volume=64)
mcp.call('pattern_set_cell', pattern=0,row=0,channel=3,note='C-5',instrument=1,volume=64)
mcp.call('order_set',position=0,pattern=0)
mcp.call('module_render', path='/workspace/tmp/g2.wav', rate=44100, bits=16, amp=16, loops=1)
a,fs,ch=W.read_wav('/workspace/tmp/g2.wav')
seg=a[int(fs*0.02):int(fs*0.9)]
print('peakL %.4f peakR %.4f rms %.4f'%(np.abs(seg[:,0]).max(),np.abs(seg[:,1]).max(),np.sqrt((seg**2).mean())))
