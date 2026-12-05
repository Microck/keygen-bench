import numpy as np, wave, pathlib, subprocess, json
sr=44100
NOTE_NAMES=["C-","C#","D-","D#","E-","F-","F#","G-","G#","A-","A#","B-"]
def midi_to_xm(midi):
    octave=midi//12 -1
    return NOTE_NAMES[midi%12]+str(octave)

instruments=[
    (1, "/tmp/lead.wav", 25200, 1, "Lead Pulse", 64, 128),
    (2, "/tmp/pad.wav", 25200, 1, "Pad Warm", 48, 96),
    (3, "/tmp/bass.wav", 100800, 1, "Bass Sub", 60, 128),
    (4, "/tmp/kick.wav", 19845, 0, "Kick", 64, 128),
    (5, "/tmp/snare.wav", 15434, 0, "Snare", 60, 128),
    (6, "/tmp/hihat.wav", 7938, 0, "HH Closed", 40, 192),
    (7, "/tmp/hihat_open.wav", 15434, 0, "HH Open", 36, 192),
    (8, "/tmp/crash.wav", 52920, 0, "Crash", 48, 128),
]

calls=[]
calls.append({"name":"module_new","arguments":{"channels":8,"name":"NEBULA KEYGEN"}})
calls.append({"name":"song_set","arguments":{"bpm":138,"speed":6}})
for idx, path, length, flags, name, vol, pan in instruments:
    calls.append({"name":"sample_load","arguments":{"path":path,"instrument":idx}})
    if flags==1:
        calls.append({"name":"sample_set","arguments":{"instrument":idx,"sample":0,"volume":vol,"panning":pan,"flags":1,"loop_start":0,"loop_length":length}})
    else:
        calls.append({"name":"sample_set","arguments":{"instrument":idx,"sample":0,"volume":vol,"panning":pan,"flags":0}})
    calls.append({"name":"instrument_set","arguments":{"instrument":idx,"name":name}})

NUM_PATTERNS=8
ROWS=64
for p in range(NUM_PATTERNS):
    calls.append({"name":"pattern_set_length","arguments":{"pattern":p,"rows":ROWS}})
for pos in range(NUM_PATTERNS):
    calls.append({"name":"order_set","arguments":{"position":pos,"pattern":pos}})
calls.append({"name":"song_set","arguments":{"length":NUM_PATTERNS,"loop_start":0}})

chord_progression=["Am","F","C","G"]
chord_bass_root={"Am":45,"F":41,"C":36,"G":43}
chord_arp={
    "Am":[57,60,64,69,64,60,57,60],
    "F":[53,57,60,65,60,57,53,57],
    "C":[60,64,67,72,67,64,60,64],
    "G":[55,59,62,67,62,59,55,59],
}
melody_bars=[[] for _ in range(32)]
melody_bars[0]=[(0,76,64),(4,79,60),(8,81,64),(12,83,60)]
melody_bars[1]=[(0,84,64),(4,81,60),(8,79,64),(12,77,58)]
melody_bars[2]=[(0,76,64),(4,74,60),(8,72,64),(12,67,58)]
melody_bars[3]=[(0,74,64),(4,71,60),(8,67,64),(12,69,60)]
melody_bars[4]=[(0,81,64),(2,83,58),(4,84,64),(8,83,60),(10,81,58),(12,79,64)]
melody_bars[5]=[(0,81,64),(4,79,60),(8,77,64),(12,76,60)]
melody_bars[6]=[(0,79,64),(4,76,60),(8,72,64),(12,74,60)]
melody_bars[7]=[(0,71,64),(4,74,64),(8,79,64),(12,78,58)]
melody_bars[8]=[(0,76,64),(4,79,64),(8,81,64),(12,84,64)]
melody_bars[9]=[(0,84,64),(4,81,60),(8,79,64),(12,77,64)]
melody_bars[10]=[(0,76,64),(2,77,58),(4,79,64),(6,81,58),(8,84,64),(12,83,58)]
melody_bars[11]=[(0,79,64),(4,76,60),(8,74,64),(12,72,58)]
melody_bars[12]=[(0,72,64),(4,72,48),(8,74,64),(12,74,48)]
melody_bars[13]=[(0,76,64),(4,76,48),(8,77,64),(12,77,48)]
melody_bars[14]=[(0,79,64),(4,79,48),(8,81,64),(12,81,48)]
melody_bars[15]=[(0,83,64),(4,81,58),(8,79,64),(12,76,60)]
melody_bars[16]=[(0,84,64),(2,83,60),(4,81,64),(6,79,60),(8,77,64),(10,76,60),(12,74,64),(14,72,60)]
melody_bars[17]=[(0,72,64),(2,74,60),(4,76,64),(6,77,60),(8,79,64),(10,81,60),(12,83,64),(14,84,64)]
melody_bars[18]=[(0,84,64),(4,81,60),(8,79,64),(12,76,60)]
melody_bars[19]=[(0,74,64),(4,71,60),(8,69,64),(12,67,58)]
melody_bars[20]=[(0,76,64),(4,79,64),(8,81,64),(12,83,60)]
melody_bars[21]=[(0,81,64),(4,79,60),(8,77,64),(12,76,60)]
melody_bars[22]=[(0,72,64),(4,74,60),(8,76,64),(12,79,60)]
melody_bars[23]=[(0,74,64),(4,71,60),(8,67,64),(12,69,62)]
melody_bars[24]=[(0,81,64),(6,83,58),(8,84,64),(14,81,60)]
melody_bars[25]=[(0,79,64),(6,77,58),(8,76,64),(14,74,60)]
melody_bars[26]=[(0,72,64),(6,74,58),(8,76,64),(14,79,60)]
melody_bars[27]=[(0,71,64),(6,74,58),(8,76,64),(14,79,60)]
melody_bars[28]=[(0,76,64),(4,79,60),(8,81,64),(12,84,64)]
melody_bars[29]=[(0,84,64),(4,81,60),(8,79,64),(12,77,60)]
melody_bars[30]=[(0,76,64),(4,74,60),(8,72,64),(12,71,58)]
melody_bars[31]=[(0,74,64),(4,71,60),(8,69,64),(12,67,58),(14,69,60)]

