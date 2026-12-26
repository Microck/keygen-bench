import sys, os, subprocess, wave, numpy as np
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from common import *
import compose

GROUPS = {
    'drums': [0,1,2,3,4],
    'bass': [5],
    'arp': [6],
    'lead': [7,13],
    'pad': [8,9,10],
    'stab': [11],
    'fx': [12],
}

patterns = compose.make_patterns()

def build_stem(name, channels):
    calls = [{'name':'module_new','arguments':{'channels':14,'name':name}}]
    calls += build_sample_calls()
    calls.append({'name':'sample_load','arguments':{'path':str(__import__('pathlib').Path(__file__).resolve().parent / 'samples' / 'lead.wav'),'instrument':compose.LEAD2_INST,'sample':0}})
    calls.append({'name':'sample_set','arguments':{'instrument':compose.LEAD2_INST,'sample':0,'name':'LEAD 2','volume':64,'panning':170,'finetune':120,'flags':0x11,'loop_start':700,'loop_length':22050}})
    calls.append({'name':'instrument_set','arguments':{'instrument':compose.LEAD2_INST,'name':'LEAD 2'}})
    calls.append({'name':'song_set','arguments':{'bpm':150,'speed':6,'length':16,'loop_start':0}})
    for i in range(16):
        calls.append({'name':'order_set','arguments':{'position':i,'pattern':i}})
        calls.append({'name':'pattern_set_length','arguments':{'pattern':i,'rows':64}})
    for i,p in enumerate(patterns):
        # filter cells
        for (row,ch),d in sorted(p.cells.items()):
            if ch in channels:
                args={'pattern':i,'row':row,'channel':ch}
                args.update(d)
                calls.append({'name':'pattern_set_cell','arguments':args})
    bpath=str(__import__('pathlib').Path(__file__).resolve().parent / f'stem_{name}.json')
    write_batch(bpath, calls)
    run_batch(bpath)
    call_tool('module_save', {'path':str(__import__('pathlib').Path(__file__).resolve().parent / f'stem_{name}.xm'),'format':'xm'})
    call_tool('module_render', {'path':str(__import__('pathlib').Path(__file__).resolve().parent / f'stem_{name}.wav'),'rate':44100,'bits':16})

for name, chans in GROUPS.items():
    print('building', name, flush=True)
    build_stem(name, chans)

print('analyzing')
patlen=int(6.4*44100)
for name in GROUPS:
    w=wave.open(str(__import__('pathlib').Path(__file__).resolve().parent / f'stem_{name}.wav'),'rb')
    a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2).astype(float)
    print(f'{name:6s} peak={np.abs(a).max():7.0f} rms={np.sqrt((a**2).mean()):7.1f}')
    # per pattern rms
    r=[np.sqrt((a[i*patlen:(i+1)*patlen]**2).mean()) for i in range(16)]
    print('   per-pattern rms:', ' '.join(f'{x:5.0f}' for x in r))
