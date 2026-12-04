import numpy as np, base64, json, subprocess, os

def batch(calls):
    # calls: list of (name, args)
    lst=[{"name":n,"arguments":a} for n,a in calls]
    open("/workspace/work/cur_batch.json","w").write(json.dumps(lst))
    r=subprocess.run(["ft2","batch","/workspace/work/cur_batch.json"], capture_output=True, text=True)
    if r.returncode!=0:
        print("BATCH FAIL", r.stdout[:2000], r.stderr[:1000]); raise SystemExit(1)
    # check errors
    for line in r.stdout.strip().splitlines():
        if '"isError": true' in line:
            print("ERROR in batch:", line); raise SystemExit(1)
    return r.stdout

meta=json.loads(open("/workspace/work/meta.json").read())
# meta keys are str
calls=[]
calls.append(("module_new", {"channels":12, "name":"KEYGEN residue"}))
for k in range(1,13):
    pcm=np.load(f"/workspace/work/sample{k}.npy")
    name,vol,pan=meta[str(k)]
    b64=base64.b64encode(pcm.astype(np.int16).tobytes()).decode()
    calls.append(("sample_create_from_pcm", {"instrument":k, "sample":0, "pcm":b64, "encoding":"int16", "name":name}))
    calls.append(("instrument_set", {"instrument":k, "name":name}))
    calls.append(("sample_set", {"instrument":k, "sample":0, "volume":vol, "panning":pan}))
# song: BPM 160 speed 6 length 8 loop 0
calls.append(("song_set", {"bpm":160, "speed":6, "length":8, "loop_start":0, "channels":12}))
for p in range(8):
    calls.append(("pattern_set_length", {"pattern":p, "rows":64}))
    calls.append(("order_set", {"position":p, "pattern":p}))

# helpers
cells=[]  # (pat,row,ch,dict)
def C(pat,row,ch,note=None,instr=None,vol=None,eff=None,par=None):
    d={"pattern":pat,"row":row,"channel":ch}
    if note is not None: d["note"]=note
    if instr is not None: d["instrument"]=instr
    if vol is not None: d["volume"]=vol
    if eff is not None: d["effect"]=eff
    if par is not None: d["effect_param"]=par
    cells.append(d)
def N(pat,row,ch,note,instr,vol=64,eff=0,par=0):
    C(pat,row,ch,note=note,instr=instr,vol=vol,eff=eff,par=par)

# Channel map
CH_LEAD=0; CH_LEAD2=1; CH_ARP=2; CH_PAD=3; CH_BASS=4; CH_SUB=5; CH_KICK=6; CH_SNARE=7; CH_HAT=8; CH_FX=9; CH_PADM=10; CH_PADT=11
# Instruments
I_LEADSQ=1; I_LEADSAW=2; I_BASSSQ=3; I_SUB=4; I_PLUCK=5; I_PAD=6; I_KICK=7; I_SNARE=8; I_HATC=9; I_HATO=10; I_RISER=11; I_TOM=12

# Chords: bar -> (bass root, arp notes[4], pad notes[3])
CHORDS={
 "Am": ("A-2", ["A-3","C-4","E-4","A-4"], ["A-3","C-4","E-4"]),
 "F":  ("F-2", ["F-3","A-3","C-4","F-4"], ["F-3","A-3","C-4"]),
 "C":  ("C-2", ["C-3","E-3","G-3","C-4"], ["C-3","E-3","G-3"]),
 "G":  ("G-2", ["G-3","B-3","D-4","G-4"], ["G-3","B-3","D-4"]),
 "E":  ("E-2", ["E-3","G#3","B-3","E-4"], ["E-3","G#3","B-3"]),
 "Dm": ("D-2", ["D-3","F-3","A-3","D-4"], ["D-3","F-3","A-3"]),
}
PROG={
 0: ["Am","Am","F","G"],
 1: ["Am","F","C","G"],
 2: ["Am","F","Am","E"],
 3: ["Am","Am","F","E"],
 4: ["Am","F","C","G"],
 5: ["Dm","Am","F","E"],
 6: ["Am","Am","F","E"],
 7: ["Am","F","Am","Am"],
}

