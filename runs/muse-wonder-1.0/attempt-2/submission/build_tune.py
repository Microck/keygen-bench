"""
neon keygen (final) — original keygen tune, A minor, BPM 152, speed 6, 8 channels.
Samples delivered as 8-bit WAV via sample_load (the only verified-lossless path in this FT2 build:
float32/int16 PCM via sample_create_from_pcm silently corrupts byte order -> garbled waves/DC).
Looped chips: single cycle, variable length; pitch calibrated: sample of length L (1 cycle) at XM note n
sounds at C-4 pitch when L=32; other lengths compensated with relative_note (rel = 12*log2(L/32)).
Drums: designed at 8363 Hz sample-time, triggered at C-2 (XM25) = design pitch; stored as 8-bit WAV
(load preserves their content; playback at C-2 halves? No: oneshot at C-2 plays design rate/2? Verified:
steady sine designed 261.6@8363 rendered 130.8 at XM25 -> design freqs scale x0.5 at C-2, x1 at C-3.
So kick spectrum renders an octave down from design numbers; kick designed 155->44 renders ~77->22 + body.
Kick body actually measured strong; tune by ear-equivalent (spectrum) - design kick at higher freq: 220->60 design => renders 110->30.
"""
import subprocess, json, os
import numpy as np
import wave as wavmod

SR = 8363.0
rng = np.random.default_rng(20240)
WORK="/workspace/work/final_samples"
os.makedirs(WORK, exist_ok=True)

def batch(calls, chunk=800):
    for i in range(0, len(calls), chunk):
        part=calls[i:i+chunk]
        with open("/tmp/b.json","w") as f: json.dump(part,f)
        r=subprocess.run(["ft2","batch","/tmp/b.json"], capture_output=True, text=True)
        if r.returncode!=0 or '"isError": true' in r.stdout:
            print("ERR chunk",i, r.stdout[-2500:], r.stderr[-500:]); raise SystemExit(1)
    print(f"batch ok {len(calls)}")

def write_wav8(path, pcm):
    w=wavmod.open(path,"wb"); w.setnchannels(1); w.setsampwidth(1); w.setframerate(8363)
    w.writeframes(((np.clip(pcm,-1,1)*0.5+0.5)*255).round().astype(np.uint8).tobytes()); w.close()
    return path

def loop_wave(kind, n):
    x=np.arange(n)/n; w=np.zeros(n)
    if kind=="square":
        for h in range(1,40,2): w+=np.sin(2*np.pi*h*x)/h
    elif kind=="saw":
        for h in range(1,30): w+=np.sin(2*np.pi*h*x)/h
    elif kind=="tri":
        for k,h in enumerate(range(1,20,2)): w+=((-1)**k)*np.sin(2*np.pi*h*x)/(h*h)
    elif kind=="pulse25":
        d=0.25
        for h in range(1,32): w+=(2/(h*np.pi))*np.sin(h*np.pi*d)*np.cos(2*np.pi*h*(x-d/2))
    elif kind=="pulse12":
        d=0.125
        for h in range(1,32): w+=(2/(h*np.pi))*np.sin(h*np.pi*d)*np.cos(2*np.pi*h*(x-d/2))
    elif kind=="sine":
        w=np.sin(2*np.pi*x)
    w=w-np.mean(w)
    return w/np.max(np.abs(w))*0.82

def rel_for_len(L):
    return int(round(12*np.log2(L/32)))

# drums (design freqs; remember oneshot at C-2 renders x0.5, at C-3 x1.0 - we trigger drums at C-3 (XM37) for design pitch)
def kick():
    dur=0.24; n=int(SR*dur); t=np.arange(n)/SR
    f=52+(190-52)*np.exp(-t/0.03)
    ph=2*np.pi*np.cumsum(f)/SR
    click=rng.standard_normal(n)*np.exp(-t/0.003)*0.3
    out=np.sin(ph)*np.exp(-t/0.085)*(1-np.exp(-t/0.002))+click
    out=out-np.average(out, weights=np.exp(-t/0.1))
    return np.clip(out*0.95,-1,1)