def get_harmony(midi):
    for interval in [3,4]:
        cand=midi-interval
        pc=cand%12
        if pc in [9,11,0,2,4,5,7,8]:
            return cand
    return midi-3

def queue_cell(p,row,ch,note,instr,vol=None,eff=None,eff_param=None):
    args={"pattern":p,"row":row,"channel":ch,"note":note,"instrument":instr}
    if vol is not None: args["volume"]=vol
    if eff is not None: args["effect"]=eff
    if eff_param is not None: args["effect_param"]=eff_param
    calls.append({"name":"pattern_set_cell","arguments":args})

for p in range(NUM_PATTERNS):
    for bar_in_pat in range(4):
        global_bar=p*4+bar_in_pat
        chord=chord_progression[bar_in_pat]
        arp_notes=chord_arp[chord]
        for i,midi in enumerate(arp_notes):
            row_in_pat=bar_in_pat*16 + i*2
            if row_in_pat>=64: continue
            xm=midi_to_xm(midi)
            vol=52 if i%2==0 else 36
            if p>=4: vol+=4
            queue_cell(p,row_in_pat,2,xm,2,vol=vol)
        # Bass
        if chord=="Am": bass_conc=[45,57,52,45]
        elif chord=="F": bass_conc=[41,53,48,41]
        elif chord=="C": bass_conc=[36,48,43,36]
        elif chord=="G": bass_conc=[43,55,50,43]
        bass_pos=[0,4,8,12]
        for pos, conc in zip(bass_pos,bass_conc):
            row_in_pat=bar_in_pat*16+pos
            tracker=conc+24
            xm=midi_to_xm(tracker)
            is_kick_row = pos in [0,8]
            vol=48 if is_kick_row else 60
            eff=None; eff_param=None
            if pos==4:
                eff=3; eff_param=0x18
            queue_cell(p,row_in_pat,3,xm,3,vol=vol,eff=eff,eff_param=eff_param)
        # Lead + harmony
        mel=melody_bars[global_bar]
        for offset,midi,vol in mel:
            row_in_pat=bar_in_pat*16+offset
            xm=midi_to_xm(midi)
            eff=None; eff_param=None
            if offset in [0,4,8,12] and vol==64:
                eff=4; eff_param=0x47
            if offset in [2,6,10,14]:
                eff=3; eff_param=0x28
            queue_cell(p,row_in_pat,0,xm,1,vol=vol,eff=eff,eff_param=eff_param)
            harm=get_harmony(midi)
            if vol>=60 and offset in [0,4,8,12]:
                queue_cell(p,row_in_pat,1,midi_to_xm(harm),1,vol=36)
            elif vol>=60 and p>=6:
                queue_cell(p,row_in_pat,1,midi_to_xm(harm),1,vol=30)

for p in range(NUM_PATTERNS):
    for bar_in_pat in range(4):
        base=bar_in_pat*16
        for pos in [0,8]:
            queue_cell(p,base+pos,4,"C-5",4,vol=64)
        for pos in [4,12]:
            queue_cell(p,base+pos,5,"C-5",5,vol=60)
        for pos in [2,6,10,14]:
            vol=42 if pos in [2,10] else 30
            queue_cell(p,base+pos,6,"C-5",6,vol=vol)
        if bar_in_pat%2==1:
            queue_cell(p,base+12,7,"C-5",7,vol=34)
        if bar_in_pat==0 and p%2==0:
            queue_cell(p,base,7,"C-5",8,vol=48)
for p in range(NUM_PATTERNS):
    base=3*16
    for r in [13,14,15]:
        queue_cell(p,base+r,5,"C-5",5,vol=44)
    queue_cell(p,base+14,4,"C-5",4,vol=60)

pathlib.Path("/tmp/batch.json").write_text(json.dumps(calls))
print(f"calls {len(calls)}")
