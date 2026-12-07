import sys, os, json
sys.path.insert(0,'/workspace/src')
import numpy as np
from fastmcp import FastMCP, text_of
import wavtool as W
import score as SC
import build_tune as BT

MAN=json.load(open('/workspace/wav/manifest.json'))
order, P = SC.build_score()
m=FastMCP()
nch=max(SC.CH.values())+1
m.call('module_new', channels=nch, name='qa')
m.call('song_set', bpm=SC.BPM, speed=SC.SPEED, length=len(order))
for e in MAN:
    m.call('sample_load', path='/workspace/wav/'+e['wav'], instrument=e['inst'], sample=0)
    m.call('sample_set', instrument=e['inst'], sample=0, name=e['name'][:22], volume=64,
             panning=BT.PAN.get(e['inst'],128), flags=0x10)
    m.call('instrument_set', instrument=e['inst'], name=e['name'][:22])
for inst,(src,nm_) in BT.DUPES.items():
    m.call('sample_load', path='/workspace/wav/'+BT.BY_INST[src]['wav'], instrument=inst, sample=0)
    m.call('sample_set', instrument=inst, sample=0, name=nm_, volume=64, panning=BT.PAN.get(inst,128), flags=0x10)
    m.call('instrument_set', instrument=inst, name=nm_)
for pi in sorted(P):
    m.call('pattern_set_length', pattern=pi, rows=P[pi].rows)
for i,pat in enumerate(order):
    m.call('order_set', position=i, pattern=pat)

print('%-3s %-7s %8s %8s %7s %8s %8s'%('ch','name','peak','rms','crest','specCTR','notes'))
for ch in sorted(SC.CH.values()):
    name=[k for k,v in SC.CH.items() if v==ch][0]
    for pi in sorted(P):
        m.call('pattern_clear', pattern=pi)
    n=0
    for pi in sorted(P):
        for ev in P[pi].ev:
            if ev['ch']!=ch or ev['note'] is None: continue
            vol=max(17,min(64,int(round(ev['vol']*BT.LEVEL))))
            m.call('pattern_set_cell', pattern=pi, row=ev['row'], channel=ch,
                    instrument=ev['inst'], note=ev['note'], volume=vol)
            n+=1
    m.call('module_render', path='/workspace/tmp/ch.wav', rate=44100, bits=16, amp=16, loops=1)
    a,fs,c=W.read_wav('/workspace/tmp/ch.wav'); mo=a.mean(axis=1) if a.ndim==2 else a
    pk=float(np.abs(mo).max()); rms=float(np.sqrt((mo**2).mean()))
    # spectral centroid over active part
    act=np.abs(mo)>pk*0.05
    idx=np.nonzero(act)[0]
    seg=mo[max(idx[0]-100,0):min(idx[-1]+2000,len(mo))] if len(idx) else mo[:fs]
    sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)))); fr=np.fft.rfftfreq(len(seg),1/fs)
    ctr=float((fr*sp).sum()/max(sp.sum(),1e-9))
    print('%-3d %-7s %8.4f %8.4f %7.2f %8.0f %8d'%(ch,name,pk,rms,pk/max(rms,1e-9),ctr,n))
m.close()
