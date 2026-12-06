import sys, os, json, math
sys.path.insert(0,'/workspace/src')
import numpy as np
from fastmcp import FastMCP, text_of
import wavtool as W

RATE=44100
man=json.load(open('/workspace/wav/manifest.json'))
by_inst={e['inst']:e for e in man}

# test notes per instrument: use a written note inside the instrument's range
TESTNOTE={1:'C-4',2:'C-4',3:'C-4',4:'C-4',5:'C-4',6:'C-4',
          7:'F#3', 8:'F#3', 9:'F#5', 10:'F#5', 11:'F#5', 12:'F#4', 13:'F#5', 14:'F#3',
          15:'C-5',16:'C-4',17:'C-5'}

m=FastMCP()
m.call('module_new', channels=4, name='qa')
m.call('song_set', bpm=152, speed=6, length=1)
m.call('pattern_set_length', pattern=0, rows=64)
m.call('order_set', position=0, pattern=0)
for e in man:
    m.call('sample_load', path='/workspace/wav/'+e['wav'], instrument=e['inst'], sample=0)
    fl = 0x10 | (0x03 if e['loop_length'] else 0x00)
    m.call('sample_set', instrument=e['inst'], sample=0, name=e['name'], volume=e['volume'],
             panning=e['pan'], loop_start=e['loop_start'], loop_length=e['loop_length'], flags=fl)
    m.call('instrument_set', instrument=e['inst'], name=e['name'])

print('%-4s %-7s %-6s %8s %8s %6s %8s %8s %s'%('inst','name','note','peak','rms','crest','domHz','expHz','notes'))
for e in man:
    note=TESTNOTE[e['inst']]
    m.call('pattern_clear', pattern=0)
    m.call('pattern_set_cell', pattern=0, row=0, channel=0, note=note, instrument=e['inst'], volume=64)
    m.call('module_render', path='/workspace/tmp/qa.wav', rate=44100, bits=16, amp=16, loops=1)
    a,fs,ch=W.read_wav('/workspace/tmp/qa.wav')
    mo=a.mean(axis=1) if a.ndim==2 else a
    seg=mo[:int(fs*3.0)] if len(mo)>int(fs*3.0) else mo
    pk=float(np.abs(seg).max()); rms=float(np.sqrt((seg**2).mean()))
    crest=pk/max(rms,1e-9)
    # dominant frequency from a mid window
    st=int(fs*min(0.25, len(seg)/fs/3)); w=int(fs*0.25)
    sp=np.abs(np.fft.rfft(seg[st:st+w]*np.hanning(w))); fr=np.fft.rfftfreq(w,1/fs)
    dom=float(fr[int(np.argmax(sp[2:]))+2])
    # expected
    if e['off']:
        exp=e['fc']*2**((W.__dict__ and 0)+0)
    import synth as S
    exp = e['fc']*2**((S.note_int(note)-49)/12.0) if e['fc'] else 0.0
    # duration of audible part
    env=np.abs(mo); thr=env.max()*0.02
    idx=np.nonzero(env>thr)[0]
    dur=(idx[-1]-idx[0])/fs if len(idx) else 0
    print('%-4d %-7s %-6s %8.4f %8.4f %6.2f %8.1f %8.1f %5.2fs loop=%d'%(
        e['inst'], e['name'], note, pk, rms, crest, dom, exp, dur, e['loop_length']))
m.close()