def snare():
    dur=0.20; n=int(SR*dur); t=np.arange(n)/SR
    noise=rng.standard_normal(n)
    hp=noise.copy(); a=0.55; py=px=0.0
    for i in range(n):
        y=a*(py+noise[i]-px); hp[i]=y; py=y; px=noise[i]
    tone=np.sin(2*np.pi*190*t)*np.exp(-t/0.035)
    out=(hp*np.exp(-t/0.06)*0.8+tone*0.35)*(1-np.exp(-t/0.0015))
    return np.clip(out-np.average(out,weights=np.exp(-t/0.08)),-1,1)
def hat(closed):
    dur=0.055 if closed else 0.30; n=int(SR*dur); t=np.arange(n)/SR
    noise=rng.standard_normal(n)
    hp=noise.copy(); a=0.70; py=px=0.0
    for i in range(n):
        y=a*(py+noise[i]-px); hp[i]=y; py=y; px=noise[i]
    tau=0.011 if closed else 0.085
    return np.clip(hp*np.exp(-t/tau)*0.85*(1-np.exp(-t/0.001)),-1,1)
def clap():
    dur=0.25; n=int(SR*dur); t=np.arange(n)/SR
    noise=rng.standard_normal(n)
    hp=noise.copy(); a=0.6; py=px=0.0
    for i in range(n):
        y=a*(py+noise[i]-px); hp[i]=y; py=y; px=noise[i]
    env=np.zeros(n)
    for c in [0.0,0.019,0.038]: env+=np.exp(-np.maximum(t-c,0)/0.013)*(t>=c)
    env=env/2.3+np.exp(-t/0.08)*0.45
    out=hp*env*0.7*(1-np.exp(-t/0.001))
    return np.clip(out-np.average(out,weights=env+0.05),-1,1)
def tom():
    # melodic tom for fills: pitch drop at C-3 renders design freq
    dur=0.25; n=int(SR*dur); t=np.arange(n)/SR
    f=110+(220-110)*np.exp(-t/0.05)
    ph=2*np.pi*np.cumsum(f)/SR
    return np.clip(np.sin(ph)*np.exp(-t/0.09)*(1-np.exp(-t/0.003))*0.9,-1,1)

# instrument table: id -> (kind/len or pcm, vol, pan, name, is_loop)
INSTR={}
def add_loop(iid, kind, length, vol, pan, name):
    pcm=loop_wave(kind,length)
    fn=write_wav8(f"{WORK}/i{iid}_{name.replace(' ','_')}.wav", pcm)
    INSTR[iid]=(fn, len(pcm), True, vol, pan, name, rel_for_len(len(pcm)))
def add_shot(iid, pcm, vol, pan, name):
    fn=write_wav8(f"{WORK}/i{iid}_{name.replace(' ','_')}.wav", pcm)
    INSTR[iid]=(fn, len(pcm), False, vol, pan, name, 0)

add_loop(1,"square",64, 40,124,"sq lead")       # rel +12
add_loop(2,"pulse25",64, 50,128,"pulse bass")   # rel +12
add_loop(3,"tri",64,     46,144,"tri pad")      # rel +12
add_loop(8,"saw",96,     32,176,"saw spark")    # rel +19 (12*log2(3)=19.02)
add_loop(10,"pulse12",64,34,104,"arp hi")       # rel +12
add_shot(4,kick(), 62,128,"kick")
add_shot(5,snare(),54,148,"snare")
add_shot(6,hat(True),42,180,"hat c")
add_shot(7,hat(False),40,190,"hat o")
add_shot(9,clap(),46,104,"clap")
add_shot(11,tom(),50,128,"tom")
for iid,(fn,L,loop,vol,pan,name,rel) in INSTR.items():
    print(iid,name,"len",L,"rel",rel,"vol",vol)

# ---------- music ----------
def xm(midi): return midi-11
def N(nm):
    pcs={"C":0,"C#":1,"D":2,"Eb":3,"D#":3,"E":4,"F":5,"F#":6,"G":7,"Ab":8,"G#":8,"A":9,"Bb":10,"A#":10,"B":11}
    return xm(12*(int(nm[-1])+1)+pcs[nm[:-1]])
CH={"Am":("A2",["A3","C4","E4","A4","E5"]),
    "F":("F2",["F3","A3","C4","F4","C5"]),
    "C":("C3",["C4","E4","G4","C5","G4"]),
    "G":("G2",["G3","B3","D4","G4","D5"]),
    "E":("E2",["E3","G#3","B3","E4","B4"])}
