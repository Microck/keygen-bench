import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
def mk(path,x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
n=int(rate*0.5); t=np.arange(n)/rate
x=sum(np.sin(2*math.pi*220*k*t)/(k) for k in range(1,8)); x=x/np.max(np.abs(x))*0.9
a_=int(rate*0.003); env=np.ones(n); env[:a_]=np.linspace(0,1,a_); x*=env
mk('/tmp/saw.wav', x)

def build(cells, rows=4, orders=(0,), bpm=150, speed=6, patlen=None):
    mcp.call('module_new', channels=4, name='fx')
    mcp.call('song_set', bpm=bpm, speed=speed, length=len(orders))
    mcp.call('sample_load', path='/tmp/saw.wav', instrument=1, sample=0)
    if patlen:
        for p,l in patlen.items(): mcp.call('pattern_set_length', pattern=p, rows=l)
    else:
        mcp.call('pattern_set_length', pattern=0, rows=rows)
    for i,p in enumerate(orders): mcp.call('order_set', position=i, pattern=p)
    for c in cells:
        args=dict(pattern=c.get('pattern',0)); args.update(c)
        mcp.call('pattern_set_cell', **args)

def mono_of(path):
    a,fs,ch=W.read_wav(path)
    return (a.mean(axis=1) if a.ndim==2 else a), fs

def peaks(path, win=0.03, ntop=3, tmax=0.6):
    m,fs=mono_of(path); out=[]
    for st in np.arange(0, min(tmax, len(m)/fs-win), win):
        seg=m[int(st*fs):int((st+win)*fs)]
        if len(seg)<64: break
        sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg))))
        fr=np.fft.rfftfreq(len(seg),1/fs)
        idx=[i for i in range(1,len(sp)-1) if sp[i]>sp[i-1] and sp[i]>=sp[i+1]]
        idx.sort(key=lambda i:-sp[i])
        ps=[]
        for i in idx[:ntop*3]:
            f=fr[i]
            if f<40: continue
            ps.append(round(float(f),1))
            if len(ps)>=ntop: break
        out.append(ps)
    return out

build([dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0,effect_param=0x37)])
mcp.call('module_render', path='/workspace/tmp/x1.wav', amp=16)
print('ARP 037:', peaks('/workspace/tmp/x1.wav'))

build([dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=4,effect_param=0x44)])
mcp.call('module_render', path='/workspace/tmp/x2.wav', amp=16)
print('VIB 444:', peaks('/workspace/tmp/x2.wav'))

build([dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xE,effect_param=0x93)], rows=8)
mcp.call('module_render', path='/workspace/tmp/x3.wav', amp=16)
m,fs=mono_of('/workspace/tmp/x3.wav')
print('RETRIG E93 env:', [round(float(np.abs(m[int(i*0.004):int((i+1)*0.004)]).max()),2) for i in range(45)])

build([dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0x14,effect_param=0x43)], rows=8)
mcp.call('module_render', path='/workspace/tmp/x4.wav', amp=16)
m,fs=mono_of('/workspace/tmp/x4.wav')
print('TREMOR T43 env:', [round(float(np.abs(m[int(i*0.008):int((i+1)*0.008)]).max()),2) for i in range(25)])

build([dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xE,effect_param=0xD4)], rows=8)
mcp.call('module_render', path='/workspace/tmp/x5.wav', amp=16)
m,fs=mono_of('/workspace/tmp/x5.wav')
o,sm=W.onsets(m,fs,0.02); print('NOTE DELAY Ed4 onsets', np.round(o,3))

build([dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xA,effect_param=0xF0)], rows=8)
mcp.call('module_render', path='/workspace/tmp/x6.wav', amp=16)
m,fs=mono_of('/workspace/tmp/x6.wav')
print('VOLSLIDE Af0 env:', [round(float(np.abs(m[int(i*0.01):int((i+1)*0.01)]).max()),2) for i in range(20)])

# loop behaviour
build([dict(row=0,channel=0,note='C-4',instrument=1,volume=64)], rows=8, orders=(0,1,0))
mcp.call('song_set', loop_start=1)
for lp in (1,2,0):
    mcp.call('module_render', path='/workspace/tmp/xL%d.wav'%lp, amp=16, loops=lp)
    m,fs=mono_of('/workspace/tmp/xL%d.wav'%lp); print('loops=%d dur %.3f'%(lp,len(m)/fs))
mcp.call('song_set', loop_start=0)
for lp in (1,2):
    mcp.call('module_render', path='/workspace/tmp/xM%d.wav'%lp, amp=16, loops=lp)
    m,fs=mono_of('/workspace/tmp/xM%d.wav'%lp); print('loop_start=0 loops=%d dur %.3f'%(lp,len(m)/fs))
