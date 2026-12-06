import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W

rate=44100
def mk_sine(path, freq=440.0, dur=1.0, amp=1.0):
    n=int(rate*dur); t=np.arange(n)/rate
    x=amp*np.sin(2*math.pi*freq*t)
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((x*32767).astype('<i2').tobytes()); w.close()

mk_sine('/tmp/s440.wav', 440.0, 1.0, 1.0)

for note in ['C-3','C-4','C-5','C-6']:
    for vol in [64, 32]:
        mcp.call('module_new', channels=2, name='lv')
        mcp.call('song_set', bpm=150, speed=6, length=1)
        mcp.call('sample_load', path='/tmp/s440.wav', instrument=1, sample=0)
        mcp.call('pattern_set_length', pattern=0, rows=2)
        mcp.call('pattern_set_cell', pattern=0, row=0, channel=0, note=note, instrument=1, volume=vol)
        mcp.call('order_set', position=0, pattern=0)
        mcp.call('module_render', path='/workspace/tmp/lv.wav', rate=44100, bits=16, amp=16, loops=1)
        a,fs,ch=W.read_wav('/workspace/tmp/lv.wav')
        mono=a.mean(axis=1) if a.ndim==2 else a
        seg=mono[int(fs*0.05):int(fs*0.5)]
        f,_=W.spec_freq(mono, fs, start=int(fs*0.05), dur=0.4)
        print(note, 'vol',vol, 'peak %.5f'%np.abs(seg).max(), 'rms %.5f'%np.sqrt((seg**2).mean()), 'freq %.2f'%f)