PAT_CHORDS=[["Am","Am","F","F"],["C","C","G","G"],["Am","Am","F","F"],["C","C","G","E"],
 ["Am","F","G","E"],["F","G","Am","Am"],["F","G","Am","Am"],["F","G","E","E"],
 ["Am","F","C","G"],["Am","Am","E","E"]]
LEAD={
 1:[(0,"E5",6),(8,"G4",4),(12,"A4",4),(16,"C5",6),(24,"E5",4),(28,"D5",4),(32,"D5",6),(40,"B4",4),(44,"D5",4),(48,"G4",12)],
 2:[(0,"A4",6),(8,"C5",4),(12,"E5",4),(16,"E5",6),(24,"D5",4),(28,"C5",4),(32,"F4",6),(40,"A4",4),(44,"C5",4),(48,"A4",10),(58,"G4",3)],
 3:[(0,"E5",6),(8,"G5",4),(12,"E5",4),(16,"D5",6),(24,"C5",4),(28,"D5",4),(32,"B4",6),(40,"D5",4),(44,"B4",4),(48,"G#4",10),(58,"B4",4)],
 4:[(0,"E5",4),(4,"A5",6),(12,"G5",4),(16,"A5",4),(20,"F5",6),(28,"E5",4),(32,"D5",4),(36,"G5",6),(44,"F5",4),(48,"E5",6),(56,"D5",4),(60,"B4",4)],
 5:[(0,"F5",6),(8,"E5",4),(12,"C5",4),(16,"D5",4),(20,"G5",6),(28,"E5",4),(32,"A5",6),(40,"G5",4),(44,"E5",4),(48,"C5",6),(56,"D5",4),(60,"E5",4)],
 6:[(0,"F4",14),(16,"G4",14),(32,"A4",14),(48,"E5",12)],
 7:[(0,"F4",4),(4,"A4",4),(8,"C5",4),(12,"F5",4),(16,"G4",4),(20,"B4",4),(24,"D5",4),(28,"G5",4),(32,"G#4",6),(40,"B4",4),(44,"E5",4),(48,"E5",12)],
 8:[(0,"A5",4),(4,"E5",6),(12,"C5",4),(16,"F5",4),(20,"A5",6),(28,"G5",4),(32,"G5",4),(36,"E5",6),(44,"C5",4),(48,"D5",6),(56,"B4",4),(60,"D5",4)],
 9:[(0,"E5",6),(8,"C5",4),(12,"A4",4),(16,"A4",12),(32,"G#4",6),(40,"B4",4),(44,"E5",4),(48,"E5",6),(56,"B4",4),(60,"G#4",2),(62,"A4",2)]}
PAD={0:[(0,"A3",16),(1,"E4",16),(2,"F3",16),(3,"C4",16)],
 1:[(0,"C4",16),(1,"G3",16),(2,"G3",16),(3,"D4",16)],
 2:[(0,"A3",16),(1,"E4",16),(2,"F3",16),(3,"A3",16)],
 3:[(0,"E4",16),(1,"C4",16),(2,"D4",16),(3,"E3",16)],
 4:[(0,"A3",16),(1,"F3",16),(2,"G3",16),(3,"E3",16)],
 5:[(0,"F3",16),(1,"G3",16),(2,"A3",16),(3,"E4",16)],
 6:[(0,"F3",32),(2,"A3",32)],
 7:[(0,"F3",16),(1,"G3",16),(2,"E3",16),(3,"B3",16)],
 8:[(0,"A3",16),(1,"F3",16),(2,"C4",16),(3,"G3",16)],
 9:[(0,"A3",16),(1,"E4",16),(2,"E3",16),(3,"G#3",16)]}
I_ARP=1; I_BASS=2; I_TRI=3; I_KICK=4; I_SNARE=5; I_HATC=6; I_HATO=7; I_SAW=8; I_CLAP=9; I_ECHOARP=10; I_TOM=11
C_ARP=0; C_BASS=1; C_KICK=2; C_SNARE=3; C_HAT=4; C_LEAD=5; C_PAD=6; C_ECHO=7
DRUM=37  # C-3 design pitch for one-shots