def bar_row(bar, off): return bar*16+off

def add_bass(pat, style="verse"):
    # style verse: 8th notes root, octave on offbeats; chorus: 16th syncopated; intro: half notes
    for bar,chord in enumerate(PROG[pat]):
        root,_arp,_pad = CHORDS[chord]
        # octave up note: need octave note name: root is like A-2 -> A-3
        up = root[0]+root[1:3]  # "A-2" -> "A-3"? A-2[0]=A, [1:3]="-2" -> replace digit
        up = root[:-1]+str(int(root[-1])+1)
        if style=="intro":
            N(pat,bar_row(bar,0),CH_BASS,root,I_BASSSQ,vol=50)
            N(pat,bar_row(bar,0),CH_SUB,root,I_SUB,vol=48)
            N(pat,bar_row(bar,8),CH_BASS,up,I_BASSSQ,vol=42)
            N(pat,bar_row(bar,8),CH_SUB,up,I_SUB,vol=42)
        elif style=="verse":
            for i in range(8):
                r=bar_row(bar,i*2)
                note=root if i%2==0 else up
                v=50 if i%2==0 else 38
                N(pat,r,CH_BASS,note,I_BASSSQ,vol=v)
                if i%4==0:
                    N(pat,r,CH_SUB,note,I_SUB,vol=46)
                elif i%4==2:
                    N(pat,r,CH_SUB,up,I_SUB,vol=36)
        elif style=="chorus":
            # 8ths + extra 16ths on beats
            pat16=[0,2,4,6,8,10,12,14, 3,7,11,15]  # extra syncopation? actually list offsets
            # main 8ths
            for i in range(8):
                r=bar_row(bar,i*2)
                note=root if i%2==0 else up
                v=52 if i%2==0 else 40
                N(pat,r,CH_BASS,note,I_BASSSQ,vol=v)
            # extra 16th ghost notes
            for off in [3,7,11,15]:
                N(pat,bar_row(bar,off),CH_BASS,root,I_BASSSQ,vol=34)
            for i in range(8):
                r=bar_row(bar,i*2)
                if i%2==0:
                    N(pat,r,CH_SUB,root,I_SUB,vol=48)
            # sub extra
            N(pat,bar_row(bar,14),CH_SUB,up,I_SUB,vol=34)
        elif style=="bridge":
            N(pat,bar_row(bar,0),CH_BASS,root,I_BASSSQ,vol=46)
            N(pat,bar_row(bar,0),CH_SUB,root,I_SUB,vol=46)
            N(pat,bar_row(bar,12),CH_BASS,up,I_BASSSQ,vol=36)
        elif style=="build":
            for i in range(8):
                r=bar_row(bar,i*2)
                note=root if i%2==0 else up
                N(pat,r,CH_BASS,note,I_BASSSQ,vol=50)
                if i%2==0:
                    N(pat,r,CH_SUB,root,I_SUB,vol=44)
            # last bar extra 16ths driving
            if bar==3:
                for off in [1,3,5,7,9,11,13,15]:
                    N(pat,bar_row(bar,off),CH_BASS,root,I_BASSSQ,vol=30)

