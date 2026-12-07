import sys, math, wave, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp, wavtool as W
rate=44100
def mk(path,x):
    w=wave.open(path,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes()); w.close()
n=int(rate*0.5); t=np.arange(n)/rate
x=sum(np.sin(2*math.pi*220*k*t)/(k) for k in range(1,8)); x=x/np.max(np.abs(x))*0.9
a_=int(rate*0.002); env=np.ones(n); env[:a_]=np.linspace(0,1,a_); x*=env
mk('/tmp/saw.wav', x)

def build(cells, rows=4, orders=(0,), bpm=150, speed=6):
    mcp.call('module_new', channels=4, name='fx')
    mcp.call('song_set', bpm=bpm, speed=speed, length=len(orders))
    mcp.call('sample_load', path='/tmp/saw.wav', instrument=1, sample=0)
    mcp.call('pattern_set_length', pattern=0, rows=rows)
    for i,p in enumerate(orders): mcp.call('order_set', position=i, pattern=p)
    for c in cells:
        args=dict(pattern=c.get('pattern',0)); args.update(c)
        mcp.call('pattern_set_cell', **args)

def render(path, amp=16, loops=1):
    try:
        r=mcp.call('module_render', path=path, rate=44100, bits=16, amp=amp, loops=loops)
        return W.text_of(r)
    except Exception as e:
        return 'ERR %s'%e

def load(path):
    a,fs,ch=W.read_wav(path)
    return (a.mean(axis=1) if a.ndim==2 else a), fs

def spec_peak(m, fs, st, win):
    seg=m[int(st*fs):int((st+win)*fs)]
    if len(seg)<32: return None
    sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg))))
    fr=np.fft.rfftfreq(len(seg),1/fs)
    i=int(np.argmax(sp[2:]))+2
    alpha,beta,gamma=sp[i-1],sp[i],sp[i+1]
    den=alpha-2*beta+gamma
    d=0.5*(alpha-gamma)/den if den!=0 else 0
    return float(fr[i]+d*(fr[1]-fr[0]))

def report(label, cells, rows=4, win=0.025, nwin=None, mode='freq'):
    build(cells, rows=rows)
    p='/workspace/tmp/r.wav'
    info=render(p)
    try:
        m,fs=load(p)
    except Exception as e:
        print(label,'LOAD FAIL',info,e); return
    dur=len(m)/fs
    print('%s dur=%.3f %s'%(label,dur,info))
    nw=nwin or min(int(dur/win), 30)
    vals=[]
    for k in range(nw):
        st=k*win
        v = spec_peak(m,fs,st,win) if mode=='freq' else float(np.abs(m[int(st*fs):int((st+win)*fs)]).max())
        vals.append(round(v,1) if v is not None else None)
    print('   ', vals)

report('ARP 037', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0,effect_param=0x37)], win=0.025, nwin=12)
report('NOFX     ', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64)], win=0.025, nwin=6)
report('VIB 444  ', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=4,effect_param=0x44)], win=0.025, nwin=12)
report('RETRIG E93', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xE,effect_param=0x93)], rows=8, mode='env', win=0.004, nwin=50)
report('TREMOR T43', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0x14,effect_param=0x43)], rows=8, mode='env', win=0.008, nwin=25)
report('NDLAY Ed4', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xE,effect_param=0xD4)], rows=8, mode='env', win=0.02, nwin=20)
report('VOLSLD Af0', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xA,effect_param=0xF0)], rows=8, mode='env', win=0.02, nwin=20)
report('PANSLD P80', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0x8,effect_param=0x00)], win=0.05, nwin=4)
report('TEMPO F5F', [dict(row=0,channel=0,note='C-4',instrument=1,volume=64,effect=0xF,effect_param=0xF*16+0xF)], rows=8, mode='env', win=0.02, nwin=20)
