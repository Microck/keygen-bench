import subprocess, json, os, sys
# Calls ft2 via subprocess like tests (persistent session via socket bridge)
BATCH_SIZE=400
calls=[]
def add(name, args):
    calls.append({"name":name,"arguments":args})

# Note helpers: FT2 integer notes: C-1 =1? C-4=49, so C-1 = 49-36=13. Formula: octave*12 + semitone_offset_from_C +1
# semitone: C0 C#1 D2 D#3 E4 F5 F#6 G7 G#8 A9 A#10 B11 ; note_int = (octave+1)*12 + semi +1? Check: C4: (4+1)*12+0+1=61? No earlier C-4=49. So note_int = octave*12 + semi +1 . C4:48+0+1=49 correct. C1:12+0+1=13. C2:25, C3:37, C5:61, C6:73.
def N(pc, octv):  # pc 0=C
    return octv*12+pc+1
# names for debugging
NAMES=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def nname(v):
    if v==0: return ''
    if v==97: return 'off'
    s=v-1; return f"{NAMES[s%12]}-{s//12}"

# Chords: root pc, quality
CHORDS={
 'Dm':  (2,'m'),   # D F A
 'Bb':  (10,'M'),  # Bb D F
 'F':   (5,'M'),   # F A C
 'C':   (0,'M'),
 'Gm':  (7,'m'),
 'A':   (9,'M'),   # A C# E  (dominant)
 'Dm2': (2,'m'),
 'A7':  (9,'dom7'),
}
def chord_pcs(name):
    root,q=CHORDS[name]
    if q=='m': iv=[0,3,7]
    elif q=='M': iv=[0,4,7]
    else: iv=[0,4,7,10]
    return [(root+i)%12 for i in iv], [root+i for i in iv]  # pc wrapped, unwrapped semitone offsets from C0

PROG=['Dm','Bb','F','C','Gm','Dm','Bb','A']
PROG2=['Dm','Bb','F','C','Gm','A','Dm','A']

# Channels (0-indexed in tool)
CH_KICK=0; CH_SNARE=1; CH_HATC=2; CH_HATO=3; CH_SHAKER=4; CH_CLAP=5
CH_BASS=6; CH_PAD1=7; CH_PAD2=8; CH_PAD3=9; CH_LEAD=10; CH_ARP=11
# Instruments
I_KICK=1; I_SNARE=2; I_HATC=3; I_HATO=4; I_SHAKER=5; I_CLAP=6; I_CRASH=7
I_BASS=8; I_PAD=9; I_LEAD=10; I_ARP=11; I_RISER=12

add("module_new",{"channels":12,"name":"KeygenLoop"})
add("song_set",{"name":"KeygenLoop","bpm":140,"speed":6,"length":8,"loop_start":0,"channels":12})

S='/workspace/work/samples2'
# name, file, inst, relative_note, flags, loop_start, loop_len, volume, panning, instrument_name
# Instrument/channel panning adjustments: use sample panning as default per instrument; individual channel pan effects override where tested (R/L strongly, avoid extreme center?)
insts=[
 ("kick.wav", I_KICK, 40,0,0,0,64,128,"Kick"),
 ("snare.wav", I_SNARE, 40,0,0,0,64,128,"Snare"),
 ("hatc.wav", I_HATC, 40,0,0,0,64,128,"HatClosed"),
 ("hato.wav", I_HATO, 40,0,0,0,64,128,"HatOpen"),
 ("shaker.wav", I_SHAKER, 40,0,0,0,64,96,"ShakerL"),
 ("clap.wav", I_CLAP, 40,0,0,0,64,128,"Clap"),
 ("crash.wav", I_CRASH, 40,0,0,0,64,128,"Crash"),
 ("bass_loop.wav", I_BASS, 28,17,0,16384,64,128,"BassSaw"),
 ("pad_loop.wav", I_PAD, 28,17,0,16384,64,128,"PadSaw"),
 ("lead_pluck.wav", I_LEAD, 40,0,0,0,64,128,"LeadPluck"),
 ("arp_loop.wav", I_ARP, 28,17,0,16384,64,128,"ArpSquare"),
 ("riser.wav", I_RISER, 40,0,0,0,64,128,"Riser"),
]
for fname,ins,rel,flags,ls,ll,vol,pan,iname in insts:
    add("sample_load",{"path":f"{S}/{fname}","instrument":ins,"sample":0})
    add("sample_set",{"instrument":ins,"sample":0,"name":iname,"volume":vol,"panning":pan,"relative_note":rel,"flags":flags,"loop_start":ls,"loop_length":ll})
    add("instrument_set",{"instrument":ins,"name":iname})