def add_drums(pat, style="verse"):
    # kick on beats 0,1,2,3 (rows 0,4,8,12) + extra; snare on 2,4 (8? beats 2 and 4 => rows 8? Wait beat rows 0,4,8,12; snare beats 2,4 => rows 4? No: beat1 row0, beat2 row4, beat3 row8, beat4 row12. Snare on beat2+4 => rows 4,12. Kick on 1,3 => 0,8 plus syncopation.
    for bar in range(4):
        b=bar*16
        if style in ("verse","chorus","build"):
            for off in [0,8]:
                N(pat,b+off,CH_KICK,"C-4",I_KICK,vol=64)
            # extra kick syncopation in chorus
            if style=="chorus":
                N(pat,b+6,CH_KICK,"C-4",I_KICK,vol=52)
                N(pat,b+14,CH_KICK,"C-4",I_KICK,vol=52)
            if style=="build" and bar==3:
                for off in [0,4,8,12,14]:
                    N(pat,b+off,CH_KICK,"C-4",I_KICK,vol=60)
            for off in [4,12]:
                N(pat,b+off,CH_SNARE,"C-4",I_SNARE,vol=60)
            # hats: 8ths
            for i in range(8):
                off=i*2
                v=40 if i%2==0 else 28
                if style=="chorus": v+=8
                N(pat,b+off,CH_HAT,"C-4",I_HATC,vol=v)
            # open hat offbeat in chorus/build
            if style in ("chorus","build"):
                N(pat,b+14,CH_HAT,"C-4",I_HATO,vol=36)
            # 16th hats in build last bar
            if style=="build" and bar==3:
                for off in [1,3,5,7,9,11,13,15]:
                    N(pat,b+off,CH_HAT,"C-4",I_HATC,vol=24)
        elif style=="intro":
            N(pat,b+0,CH_KICK,"C-4",I_KICK,vol=58)
            N(pat,b+8,CH_KICK,"C-4",I_KICK,vol=50)
            N(pat,b+4,CH_SNARE,"C-4",I_SNARE,vol=44)
            N(pat,b+12,CH_SNARE,"C-4",I_SNARE,vol=44)
            for i in range(8):
                N(pat,b+i*2,CH_HAT,"C-4",I_HATC,vol=28 if i%2==0 else 20)
        elif style=="bridge":
            N(pat,b+0,CH_KICK,"C-4",I_KICK,vol=54)
            N(pat,b+8,CH_SNARE,"C-4",I_SNARE,vol=42)
            N(pat,b+4,CH_HAT,"C-4",I_HATC,vol=26)
            N(pat,b+12,CH_HAT,"C-4",I_HATC,vol=26)
            N(pat,b+14,CH_HAT,"C-4",I_HATO,vol=30)
        elif style=="fill":
            # P6 last bar snare roll via repeated notes
            pass

def add_arp(pat, mode="8th"):
    for bar,chord in enumerate(PROG[pat]):
        _r,arp,_p = CHORDS[chord]
        b=bar*16
        if mode=="8th":
            seq=[0,1,2,3,2,1,2,3]
            for i,idx in enumerate(seq):
                # pan slide left (0x04) on main arp
                N(pat,b+i*2,CH_ARP,arp[idx],I_PLUCK,vol=38)
        elif mode=="16th":
            seq=[0,1,2,3,2,1,2,3,0,1,2,3,2,1,2,3]
            for i,idx in enumerate(seq):
                N(pat,b+i,CH_ARP,arp[idx],I_PLUCK,vol=27)
        elif mode=="sparse":
            for i,idx in enumerate([0,2,3,2]):
                N(pat,b+i*4,CH_ARP,arp[idx],I_PLUCK,vol=34)
        elif mode=="off":
            pass
        # second arp channel counter in higher octave for chorus (CH_PADT with pluck, octave up? arp notes already... use +octave version)
        if mode=="16th":
            up=[n[:-1]+str(int(n[-1])+1) for n in arp]
            seq=[3,2,1,0,1,2,3,2]
            for i,idx in enumerate(seq):
                N(pat,b+i*2,CH_PADT,up[idx],I_PLUCK,vol=22)

# Lead motifs: list per pattern of (row, note, instr, vol, eff, par) plus portamento flags
# We'll define helper to place lead phrase
def lead_seq(pat, seq, instr=I_LEADSQ, ch=CH_LEAD):
    for item in seq:
        if len(item)==3:
            r,n,v=item; N(pat,r,ch,n,instr,vol=v)
        elif len(item)==4:
            r,n,v,mode=item
            if mode=="porta":
                C(pat,r,ch,note=n,eff=3,par=0x18)  # portamento, no instrument
            elif mode.startswith("arp"):
                # arp param
                par=int(mode[3:],16) if len(mode)>3 else 0x37
                N(pat,r,ch,n,instr,vol=v,eff=0,par=par)
            elif mode=="volslideup":
                N(pat,r,ch,n,instr,vol=v,eff=10,par=0x30)
            else:
                N(pat,r,ch,n,instr,vol=v)