calls=[]
calls.append({"name":"module_new","arguments":{"channels":8,"name":"neon keygen"}})
for iid,(fn,L,loop,vol,pan,name,rel) in sorted(INSTR.items()):
    calls.append({"name":"sample_load","arguments":{"path":fn,"instrument":iid,"sample":0}})
    calls.append({"name":"instrument_set","arguments":{"instrument":iid,"name":name}})
    a={"instrument":iid,"sample":0,"volume":vol,"panning":pan,"relative_note":rel}
    if loop: a.update({"loop_start":0,"loop_length":L,"flags":1})
    else: a.update({"flags":0})
    calls.append({"name":"sample_set","arguments":a})
calls.append({"name":"song_set","arguments":{"bpm":152,"speed":6,"length":10,"loop_start":0,"name":"neon keygen"}})
for pos in range(10):
    calls.append({"name":"order_set","arguments":{"position":pos,"pattern":pos}})
    calls.append({"name":"pattern_set_length","arguments":{"pattern":pos,"rows":64}})

def cell(pat,row,ch,note=None,instr=None,vol=None,eff=None,param=None):
    a={"pattern":pat,"row":row,"channel":ch}
    if note is not None: a["note"]=note
    if instr is not None: a["instrument"]=instr
    if vol is not None: a["volume"]=int(vol)
    if eff is not None: a["effect"]=eff
    if param is not None: a["effect_param"]=param
    calls.append({"name":"pattern_set_cell","arguments":a})

