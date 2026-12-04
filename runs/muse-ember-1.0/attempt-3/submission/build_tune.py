import subprocess, json, wave
def call(name,args):
    r=subprocess.run(["ft2","call",name,json.dumps(args)],capture_output=True,text=True)
    out=r.stdout.strip()
    if '"isError": true' in out or r.returncode!=0:
        print("ERROR",name,args,out,r.stderr); raise SystemExit(1)
    return out
def n(name):
    letter=name[0].upper(); idx={"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}[letter]
    rest=name[1:]; acc=0
    while rest and rest[0] in "#b":
        acc+=1 if rest[0]=="#" else -1; rest=rest[1:]
    return 12*(int(rest)+1)+idx+acc-11
with open("/workspace/work/samplesF/info.json") as f: INFO=json.load(f)
FINETUNE=102
# Instruments with stereo pans and balanced vols (sample vol 0..64, 64=full)
# Lead L pan 88, Lead R (harmony) pan 168, Pad L 64, Pad C 128, Pad R 192, Arp L 80, Arp R 176, Hats R 168, etc.
INSTR=[
 (1,"LEAD","lead.wav",32,80,1),
 (2,"LEAD_R","lead.wav",26,176,1),
 (3,"BASS","bass.wav",30,128,1),
 (4,"PAD_L","pad.wav",22,56,1),
 (5,"PAD_C","pad.wav",20,128,1),
 (6,"PAD_R","pad.wav",22,200,1),
 (7,"ARP_L","arp.wav",28,72,0),
 (8,"KICK","kick.wav",34,128,0),
 (9,"SNARE","snare.wav",34,128,0),
 (10,"CLAP","clap.wav",28,128,0),
 (11,"HATC","hatc.wav",28,176,0),
 (12,"HATO","hato.wav",24,176,0),
 (13,"CRASH","crash.wav",32,128,0),
 (14,"RISER","riser.wav",32,128,0),
 (15,"SUB","sub.wav",26,128,1),
 (16,"STAB","stab.wav",28,128,0),
 (17,"ARP_R","arp.wav",24,184,0),
]
NCH=16
CH_LEAD,CH_HARM,CH_BASS,CH_PAD1,CH_PAD2,CH_PAD3,CH_ARP,CH_KICK,CH_SNARE,CH_HATC,CH_HATX,CH_SUB,CH_STAB,CH_CLAP,CH_ARPR,CH_LEAD2 = range(16)
# CH_LEAD2 (15) will be used as second lead voice for unison/octave in climax (lead one octave up, quiet) - or echo? Use for lead octave doubling in pat7.
BPM=142; SPEED=6; ROWS=64; NPAT=8
BARS=[("A2",["A3","E4","C5"],["A4","C5","E5","A5"]),("A2",["A3","E4","C5"],["A4","C5","E5","A5"]),("F2",["F3","C4","A4"],["F4","A4","C5","F5"]),("G2",["G3","D4","B4"],["G4","B4","D5","G5"]),("A2",["A3","E4","C5"],["A4","C5","E5","A5"]),("A2",["A3","E4","C5"],["A4","C5","E5","A5"]),("F2",["F3","C4","A4"],["F4","A4","C5","F5"]),("E2",["E3","B3","G#4"],["E4","G#4","B4","E5"])]
# Improved lead: add chromatic passing, syncopation (notes at row 3, 11 etc), longer held notes with vibrato-like retriggers
LEAD_BARS=[
 [(0,"A4",2),(2,"C5",2),(4,"E5",2),(6,"A5",4),(10,"G5",2),(12,"E5",2),(14,"D5",1),(15,"D#5",1)],
 [(0,"E5",2),(2,"C5",2),(4,"A4",2),(6,"C5",4),(10,"D5",2),(12,"E5",2),(14,"G5",2)],
 [(0,"F5",2),(2,"A5",2),(4,"C6",4),(8,"A5",2),(10,"G5",2),(12,"F5",2),(14,"E5",1),(15,"F5",1)],
 [(0,"G5",2),(2,"B5",2),(4,"D6",4),(8,"B5",2),(10,"A5",2),(12,"G5",2),(14,"F#5",2)],
 [(0,"A5",2),(3,"G5",1),(4,"E5",2),(6,"A4",4),(10,"C5",2),(12,"E5",2),(14,"A5",2)],
 [(0,"C5",1),(1,"D5",1),(2,"E5",1),(3,"G5",1),(4,"A5",4),(8,"G5",2),(10,"E5",2),(12,"D5",2),(14,"E5",2)],
 [(0,"A5",2),(2,"F5",2),(4,"C5",2),(6,"A5",4),(10,"G5",2),(12,"F5",2),(14,"E5",1),(15,"D5",1)],
 [(0,"G#5",2),(2,"B5",2),(4,"E6",4),(8,"D6",2),(10,"C#6",2),(12,"B5",2),(14,"A5",2)],
]
call("module_new",{"channels":NCH,"name":"TUNED KEY"})
call("song_set",{"name":"TUNED KEY","bpm":BPM,"speed":SPEED,"length":NPAT,"loop_start":0,"channels":NCH})
for (iid,name,file,vol,pan,loopflag) in INSTR:
    call("instrument_set",{"instrument":iid,"name":name})
    path=f"/workspace/work/samplesF/{file}"
    call("sample_load",{"path":path,"instrument":iid,"sample":0})
    L,ls,ll=INFO[file[:-4]]
    ft=FINETUNE if loopflag or file in ("arp.wav","stab.wav") else 0
    # Drums: finetune irrelevant (noise), keep 0 to avoid pitch shift of kick tone? Kick pitch sweep is internal to sample, finetune would shift it - keep drums at 0, they are unpitched.
    if file in ("kick.wav","snare.wav","clap.wav","hatc.wav","hato.wav","crash.wav","riser.wav"):
        ft=0
    if loopflag:
        call("sample_set",{"instrument":iid,"sample":0,"name":name,"volume":vol,"panning":pan,"finetune":ft,"relative_note":40,"loop_start":ls,"loop_length":ll,"flags":1})
    else:
        call("sample_set",{"instrument":iid,"sample":0,"name":name,"volume":vol,"panning":pan,"finetune":ft,"relative_note":40,"loop_start":0,"loop_length":0,"flags":0})
for p in range(NPAT): call("pattern_set_length",{"pattern":p,"rows":ROWS})
def set_cell(pat,row,ch,note,instr,vol=None):
    args={"pattern":pat,"row":row,"channel":ch,"note":note,"instrument":instr}
    if vol is not None and vol<64: args["effect"]=12; args["effect_param"]=int(vol)
    call("pattern_set_cell",args)
def off(pat,row,ch):
    if row<64: call("pattern_set_cell",{"pattern":pat,"row":row,"channel":ch,"note":97,"instrument":0})

for pat in range(NPAT):
    sec=pat; bar_offset=0 if pat%2==0 else 4
    is_intro=(sec==0); is_break=(sec==2); is_build=(sec==3)
    for b in range(4):
        bar_idx=bar_offset+b; bar_row=b*16; root,pad_notes,arp_notes=BARS[bar_idx]
        # PAD volumes per section for dynamics
        if is_intro: pad_vol=22
        elif is_break: pad_vol=28
        elif sec in (1,4,5,7): pad_vol=18
        else: pad_vol=22
        pad_off=12 if sec in (1,4,5,7) else 15
        for ch,pn,pi in zip([CH_PAD1,CH_PAD2,CH_PAD3],pad_notes,[4,5,6]):
            set_cell(pat,bar_row,ch,pn,pi,vol=pad_vol); off(pat,bar_row+pad_off,ch)
        rm=n(root)
        if is_intro or is_break: bass_offs=[(0,0),(4,0),(8,0),(12,0)]
        else: bass_offs=[(0,0),(2,0),(4,12),(6,0),(8,0),(10,12),(12,7),(14,12)]
        for (r,o) in bass_offs:
            v=24 if is_break else (28 if is_intro else None)
            set_cell(pat,bar_row+r,CH_BASS,rm+o,3,vol=v)
        off(pat,bar_row+15,CH_BASS)
        if sec in (1,3,4,5,6,7):
            set_cell(pat,bar_row,CH_SUB,rm-12,15,vol=24); off(pat,bar_row+8,CH_SUB)
            set_cell(pat,bar_row+8,CH_SUB,rm-12,15,vol=22); off(pat,bar_row+15,CH_SUB)
        lead=LEAD_BARS[bar_idx]
        if is_break: lead_use=[(r,note,d) for (r,note,d) in lead if r in (0,6)]
        elif is_intro: lead_use=[(r,note,d) for (r,note,d) in lead if r in (0,2,4,6,10)]
        else: lead_use=lead
        # Variation: pat6 last bar lead octave up for lift into climax
        lead_octave_up = (sec==6 and b==3)
        lead_vol=30 if is_break else (34 if is_intro else None)
        for (r,note,d) in lead_use:
            use_note = n(note)+12 if lead_octave_up else note
            set_cell(pat,bar_row+r,CH_LEAD,use_note,1,vol=lead_vol)
            nxt=[rr for (rr,_,_) in lead_use if rr>r]; nr=min(nxt) if nxt else 16
            if r+d<nr: off(pat,bar_row+r+d,CH_LEAD)
        # Lead octave doubling in climax (pat7) on CH_LEAD2, quiet, same notes +12
        if sec==7:
            for (r,note,d) in lead:
                if r%4==0:
                    set_cell(pat,bar_row+r,CH_LEAD2,n(note)+12,2,vol=20); off(pat,bar_row+r+3,CH_LEAD2)
        if sec in (1,4,5,7):
            for (r,note,d) in lead:
                if r%4==0:
                    hn=n(note)-(3 if bar_idx==7 else 4)
                    set_cell(pat,bar_row+r,CH_HARM,hn,2,vol=18); off(pat,bar_row+r+3,CH_HARM)
        # ARP stereo: alternate notes between ARP_L and ARP_R channels
        arp_step=2 if is_intro else (4 if is_break else 1)
        if sec==7: arp_step=1
        arp_vol=20 if is_break else (24 if is_intro else 28)
        seq=[0,1,2,3,2,1]; si=0; r=0
        while r<16:
            anote=arp_notes[seq[si%6]]
            if si%2==0: set_cell(pat,bar_row+r,CH_ARP,anote,7,vol=arp_vol)
            else: set_cell(pat,bar_row+r,CH_ARPR,anote,17,vol=arp_vol-4)
            si+=1; r+=arp_step
        if sec in (1,4,5):
            for r in (2,6,10,14): set_cell(pat,bar_row+r,CH_STAB,arp_notes[1],16,vol=22)
        if sec==7:
            for r in (0,4,8,12): set_cell(pat,bar_row+r,CH_STAB,arp_notes[2],16,vol=24)
        # KICK
        if is_break: kick_rows=[0]
        elif is_intro: kick_rows=[0,8]
        else: kick_rows=[0,4,8,12]
        for r in kick_rows: set_cell(pat,bar_row+r,CH_KICK,"C-4",8)
        # SNARE fills: last bar of build/climax gets 16th roll at rows 12-15
        if is_break:
            for r in (4,12): set_cell(pat,bar_row+r,CH_SNARE,"C-4",9,vol=24)
        elif not is_intro:
            for r in (4,12): set_cell(pat,bar_row+r,CH_SNARE,"C-4",9)
            if sec in (1,4,5,7):
                for r in (4,12): set_cell(pat,bar_row+r,CH_CLAP,"C-4",10,vol=28)
            if b==3 and sec in (3,5,7):
                for r in (12,13,14,15): set_cell(pat,bar_row+r,CH_SNARE,"C-4",9,vol=36 if r<15 else 44)
        # HATS
        if sec==7: hat_step=1
        elif sec in (1,4,5): hat_step=2
        else: hat_step=2 if not is_break else 4
        r=0
        while r<16:
            vol=28 if r%4==0 else 18
            if sec==7: vol=28 if r%2==0 else 16
            if is_break: vol=14
            if is_intro: vol=20 if r%4==0 else 12
            set_cell(pat,bar_row+r,CH_HATC,"C-4",11,vol=vol); r+=hat_step
        if sec in (1,4,5,7):
            for r in (6,14): set_cell(pat,bar_row+r,CH_HATX,"C-4",12,vol=22)
        if b==0 and sec in (1,4,7): set_cell(pat,bar_row,CH_HATX,"C-4",13,vol=28)
        if pat==3 and b==3:
            for r in (0,4,8,12): set_cell(pat,bar_row+r,CH_HATX,"C-4",14,vol=32)
        if pat==0 and b==3:
            for r in (8,12): set_cell(pat,bar_row+r,CH_HATX,"C-4",14,vol=24)
        # Loop fill: last bar of last pattern (pat7 b3) add riser at row 8 to lead into loop
        if pat==7 and b==3:
            set_cell(pat,bar_row+8,CH_HATX,"C-4",14,vol=28)
            set_cell(pat,bar_row+12,CH_HATX,"C-4",14,vol=34)
    for ch in [CH_LEAD,CH_LEAD2,CH_BASS,CH_PAD1,CH_PAD2,CH_PAD3,CH_HARM,CH_SUB]:
        off(pat,63,ch)
for i in range(NPAT): call("order_set",{"position":i,"pattern":i})
call("module_save",{"path":"/workspace/work/tune_v5.xm","format":"xm"})
print("saved v5")