# P0 Intro lead: motif A sparse (rows)
lead_seq(0, [
 (0,"A-4",52),(4,"C-5",52),(8,"E-5",54),(12,"D-5",50),
 (16,"C-5",52),(20,"A-4",48),(24,"G-4",48),(28,"A-4",50),
 (32,"A-4",52),(36,"C-5",52),(40,"F-5",54),(44,"E-5",50),  # F bar (F5=66, use F-5)
 (48,"G-4",50),(52,"B-4",52),(56,"D-5",54),(60,"B-4",50),
])
# check F-5 note name valid: F-5 should parse. B-4 etc ok.
# P1 VerseA lead
lead_seq(1, [
 (0,"A-4",54),(2,"C-5",54),(4,"E-5",56),(8,"D-5",52),(12,"C-5",52),
 (16,"A-4",52),(20,"C-5",54),(24,"F-5",56),(28,"E-5",52),
 (32,"E-5",52),(36,"G-4",50),(40,"C-5",54),(44,"B-4",50),
 (48,"D-5",54),(52,"B-4",50),(56,"G-4",52),(60,"A-4",54),
])
# P2 VerseB lead (higher, answer)
lead_seq(2, [
 (0,"E-5",56),(4,"G-5",56),(8,"A-5",58),(12,"G-5",54),
 (16,"F-5",54),(20,"A-5",56),(24,"G-5",52),(28,"E-5",52),
 (32,"E-5",54),(36,"D-5",52),(40,"C-5",52),(44,"D-5",54),
 (48,"G#4",54),(52,"B-4",54),(56,"E-5",56),(60,"D-5",52),
])
# P3 Chorus lead (LeadSaw)
lead_seq(3, [
 (0,"A-5",64),(4,"G-5",62),(8,"E-5",64),(12,"D-5",60),
 (16,"C-5",62),(20,"E-5",64),(24,"A-5",64),(28,"G-5",62),
 (32,"F-5",62),(36,"A-5",64),(40,"G-5",60),(44,"F-5",60),
 (48,"G#4",62),(52,"B-4",62),(56,"E-5",64),(60,"G#4",60),
], instr=I_LEADSAW)
# P4 VerseA2 lead variation (8ths, with portamento slides)
lead_seq(4, [
 (0,"A-4",54),(4,"C-5",56),(8,"E-5",56),(12,"C-5",52),
 (16,"A-4",52),(24,"F-5",56),(28,"E-5",56,"porta"),
 (32,"G-4",52),(36,"E-4",50),(40,"C-5",54),(44,"D-5",52),
 (48,"B-4",52),(52,"D-5",54),(56,"G-4",52),(60,"A-4",54),
])
# P5 Bridge lead sparse long notes (LeadSq, with echo ghosts added later)
lead_seq(5, [
 (0,"A-4",50),(8,"F-4",48),
 (16,"E-5",54),(24,"C-5",50),
 (32,"F-5",52),(40,"A-4",50),
 (48,"G#4",52),(56,"E-4",48),
])
# P6 Build lead rising
lead_seq(6, [
 (0,"A-4",54),(4,"C-5",54),(8,"E-5",56),(12,"A-5",56),
 (16,"G-5",54),(20,"E-5",54),(24,"D-5",52),(28,"E-5",54),
 (32,"F-5",54),(36,"E-5",52),(40,"D-5",52),(44,"C-5",52),
 (48,"B-4",54),(52,"D-5",54),(56,"G#4",56),(58,"B-4",56),(60,"E-5",58),
])
# P7 Final chorus lead (LeadSaw) - ends resolving to A
lead_seq(7, [
 (0,"A-5",64),(4,"G-5",62),(8,"E-5",64),(12,"D-5",60),
 (16,"F-5",62),(20,"A-5",64),(24,"G-5",62),(28,"F-5",60),
 (32,"E-5",64),(36,"C-5",62),(40,"D-5",62),(44,"E-5",64),
 (48,"A-4",62),(52,"C-5",62),(56,"E-5",64),(60,"A-4",60),
], instr=I_LEADSAW)

