import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
def mk(path,x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
# sustained sawtooth-ish rich tone at 220 Hz with fast attack, loopable
n=int(rate*0.5); t=np.arange(n)/rate
x=sum(np.sin(2*math.pi*220*k*t)/(k) for k in range(1,8))
x=x/np.max(np.abs(x))*0.9
env=np.ones(n); a=int(rate*0.003); env[:a]=np.linspace(0,1,a); x*=env
mk('/tmp/saw.wav', x)

def build(cells, rows=4, pat_len=None, orders=(0,), **song):
    mcp.call('module_new', channels=4, name='fx')
    mcp.call('song_set', bpm=song.get('bpm',150), speed=song.get('speed',6), length=len(orders))
    mcp.call('sample_load', path='/tmp/saw.wav', instrument=1, sample=0)
    mcp.call('pattern_set_length', pattern=0, rows=rows)
    for i,p in enumerate(orders): mcp.call('order_set', position=i, pattern=p)
    for c in cells:
        args=dict(pattern=c.get('pattern',0)); args.update(c)
        mcp.call('pattern_set_cell', **args)

def analyze(path, label):
    a,fs,ch=W.read_wav(path); mono=a.mean(axis=1) if a.ndim==2 else a
    # instantaneous freq via zero crossings in windows
    out=[]
    for st in np.arange(0.0, len(mono)/fs-0.02, 0.02):
        seg=mono[int(st*fs):int((st+0.02)*fs)]
        zc=np.where(np.diff(np.signbit(seg)))[0]
        f=len(zc)/0.02/2 if len(zc)>2 else 0
        out.append(round(float(f),1))
    print(label, 'freq track:', out[:25])
    return a, fs

# --- arpeggio 037
build([dict(pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0,effect_param=0x37)], rows=4)
mcp.call('module_render', path='/workspace/tmp/fx_arp.wav', rate=44100, bits=16, amp=16, loops=1)
analyze('/workspace/tmp/fx_arp.wav','arp 037 ')
# --- vibrato 4xx (rate 0x40 depth 0x10?)
build([dict(pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64,effect=4,effect_param=0x41)], rows=4)
mcp.call('module_render', path='/workspace/tmp/fx_vib.wav', rate=44100, bits=16, amp=16, loops=1)
analyze('/workspace/tmp/fx_vib.wav','vib 441 ')
# --- retrig E9x: E command with param 0x93 -> retrig every 3 ticks, vol? use R multi retrig? 
build([dict(pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xE,effect_param=0x93)], rows=8)
mcp.call('module_render', path='/workspace/tmp/fx_retrig.wav', rate=44100, bits=16, amp=16, loops=1)
a,fs=W.read_wav('/workspace/tmp/fx_retrig.wav')[0::2][0],44100
print('retrig env:', [round(float(np.abs(a[int(i*0.005):int((i+1)*0.005)]).max()),3) for i in range(40)])
# --- tremor Txx
build([dict(pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0x14,effect_param=0x43)], rows=8)
mcp.call('module_render', path='/workspace/tmp/fx_trem.wav', rate=44100, bits=16, amp=16, loops=1)
a,fs,_=W.read_wav('/workspace/tmp/fx_trem.wav')
print('tremor(T=0x14 cmd? env:', [round(float(np.abs(a.mean(axis=1)[int(i*0.01):int((i+1)*0.01)]).max()),3) for i in range(20)])
# --- note delay Edx
build([dict(pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xE,effect_param=0xD3)], rows=8)
mcp.call('module_render', path='/workspace/tmp/fx_ndelay.wav', rate=44100, bits=16, amp=16, loops=1)
a,fs,_=W.read_wav('/workspace/tmp/fx_ndelay.wav')
o,sm=W.onsets(a,fs,0.02); print('note delay onsets', o)
# --- pattern break / loop behaviour
build([dict(pattern=0,row=0,channel=0,note='C-4',instrument=1,volume=64)], rows=8, orders=(0,1,0))
mcp.call('song_set', loop_start=1)
mcp.call('module_render', path='/workspace/tmp/fx_loop.wav', rate=44100, bits=16, amp=16, loops=1)
a,fs,_=W.read_wav('/workspace/tmp/fx_loop.wav'); print('loop_start=1 orders 3x rows8 dur %.3f'%(len(a)/fs))
mcp.call('module_render', path='/workspace/tmp/fx_loop2.wav', rate=44100, bits=16, amp=16, loops=0)
a,fs,_=W.read_wav('/workspace/tmp/fx_loop2.wav'); print('loops=0 dur %.3f'%(len(a)/fs))