# Patterns: 8 patterns, 64 rows each
for p in range(8):
    add("pattern_set_length",{"pattern":p,"rows":64})

def cell(pat,row,ch,note=None,inst=None,vol=None,eff=None,par=None):
    a={"pattern":pat,"row":row,"channel":ch}
    if note is not None: a["note"]=note
    if inst is not None: a["instrument"]=inst
    if vol is not None: a["volume"]=vol
    if eff is not None: a["effect"]=eff
    if par is not None: a["effect_param"]=par
    add("pattern_set_cell",a)

def vol_for(level):  # level 0..16 -> FT2 vol column 16+level*4
    return 16+int(round(level))*4

# ---------- Pattern builders ----------
def drums(pat, crash=False, riser=False, extra=False, clap=False):
    intro = pat in (0,6)
    outro = pat==6
    # Kick four-on-floor + offbeat ghost
    for bar in range(4):
        b=bar*16
        if intro or (outro and bar>=2):
            ks=[0,8]
        else:
            ks=[0,4,8,12]
        for k in ks: cell(pat,b+k,CH_KICK,note=49,inst=I_KICK,vol=vol_for(13))
        if riser and bar==3:
            cell(pat,b+14,CH_KICK,note=49,inst=I_KICK,vol=vol_for(12))
    # Snare beats 2 & 4 (rows 4,12 per bar)
    for bar in range(4):
        b=bar*16
        if intro and bar<2:
            pass
        else:
            cell(pat,b+4,CH_SNARE,note=49,inst=I_SNARE,vol=vol_for(12))
            cell(pat,b+12,CH_SNARE,note=49,inst=I_SNARE,vol=vol_for(12))
            if extra and bar>=2:
                cell(pat,b+15,CH_SNARE,note=49,inst=I_SNARE,vol=vol_for(10))
        if clap:
            cell(pat,b+4,CH_CLAP,note=49,inst=I_CLAP,vol=vol_for(13))
            cell(pat,b+12,CH_CLAP,note=49,inst=I_CLAP,vol=vol_for(13))
    # Closed hats: all 16ths in full sections, alternating pan/vol, offbeats stronger
    if not intro and not outro:
        for row in range(64):
            if riser and row>=48:  # skip hats in riser bar to let riser shine, keep kick/snare
                continue
            acc = 15 if row%4==0 else (13 if row%4==2 else 11)
            if row%8==6 and extra: acc=14
            pan = 40 if (row//2)%2==0 else 216  # pan L/R every 2 rows (8ths)
            cell(pat,row,CH_HATC,note=49,inst=I_HATC,vol=vol_for(acc),eff=8,par=pan)
    else:
        for row in range(0,32,2):  # first 2 bars 8ths
            acc=13 if row%4==0 else 11
            pan=48 if (row//2)%2==0 else 208
            cell(pat,row,CH_HATC,note=49,inst=I_HATC,vol=vol_for(acc),eff=8,par=pan)
    # Open hat offbeat 8th (row 14 per bar, and row 2 in extra)
    if not intro:
        for bar in range(4):
            b=bar*16
            if riser and bar==3: continue
            if outro and bar>=2: continue
            cell(pat,b+14,CH_HATO,note=49,inst=I_HATO,vol=vol_for(12),eff=8,par=192)
            if extra:
                cell(pat,b+2,CH_HATO,note=49,inst=I_HATO,vol=vol_for(9),eff=8,par=64)
                cell(pat,b+10,CH_HATO,note=49,inst=I_HATO,vol=vol_for(9),eff=8,par=64)
    # Shaker 16ths offbeat accents (full only), panned
    if not intro:
        # pat4 intro second half? keep shaker from pat1 onward mostly
        if pat>=1:
            for bar in range(4):
                b=bar*16
                if riser and bar==3: continue
                if outro and bar>=2: continue
                for k in [2,6,10,14]:
                    cell(pat,b+k,CH_SHAKER,note=49,inst=I_SHAKER,vol=vol_for(13 if k%4==2 else 11),eff=8,par=88)
                if extra:
                    for k in [0,4,8,12]:
                        cell(pat,b+k,CH_SHAKER,note=49,inst=I_SHAKER,vol=vol_for(8),eff=8,par=88)
    if crash:
        cell(pat,0,CH_CLAP,note=49,inst=I_CRASH,vol=vol_for(11))  # crash on clap channel, row0

def bass(pat, prog, root_only_intro=False):
    for bar in range(4):
        chord=prog[bar]
        root_pc,_=CHORDS[chord][0],None
        root=CHORDS[chord][0]
        root_note=N(root,1)  # D2 etc: D=38? N(2,1)=15? wait N(pc,oct)=oct*12+pc+1: D2 =24+2+1=27. Good (D2=73Hz rel28 cycle: C2=37 ->261/4=65, D2=69Hz)
        fifth_pc=(root+7)%12
        oct_note=N(root,2)
        fifth_note=N(fifth_pc,2) if fifth_pc>=0 else N(fifth_pc,2)
        # fifth in octave2 with correct pitch class: compute directly semitone target: root_note+7
        fifth_note=root_note+7
        b=bar*16
        if root_only_intro and bar<2:
            pattern=[(0,root_note,6),(4,root_note,6),(8,root_note,6),(12,root_note+12,6)]
        else:
            pattern=[(0,root_note,6),(2,root_note,5),(4,root_note,6),(6,fifth_note,5),(8,root_note,6),(10,root_note,5),(12,oct_note,6),(14,fifth_note,5)]
            if pat in (6,7) and bar==3:
                pattern=[(0,root_note,6),(2,root_note,5),(4,root_note,6),(6,fifth_note,6),(8,root_note,6),(10,oct_note,6),(12,root_note+12,6),(14,root_note+12,6),(15,root_note+10,5)]
        for off,nt,lv in pattern:
            cell(pat,b+off,CH_BASS,note=nt,inst=I_BASS,vol=vol_for(lv))
        # note-off at bar end to avoid ring into next chord (only if next bar/root differs or pattern ends handled by next note)
        cell(pat,b+15 if (b+15)%16!=14 and not any(o==15 for o,_,_ in pattern) else b+15,CH_BASS,note=97) if False else None
    # note offs at rows 15,31,47,63 if no note there (pattern above has note at 14, so off at15 clean gate)
    for bar in range(4):
        cell(pat,bar*16+15,CH_BASS,note=97)

def pad(pat, prog, soft=False):
    chans=[CH_PAD1,CH_PAD2,CH_PAD3]
    pans=[72,128,184]
    for bar in range(4):
        chord=prog[bar]
        root=CHORDS[chord][0]
        q=CHORDS[chord][1]
        iv=[0,3,7] if q=='m' else [0,4,7]
        b=bar*16
        for ci,Í in [(0,0)]:
            pass
        for ci,interval in enumerate(iv):
            # note in octave 3: base C3=37, + root pc + interval (wrap handled by semitone arithmetic from C3)
            nt=37+root+interval
            # ensure within 30..60 fine
            lv=2 if soft else 3
            cell(pat,b,chans[ci],note=nt,inst=I_PAD,vol=vol_for(lv),eff=8,par=pans[ci])
            # reaffirm pan mid-bar (effect persists, but explicit is safe)
            # no retrig
        # no note-offs for pad: next chord retrigger replaces (avoid volcol reset artefacts)

def lead_melody(pat, prog, variant=0):
    # Melody in D minor, octave 4-5. Motif over 4 bars (64 rows). Defined per chord root-relative scale degrees.
    # Scale D natural minor: D E F G A Bb C. Use explicit note names per bar.
    # Bars chord-dependent motifs; variant shifts octave/rhythm.
    # Represent as list of (row, note_int, len_rows, vol)
    # Helper notes:
    def nn(s):
        # s like "D5","F4","Bb4","C#5","A4"
        if s.endswith('#'):
            pass
        # parse
        name=s[:-1]; octv=int(s[-1])
        mp={'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
        return N(mp[name],octv)
    if variant==0:
        mel=[
         (0,"A4",4,12),(4,"F4",4,11),(8,"D4",4,10),(12,"F4",4,11),
         (16,"D5",6,12),(22,"C5",2,9),(24,"Bb4",4,11),(28,"A4",4,10),
         (32,"A4",4,12),(36,"C5",4,11),(40,"F5",6,12),(46,"E5",2,9),
         (48,"D5",8,12),(56,"C#5",4,11),(60,"A4",4,10),
        ]
    elif variant==1:
        mel=[
         (0,"D5",3,12),(3,"F5",3,11),(6,"A5",4,12),(10,"G5",2,10),(12,"F5",4,11),
         (16,"Bb4",4,11),(20,"D5",4,12),(24,"F5",8,11),
         (32,"E5",4,11),(36,"F5",4,12),(40,"A5",6,12),(46,"G5",2,10),
         (48,"F5",4,12),(52,"E5",4,11),(56,"D5",4,10),(60,"C#5",4,11),
        ]
    else:  # variant2 climax, syncopated
        mel=[
         (0,"F5",2,12),(2,"A5",2,12),(4,"G5",2,11),(6,"F5",2,11),(8,"E5",4,11),(12,"F5",4,12),
         (16,"D5",4,12),(20,"Bb5",4,12),(24,"A5",4,11),(28,"G5",4,10),
         (32,"A5",8,12),(40,"C6",4,12),(44,"Bb5",4,11),
         (48,"A5",4,12),(52,"G5",2,10),(54,"F5",2,10),(56,"E5",4,11),(60,"C#5",4,10),
        ]
    for row,ns,length,lv in mel:
        nt=nn(ns)
        cell(pat,row,CH_LEAD,note=nt,inst=I_LEAD,vol=vol_for(lv))
        # note-off at end if length<16 and next row not immediate same channel note handled by next cell; add off at row+length if within bar/pattern and that row empty on lead (it will be, next note >=)
        end=row+length
        if end<64:
            # only if no melody note starts at end (next note row check)
            if not any(r==end for r,_,_,_ in mel):
                # add off (note length governs pluck decay anyway; off cuts loop? lead is non-loop, off may cut sample - for pluck decay we want natural sting, so only off if length<=2 short stabs? Actually FT2 noteoff on non-loop sample stops it. Pluck tail 0.95s >> notes. Cutting at note end gives gated pluck - good for rhythm clarity, but long notes would cut abruptly with click. Fade is baked to near zero only at 0.95s.
                # Compromise: do NOT add offs for lead except short 2-row notes where gate is desired and sample still loud -> click risk. So skip offs entirely; overlaps are okay because next note retriggers. Pluck decay exp(-3.1t) at 8 rows (0.857s) = 5% fine.
                pass
    # vibrato via tone-porta wiggle? Instead add subtle pitch bends: tone porta wiggles on long notes - complex, skip. Add pan automation: pan L at bar starts
    for bar in range(4):
        cell(pat,bar*16,CH_LEAD,eff=8,par=112 if bar%2==0 else 144)

def arp_track(pat, prog, dense=True):
    # 16ths arp chord tones octave 5-6, pattern up-down, vol accents, pan alternating
    steps=[0,1,2,1]  # chord index pattern per 4 steps
    for bar in range(4):
        chord=prog[bar]; root=CHORDS[chord][0]; q=CHORDS[chord][1]
        iv=[0,3,7,12] if q=='m' else [0,4,7,12]
        b=bar*16
        for s in range(16):
            if not dense and s%2==1: continue
            idx=steps[s%4]
            interval=iv[idx]
            octv=5 if idx<3 else 5
            nt=61+root+interval  # C5=61? N(0,5)=61 correct. +root+interval may exceed but fine (up to ~33+... root max10+12=83 = B6-ish, okay)
            # keep below 85 to avoid C-6 cutoff observed (73 was cutoff for sine_long type16dub? arp loop type17 at high notes: test later; cap by -12 if >80)
            if nt>76: nt-=12
            lv=5 if s%4==0 else (4 if s%4==2 else 3)
            if pat in (0,6): lv=min(lv,3)
            pan=64 if (s//4)%2==0 else 192
            cell(pat,b+s,CH_ARP,note=nt,inst=I_ARP,vol=vol_for(lv),eff=8,par=pan)

# Build patterns
# P0 IntroA: prog[0:4]=Dm Bb F C, soft drums (kick half, hats 8ths first half), bass root, pad soft, no lead, arp sparse first 2 bars then dense?
# P1 BuildA: prog Dm Bb F C, full drums, bass full, pad, lead variant0, arp dense
# P2 ClimaxA: prog Gm Dm Bb A, full+extra, clap, lead variant1, arp dense, crash at row0
# P3? Wait patterns are 4-bar units; song length 8 patterns = 32 bars. Plan arrangement:
# Pos0=P0 intro (Dm Bb F C)
# Pos1=P1 groove+lead0 (Dm Bb F C)
# Pos2=P2 climax (Gm Dm Bb A) + crash
# Pos3=P1 groove+lead0 again (Dm Bb F C)  [reuse pattern1]
# Pos4=P4 riser bar pattern: prog Gm Dm Bb A with riser in last bar (rows48-63), drums reduced last bar, bass/pad continue, lead variant? riser pattern uses prog2 last? Let's define P4 with prog=Gm,Dm,Bb,A and riser at bar4, lead variant1 sparse first 3 bars then tacet last bar.
# Pos5=P5 climax2: prog Dm Bb F C, lead variant2, extra drums+clap, crash
# Pos6=P6 groove variant: prog Gm Dm Bb A (prog2[?]) lead variant1, extra
# Pos7=P7 outro: prog Dm Bb F C? ending on Dm variant outro: kick half, hats 8ths, bass root, pad, lead variant0 first 2 bars only, arp sparse, final note-off all at row60?
# We need patterns 0..7 distinct pattern indices for positions: order = [0,1,2,1,4,5,6,7] using pattern index 3 unused -> better make 7 patterns and order length 8 reusing. Pattern numbers in XM: order entries refer pattern index. We'll create patterns 0,1,2,4,5,6,7 (7 patterns) and set pattern3 length 1 empty unused? npat = max used+1 =8 if we touch pattern7. Unused pattern3 will be empty 64? default maybe 64 rows empty, fine but cleaner to use sequential: remap: P0=0,P1=1,P2=2,P_riser=3,P_climax2=4,P_groove2=5,P_outro=6. Order=[0,1,2,1,3,4,5,6]
for p in range(7):
    add("pattern_set_length",{"pattern":p,"rows":64})

# P0
drums(0, crash=False)
bass(0, PROG[:4], root_only_intro=True)
pad(0, PROG[:4], soft=True)
arp_track(0, PROG[:4], dense=False)
# P1
drums(1)
bass(1, PROG[:4])
pad(1, PROG[:4])
lead_melody(1, PROG[:4], variant=0)
arp_track(1, PROG[:4], dense=True)
# P2 climax Gm Dm Bb A
prog2b=['Gm','Dm','Bb','A']
drums(2, crash=True, extra=True, clap=True)
bass(2, prog2b)
pad(2, prog2b)
lead_melody(2, prog2b, variant=1)
arp_track(2, prog2b, dense=True)
# P3 riser (Gm Dm Bb A)
drums(3, riser=True)
bass(3, prog2b)
pad(3, prog2b)
# lead sparse: variant1 but tacet last bar -> build custom by calling variant1 then clearing last bar lead notes? Easier: call lead then overwrite rows48-63 lead channel with clears via cell_clear? We have no clear queued; add cell_clear calls after.
lead_melody(3, prog2b, variant=1)
for r in range(48,64): add("cell_clear",{"pattern":3,"row":r,"channel":CH_LEAD})
arp_track(3, prog2b, dense=True)
for r in range(48,64): add("cell_clear",{"pattern":3,"row":r,"channel":CH_ARP})
# riser note at row48 on shaker channel? Use clap channel for riser (free in riser bar? clap channel also crash; fine) vol full
cell(3,48,CH_CLAP,note=49,inst=I_RISER,vol=vol_for(12))
cell(3,63,CH_CLAP,note=97)
# P4 climax2 Dm Bb F C variant2
drums(4, crash=True, extra=True, clap=True)
bass(4, PROG[:4])
pad(4, PROG[:4])
lead_melody(4, PROG[:4], variant=2)
arp_track(4, PROG[:4], dense=True)
# P5 groove2 Gm Dm Bb A variant1 extra
drums(5, extra=True, clap=True)
bass(5, prog2b)
pad(5, prog2b)
lead_melody(5, prog2b, variant=1)
arp_track(5, prog2b, dense=True)
# P6 outro Dm Bb F C variant0 first half then fade: drums intro-like
drums(6)
# outro adjustments: clear some? Keep drums full for bars0-1 then we cannot easily clear selective rows after? We can clear kick rows 32.. etc via cell_clear after.
bass(6, PROG[:4], root_only_intro=True)
pad(6, PROG[:4], soft=True)
lead_melody(6, PROG[:4], variant=0)
arp_track(6, PROG[:4], dense=False)
# Outro shaping: clear lead/arp/shaker/hats after row32, keep kick/bass/pad sparse; clear kick offbeats after32
for r in range(32,64):
    for ch in [CH_LEAD,CH_ARP,CH_SHAKER,CH_HATO]:
        add("cell_clear",{"pattern":6,"row":r,"channel":ch})
    if r%16 in (4,12):
        add("cell_clear",{"pattern":6,"row":r,"channel":CH_KICK})
        add("cell_clear",{"pattern":6,"row":r,"channel":CH_SNARE})
# final cutoff: note-offs on all melodic channels at row62 (pad offs already at 63? pad off at bar*16+15 =63 for last bar)
for ch in [CH_BASS,CH_PAD1,CH_PAD2,CH_PAD3,CH_LEAD,CH_ARP]:
    cell(6,62,ch,note=97)

# Order
ORDER=[0,1,2,1,3,4,5,6]
for pos,pat in enumerate(ORDER):
    add("order_set",{"position":pos,"pattern":pat})
add("song_set",{"name":"KeygenLoop","bpm":140,"speed":6,"length":8,"loop_start":0,"channels":12})
add("module_save",{"path":"/workspace/work/tune_v6.xm","format":"xm"})
add("module_render",{"path":"/workspace/work/tune_v6.wav","rate":44100,"bits":16,"amp":16,"loops":1})

print(f"total calls {len(calls)}")
# execute in batches via ft2 batch files (bridge batch reads JSON list; but socket limit 240KB per request? batch client sends per-item exchange, file size fine)
B=500
for i in range(0,len(calls),B):
    chunk=calls[i:i+B]
    path=f"/workspace/work/batch_{i//B}.json"
    json.dump(chunk, open(path,'w'))
    r=subprocess.run(["ft2","batch",path],capture_output=True,text=True)
    print(f"batch {i//B} rc={r.returncode} out_lines={len(r.stdout.splitlines())} err={r.stderr[:500]}")
    if r.returncode!=0:
        print(r.stdout[-2000:]); break