# Lead harmony ch1: octave below in choruses, counter in verses (quiet)
for pat in [3,7]:
    # harmony: play same rhythm octave low (A-4 etc) at lower vol, LeadSq
    # derive from lead seq above manually: use notes list
    harm={3:[(0,"A-4",40),(8,"E-4",40),(16,"C-4",40),(24,"A-4",42),(32,"F-4",40),(40,"G-4",40),(48,"E-4",40),(56,"B-3",38)],
            7:[(0,"A-4",40),(8,"E-4",40),(16,"F-4",40),(24,"G-4",40),(32,"E-4",40),(40,"D-4",40),(48,"A-4",40),(56,"E-4",40)]}[pat]
    lead_seq(pat, harm, instr=I_LEADSQ, ch=CH_LEAD2)
# Verse harmony sparse thirds
lead_seq(1, [(0,"C-5",36),(16,"F-4",34),(32,"E-4",34),(48,"D-4",34)], instr=I_LEADSQ, ch=CH_LEAD2)
lead_seq(2, [(0,"C-5",36),(16,"F-4",34),(32,"C-5",34),(48,"B-3",34)], instr=I_LEADSQ, ch=CH_LEAD2)

# Arp assignments
add_arp(0,"sparse")
add_arp(1,"8th")
add_arp(2,"8th")
add_arp(3,"16th")
add_arp(4,"8th")
add_arp(5,"off")
add_arp(6,"8th")
add_arp(7,"16th")

# Bass + drums assignments
add_bass(0,"intro"); add_drums(0,"intro")
add_bass(1,"verse"); add_drums(1,"verse")
add_bass(2,"verse"); add_drums(2,"verse")
add_bass(3,"chorus"); add_drums(3,"chorus")
add_bass(4,"verse"); add_drums(4,"verse")
add_bass(5,"bridge"); add_drums(5,"bridge")
add_bass(6,"build"); add_drums(6,"build")
add_bass(7,"chorus"); add_drums(7,"chorus")

# Bridge pads: triad per bar on ch3/10/11 (Pad instr), whole bar
for bar,chord in enumerate(PROG[5]):
    _r,_a,pad = CHORDS[chord]
    b=bar*16
    N(5,b,CH_PAD,pad[0],I_PAD,vol=50)
    N(5,b,CH_PADM,pad[1],I_PAD,vol=50)
    N(5,b,CH_PADT,pad[2],I_PAD,vol=50)
# Echo ghosts in bridge: delayed notes on ch1 (LeadSq) using note delay EDx (effect14 par 0xD? delay 2 ticks?) and volume
# Ghosts: same pitches as lead but 8 rows later, quiet, delayed by 3 ticks
echo_notes=[(8,"A-4"),(20,"E-5"),(36,"F-5"),(52,"G#4")]
for (r,n) in echo_notes:
    # delayed ghost: sounds 3 ticks late (half row), quiet
    C(5,r,CH_LEAD2,note=n,instr=I_LEADSQ,vol=28,eff=14,par=0xD3)

# Intro pad hints: quiet pad root notes in P0 bars 2,3 on CH_PAD (single note, not triad - ok as bass harmony)
N(0,32,CH_PAD,"F-3",I_PAD,vol=36)
N(0,48,CH_PAD,"G-3",I_PAD,vol=36)

# Riser in P6: start at bar2 row32? Riser sample 1.5s = 16 rows (16*0.09375=1.5). Place at row 32 (bar2) so it ends at row48 bar3 start? Actually build: riser over bars 2-3 (32 rows =3s) too long. Place riser at row 48 (last bar) ending at loop? No P6 riser should lead into P7. Place at row 48, lasts 16 rows -> ends exactly at end of P6 (row64) -> into P7. Good. Also second riser? One is enough, plus pitch bend on tom?
N(6,48,CH_FX,"C-4",I_RISER,vol=52)
# Tom fills: P2 end, P5 end, P6 last bar
N(2,60,CH_FX,"C-4",I_TOM,vol=48)
N(2,62,CH_FX,"C-4",I_TOM,vol=40)
N(5,60,CH_FX,"C-4",I_TOM,vol=44)
N(6,60,CH_FX,"C-4",I_TOM,vol=50)
N(6,62,CH_FX,"C-4",I_TOM,vol=44)
N(0,60,CH_FX,"C-4",I_TOM,vol=36)
# P3/P7 crash? Open hats already. Add tom at chorus bar ends
N(3,60,CH_FX,"C-4",I_TOM,vol=46)
N(7,60,CH_FX,"C-4",I_TOM,vol=46)