for pat in range(10):
    chords=PAT_CHORDS[pat]
    for bar in range(4):
        chname=chords[bar]; root,arplist=CH[chname]; base=bar*16
        arp_idx=[0,1,2,3,2,1,2,4,0,1,2,3,4,3,2,1]
        for s in range(16):
            r=base+s
            if pat==6 and s%2==1: continue
            note=arplist[arp_idx[s]]
            vol=54 if s%4==0 else (44 if s%2==0 else 36)
            if pat==0 and bar==0 and s>7: vol-=6
            arp_instr = I_ARP  # square arp throughout; pulse12 kept as instrument but square reads better
            if s==0:
                cell(pat,r,C_ARP,note=N(note),instr=arp_instr,vol=vol,eff=8,param=104)
            elif s==8:
                cell(pat,r,C_ARP,note=N(note),instr=arp_instr,vol=vol,eff=8,param=152)
            else:
                cell(pat,r,C_ARP,note=N(note),instr=arp_instr,vol=vol)
            if pat in (4,5,8) and s%4==2:
                cell(pat,r,C_ECHO,note=N(arplist[(arp_idx[s]+1)%len(arplist)]),instr=I_SAW,vol=26)
                if r+2<64: cell(pat,r+2,C_ECHO,note=97)
            if pat in (2,3) and s%8==6:
                cell(pat,r,C_ECHO,note=N(note),instr=I_SAW,vol=22)
                if r+2<64: cell(pat,r+2,C_ECHO,note=97)
        bass_steps=[0,8] if pat==6 else list(range(0,16,2))
        for s in bass_steps:
            r=base+s; note=root
            if s==12: note=root[:-1]+str(int(root[-1])+1)
            cell(pat,r,C_BASS,note=N(note),instr=I_BASS,vol=76 if s%4==0 else 62)
            if r+1<64: cell(pat,r+1,C_BASS,note=97)
        # drums
        if pat==0:
            for s in [0,4,8,12]: cell(pat,base+s,C_KICK,note=DRUM,instr=I_KICK,vol=72)
            for s in [4,12]: cell(pat,base+s,C_SNARE,note=DRUM,instr=I_SNARE,vol=46)
            for s in [2,6,10,14]: cell(pat,base+s,C_HAT,note=DRUM,instr=I_HATC,vol=44)
            if bar==3: cell(pat,base+14,C_HAT,note=DRUM,instr=I_HATO,vol=40)
        elif pat==6:
            for s in [0,8]: cell(pat,base+s,C_KICK,note=DRUM,instr=I_KICK,vol=70)
            cell(pat,base+8,C_SNARE,note=DRUM,instr=I_SNARE,vol=48)
            for s in [4,12]: cell(pat,base+s,C_HAT,note=DRUM,instr=I_HATC,vol=36)
        else:
            for s in [0,4,8,12]: cell(pat,base+s,C_KICK,note=DRUM,instr=I_KICK,vol=80)
            snare_instr = I_CLAP if (pat in (4,8) and bar==3 and False) else I_SNARE
            for s in [4,12]: cell(pat,base+s,C_SNARE,note=DRUM,instr=I_SNARE,vol=62)
            for s in range(0,16,2): cell(pat,base+s,C_HAT,note=DRUM,instr=I_HATC,vol=46 if s%4==0 else 38)
            if bar==3: cell(pat,base+14,C_HAT,note=DRUM,instr=I_HATO,vol=42)
            if pat in (3,7) and bar==3:
                for s in [12,13,14,15]: cell(pat,base+s,C_SNARE,note=DRUM,instr=I_SNARE,vol=46+s)
            if pat==5 and bar==3:
                for s in [14,15]: cell(pat,base+s,C_SNARE,note=DRUM,instr=I_SNARE,vol=52)
            # tom fill into chorus patterns 4 and 8, bar 4 rows 12-15 descending (use tom at pitches)
            if pat in (4,8) and bar==3:
                for j,s in enumerate([12,13,14,15]):
                    cell(pat,base+s,C_ECHO,note=[49,47,45,44][j],instr=I_TOM,vol=50)  # C4 B3 A3 G#3-ish tom pitches (sample pitch bends by note)
    if pat==7:
        for r,nt in [(46,"F2"),(54,"F#2"),(62,"G#2")]:
            # keep within pattern: r+1 <=63 ok
            cell(pat,r,C_BASS,note=N(nt),instr=I_BASS,vol=60); cell(pat,r+1,C_BASS,note=97)
        cell(pat,48,C_BASS,note=N("E2"),instr=I_BASS,vol=76); cell(pat,49,C_BASS,note=97)
        cell(pat,56,C_BASS,note=N("E2"),instr=I_BASS,vol=76); cell(pat,57,C_BASS,note=97)
    for (r,nt,dur) in LEAD.get(pat,[]):
        vib = pat in (4,5,8)
        cell(pat,r,C_LEAD,note=N(nt),instr=1,vol=58, eff=(4 if vib else None), param=(0x26 if vib else None))
        if dur>=4 and pat!=6:
            er=r+4
            if er<64:
                midi=N(nt)+11-5
                cell(pat,er,C_ECHO,note=midi-11,instr=I_TRI,vol=24)
                if er+5<64: cell(pat,er+5,C_ECHO,note=97)
        if dur>=6:
            if pat in (1,2,3,7,9):
                # vibrato tail: only rows that don't collide with next lead note; r+2 is safe (min gap 4 in data except checks) - guard by not overwriting note rows: effects on empty rows only in builder = this cell has no note, fine unless another lead note at r+2 (none: gaps>=4)
                cell(pat,r+2,C_LEAD,eff=4,param=0x24)
            cell(pat,min(r+dur,63),C_LEAD,note=97)
        elif dur>=2:
            cell(pat,r+dur,C_LEAD,note=97)
    for (bar,nt,dur) in PAD.get(pat,[]):
        r0=bar*16
        cell(pat,r0,C_PAD,note=N(nt),instr=I_TRI,vol=48)
        for k in range(1,4):
            if r0+k<64: cell(pat,r0+k,C_PAD,eff=10,param=0x30)
        off=r0+dur
        if off<64:
            cell(pat,off-2,C_PAD,eff=10,param=0x03); cell(pat,off-1,C_PAD,eff=10,param=0x03)
            cell(pat,off,C_PAD,note=97)
    if pat==6:
        cell(pat,63,C_PAD,note=97)
    if pat==9:
        for r in [60,61,62,63]: cell(pat,r,C_ARP,eff=10,param=0x04)
        cell(pat,63,C_LEAD,note=97); cell(pat,63,C_PAD,note=97); cell(pat,63,C_ECHO,note=97)

# Kill any ringing looped echo (saw/tri) at each pattern start: echo channel has no notes at row 0
for pat in range(10):
    cell(pat,0,C_ECHO,note=97)

calls.append({"name":"module_save","arguments":{"path":"/workspace/work/tune_final.xm","format":"xm"}})
calls.append({"name":"module_render","arguments":{"path":"/workspace/work/tune_final.wav","rate":44100,"bits":16,"amp":8,"loops":1}})
calls.append({"name":"module_info","arguments":{}})
batch(calls)
print("saved final")