# Arpeggio effect on lead in P4? Add arp to a lead note: P4 row0 A-4 with arp 0x37 (A C E) as sparkle - but lead note already there, adding effect would change pitch sequence. Instead add arp on CH_PADT in P4 bar0? Simpler: add a dedicated arp lead phrase on CH_LEAD2 in P0 with arp effect
N(0,0,CH_LEAD2,"A-4",I_LEADSQ,vol=38,eff=0,par=0x37)
N(0,16,CH_LEAD2,"F-4",I_LEADSQ,vol=38,eff=0,par=0x37)
# Pan slide on lead: P6 lead notes pan right then left? Add pan slide effect to a couple lead notes (replace? need to add cell - already occupied. Instead add pan slide to arp channel notes in P6: modify? Cells already added; adding again would overwrite. We'll add pan slide on FX riser channel? Riser pan slide:
C(6,52,CH_FX,eff=8,par=0x10)  # pan right slide over riser
C(6,56,CH_FX,eff=8,par=0x01)  # pan left
# Volume slide swell on bridge pad? Add vol slide up on pad root bar0
C(5,4,CH_PAD,eff=10,par=0x10)  # vol slide up small
# Portamento extra: P3 lead slide E5->? Add porta note at row 60 in P3: G#4 porta from E5 (row56) - row60 already has G#4 note, convert: overwrite with porta
C(3,60,CH_LEAD,note="G#4",eff=3,par=0x20)  # no instrument -> porta (overwrites previous cell in batch order? cells list order: later overwrites earlier? Need ensure batch order: this cell added after, FT2 batch sequential, last wins. Good.)
# Same P7 row60 A-4 porta from E5
C(7,60,CH_LEAD,note="A-4",eff=3,par=0x20)
# Pitch bend up on P6 tom? Add bend to riser? Riser already sweeps. Add pitch slide on bass last bar P6: bend up root?
# (bass pitch bend removed to keep note attack)
# Note-off gating for bridge pads: gate pad notes at row+12 with EC? Note off effect must be on note cell itself (ECx on triggering cell gates after x ticks). Our pad notes have no effect; sample is 2.2s long, bar is 1.5s, so pad would ring into next bar overlapping next chord - actually pad env release at 1.7s, bar 1.5s, overlap 0.2s - messy. Add note-off to pad trigger cells: need to overwrite those cells with EC5 (off after 5 ticks = ~0.78 row? Tick = row/6, 5 ticks = 0.83 rows - too short. EC max? param low nibble 0-5? In XM ECx x=0-5 ticks only within row. That can't gate whole bar. Alternative: pad sample shorter: 1.4s fits bar. Our pad 2.2s too long. We'll accept overlap as lush pad (release fade will crossfade). Or retrigger pad every 8 rows: add second pad notes at bar+8 same chord (retrigger). Do that:
for bar,chord in enumerate(PROG[5]):
    _r,_a,pad = CHORDS[chord]
    b=bar*16+8
    N(5,b,CH_PAD,pad[0],I_PAD,vol=36)
    N(5,b,CH_PADM,pad[1],I_PAD,vol=36)
    N(5,b,CH_PADT,pad[2],I_PAD,vol=36)

# Check for duplicate cells (same pat,row,ch multiple times) - report
from collections import Counter
cnt=Counter((c["pattern"],c["row"],c["channel"]) for c in cells)
dups=[k for k,v in cnt.items() if v>1]
print(f"total cells {len(cells)} dups {len(dups)}")
for k in dups[:30]:
    print(" dup",k, [c for c in cells if (c["pattern"],c["row"],c["channel"])==k])

for c in cells:
    calls.append(("pattern_set_cell", c))
calls.append(("module_save", {"path":"/workspace/work/tune_final.xm", "format":"xm"}))
batch(calls)
print("built tune_final")
