#!/usr/bin/env python3
"""Build 'NEON KEYGEN // Am' XM via ft2 batch tool.
Channels (8):
 0 lead sq (inst1)
 1 harmony delayed sq (inst2)
 2 bass tri (inst3)
 3 pluck (inst4)
 4 arp pulse25 (inst5)
 5 sparkle pluck2 (inst6)
 6 kick (inst7) + toms? kick only; closed hat rows between? shared: kick priority, scratch glitch sparse
 7 noise (inst8 hat/snare, inst9 snare noise+tone)
Instruments:
 1 sq lead, 2 sq soft echo (rel -39), 3 bass (rel -39), 4 pluck, 5 pulse arp, 6 sparkle, 7 kick, 8 noise, 9 snare
Volume column: raw 16..80 = 0..64. Always use 80 for full unless noted. Never volume=64 (=48).
"""
import json, base64, math, subprocess, sys
import numpy as np

SR = 8363
WORK = "/workspace/work"

# ---------- helpers ----------
NAMES_LIST = ['C-','C#','D-','D#','E-','F-','F#','G-','G#','A-','A#','B-']
def n2m(name):
    # "C-4" "F#3" "A-2"
    pc = NAMES_LIST.index(name[:2]); octv = int(name[2:]); return (octv+1)*12+pc
def m2n(m):
    return NAMES_LIST[m % 12] + str(m//12 - 1)
def freq(m): return 440.0 * 2**((m-69)/12)

def to_pcm16(a):
    a = np.clip(a, -1.0, 1.0)
    return base64.b64encode((a*32767).astype('<i2').tobytes()).decode()

def cycle_wave(kind, n=64):
    x = np.arange(n)/n
    if kind == 'pulse50':
        y = np.where(x<0.5, 1.0, -1.0)
    elif kind == 'pulse25':
        y = np.where(x<0.25, 1.0, -1.0/3.0)
    elif kind == 'pulse125':
        # narrower, brighter? keep DC somewhat? XM fine. Use pulse 12.5% with compens.
        y = np.where(x<0.125, 1.0, -0.125/0.875)
    elif kind == 'tri':
        y = 2*np.abs(2*x-1)-1  # triangle (-1..1 inverted? shape fine)
        # tri from -1 at 0 to 1 at .5: 1-4*abs(round(x-0.25)-(x-0.25)) simpler below
        y = 1 - 4*np.abs(np.round(x-0.25)-(x-0.25))
    elif kind == 'saw_soft':
        y = 2*x-1
    else:
        raise ValueError(kind)
    # circular smoothing [1,2,1]/4 once (twice for pulse50 lead to tame harshness slightly)
    passes = 2 if kind=='pulse50' else (2 if kind=='tri' else 1)
    for _ in range(passes):
        y = (np.roll(y,1)+2*y+np.roll(y,-1))/4.0
    m = np.max(np.abs(y)) or 1
    return (y/m*0.88).astype(float)

def lowpass_fft(sig, sr, cutoff, order_roll=1.0):
    # zero-phase FFT lowpass with smooth rolloff
    S = np.fft.rfft(sig); fr = np.fft.rfftfreq(len(sig), 1/sr)
    gain = 1.0/np.sqrt(1.0+(fr/max(cutoff,1.0))**(2*4))  # 4th order butter-ish magnitude
    return np.fft.irfft(S*gain, len(sig))

def pluck_sample(midi_ref=60, bright=5200.0, dur=1.67, partials=((1,1.0,3.4),(2,0.48,5.6),(3,0.27,8.2),(4,0.15,11.5),(5,0.08,15.0)), noise_amt=0.12):
    N = int(SR*dur); t = np.arange(N)/SR; f = freq(midi_ref)
    y = np.zeros(N)
    for k,a,d in partials:
        y += a*np.sin(2*np.pi*f*k*t + 0.0)*np.exp(-t*d)
    # pick noise attack
    rng = np.random.default_rng(1234 if bright>4000 else 777)
    nz = rng.standard_normal(N)*np.exp(-t*55.0)*noise_amt
    y = y+nz
    y = lowpass_fft(y, SR, bright)
    # gentle attack smoothing 1ms to avoid click, fade last 60ms
    atk = int(SR*0.002); y[:atk] *= np.linspace(0,1,atk)
    y[-int(SR*0.06):] *= np.linspace(1,0,int(SR*0.06))
    y = y/(np.max(np.abs(y)) or 1)*0.92
    return y

def kick_sample():
    N = int(SR*0.24); t=np.arange(N)/SR
    f = 130*np.exp(-t*32)+43
    ph = 2*np.pi*np.cumsum(f)/SR
    y = np.sin(ph)*np.exp(-t*11.5)
    click = np.zeros(N); cn=int(SR*0.006); rng=np.random.default_rng(42)
    click[:cn] = rng.standard_normal(cn)*np.exp(-np.arange(cn)/(SR*0.0015))*0.5
    y = y+click
    y = lowpass_fft(y, SR, 2800)
    y = y/(np.max(np.abs(y)) or 1)*0.97
    # ensure tail near zero
    y[-200:] *= np.linspace(1,0,200)
    return y

def noise_sample(dur=0.55, seed=2024):
    N=int(SR*dur); rng=np.random.default_rng(seed)
    w = rng.standard_normal(N)
    # highpass via diff blend + slight lowpass smoothing circular? linear
    y = w - np.convolve(w, np.ones(9)/9, mode='same')  # crude HP
    y = np.convolve(y, [0.25,0.5,0.25], mode='same')
    y *= np.exp(-np.arange(N)/SR*2.2)  # mild natural decay; hats gated by EC anyway
    y = y/(np.max(np.abs(y)) or 1)*0.9
    return y

def snare_sample():
    N=int(SR*0.32); t=np.arange(N)/SR; rng=np.random.default_rng(99)
    tone = 0.55*np.sin(2*np.pi*186*t)*np.exp(-t*22)+0.3*np.sin(2*np.pi*330*t)*np.exp(-t*30)
    nz = rng.standard_normal(N); nz = nz-np.convolve(nz, np.ones(7)/7, mode='same')
    nz = nz*np.exp(-t*14)*0.85
    y=tone+nz
    y = lowpass_fft(y, SR, 6500)
    y = y/(np.max(np.abs(y)) or 1)*0.95
    y[-200:] *= np.linspace(1,0,200)
    return y

# ---------- music data ----------
BPM=140; SPEED=6
# chords per bar (16 bars A? We'll build patterns of 4 bars each)
# Section bars:
A_BARS = [('Am',57),('F',53),('C',48),('G',55)]*2            # patterns 0,1 (bars 0-7)
Bpre_BARS = [('Am',57),('F',53),('Dm',50),('E',52)]*2        # patterns 2,3 (bars 8-15)
B_BARS = [('A',57),('F',53),('C',48),('G',55),
          ('A',57),('F',53),('D',50),('E',52)]               # patterns 4,5 (bars 16-23)  A here Am implied (chord tones below use minor)
C_BARS = [('Am',57),('E',52),('Am',57),('E',52),
          ('F',53),('E',52),('Am',57),('G',55)]              # patterns 6,7 (bars 24-31) tension
ALL_SECTIONS = [A_BARS[:4], A_BARS[4:], Bpre_BARS[:4], Bpre_BARS[4:], B_BARS[:4], B_BARS[4:], C_BARS[:4], C_BARS[4:]]
# bar names list per pattern p: bars 4p..4p+3

# chord tones (midi pitch classes offsets from root midi given as A2 etc? root arg above is root note midi: Am root 57=A3? Wait m2n(57)=A-3. Use root_midi as given)
# chord tone sets semitone offsets
CHORD_OFF = {
 'Am':[0,3,7,12,15], 'A':[0,3,7,12,15],
 'F':[0,4,7,12,16], 'C':[0,4,7,12,16], 'G':[0,4,7,12,16],
 'Dm':[0,3,7,12,15], 'D':[0,3,7,12,15], 'E':[0,4,8,11,14],  # E major: 0,4,7? use 0,4,8(aug color/harmonic) +11(B),14(F#).. keep E: G# B
}
# fix E set:
CHORD_OFF['E']=[0,4,7,11,14]
BASSROOT = {'Am':33,'A':33,'F':29,'C':36,'G':31,'Dm':26,'D':26,'E':28}  # midi A1=33 etc. m2n: 33->A-1, 29 F-1, 36 C-2, 31 G-1, 26 D-1, 28 E-1

# Lead A theme (64 sixteenths = 4 bars), None for rest? Values midi or None
A_THEME = [57,None,59,60, 64,None,62,60, 59,None,57,None, 55,None,52,None,
           57,None,59,60, 64,None,67,64, 62,None,60,62, 59,None,None,None,
           57,None,59,60, 64,None,62,60, 59,None,57,None, 55,None,52,None,
           62,None,60,59, 57,None,59,60, 62,None,64,None, 65,None,64,62]
# pattern1 variant: transpose theme +12? keep octave, change ending approach
A_THEMEVAR = [57,None,59,60, 64,None,62,60, 59,None,57,None, 60,None,62,None,
              64,None,62,60, 62,None,59,None, 57,None,59,62, 60,None,None,None,
              65,None,64,62, 60,None,62,64, 62,None,60,59, 57,None,59,None,
              60,None,62,64, 67,None,64,62, 64,None,62,60, 59,None,57,None]
# B-pre spine lead (pattern2 bars) sparse long notes: list of (step, midi, len_steps)
B_LEAD_EVENTS = {
 2: [(0,69,6),(6,67,2),(8,69,6),(14,64,2),(16,65,6),(22,64,2),(24,67,10),(34,69,2),(36,67,4),(40,65,4),(44,64,4),(48,67,6),(54,66,2),(56,67,6),(62,68,2)],
 3: [(0,69,6),(6,67,2),(8,69,6),(14,64,2),(16,65,6),(22,64,2),(24,67,10),(34,69,2),(36,71,4),(40,72,4),(44,71,4),(48,69,6),(54,67,2),(56,64,10)],
 4: [(0,69,3),(3,72,3),(6,76,6),(12,79,4),(16,76,6),(22,72,2),(24,69,6),(30,67,2),(32,69,3),(35,72,3),(38,76,6),(44,74,4),(48,72,6),(54,71,2),(56,69,8)],
 5: [(0,69,3),(3,72,3),(6,76,6),(12,81,4),(16,79,6),(22,76,2),(24,76,3),(27,74,3),(30,72,6),(36,74,2),(38,71,2),(40,72,3),(43,74,3),(46,76,6),(52,79,4),(56,76,4),(60,74,2),(62,71,2)],
 6: [(0,76,8),(8,74,4),(12,71,4),(16,76,8),(24,79,8),(32,76,8),(40,74,4),(44,71,4),(48,69,12),(60,68,4)],
 7: [(0,76,8),(8,79,4),(12,81,4),(16,79,8),(24,76,8),(32,74,12),(44,72,4),(48,71,12),(60,71,4)],
}
# Pluck melody patterns 2-7 (B-pre/B/C): 16th steps midi
def steps_dict(d): return d
B_PLUCK = {
 2: {0:69,4:72,8:76,12:72, 16:65,20:69,24:72,28:69, 32:67,36:71,40:74,44:71, 48:64,52:67,56:71,60:67},
 3: {0:69,4:72,8:76,12:79, 16:77,20:76,24:72,28:69, 32:74,36:71,40:69,44:67, 48:64,52:67,56:68,60:71},
 4: {0:81,4:79,8:76,12:72, 16:77,20:76,24:72,28:69, 32:76,36:74,40:72,44:69, 48:79,52:76,56:74,60:71},
 5: {0:81,4:79,8:76,12:81, 16:79,20:77,24:76,28:72, 32:79,36:76,40:74,44:71, 48:76,52:74,56:72,60:76},
 6: {0:76,4:79,8:81,12:79, 16:80,20:79,24:76,28:71, 32:76,36:79,40:81,44:79, 48:79,52:76,56:71,60:68},
 7: {0:76,4:79,8:81,12:84, 16:81,20:79,24:76,28:74, 32:81,36:79,40:76,44:72, 48:71,52:74,56:76,60:79},
}

def bass_line(bar_name):
    """64 steps? per bar 16 steps -> return list len16 midi/None"""
    r = BASSROOT[bar_name]
    # default driving 8ths: steps 0,2,4,... root, with approach
    # pattern per chord type
    steps=[None]*16
    oct_up = r+12
    seq = [r,None,r,None, r,None,r,None, r,None,r,None, r,None,oct_up,None]  # 8ths
    # variation final bar handled externally
    return seq

def kick_steps(section_pat):
    s=set()
    for bar in range(4):
        b=bar*16
        if section_pat<=1:
            s |= {b+0,b+7,b+8}
            if bar==3: s.add(b+14)
        elif section_pat<=3:
            s |= {b+0,b+7,b+8,b+10}
        elif section_pat<=5:
            s |= {b+0,b+6,b+8,b+10}
            if bar>=2: s.add(b+14)
        else:
            s |= {b+0,b+8}
            if bar==1: s.add(b+10)
            if bar==3: s |= {b+6,b+14}
    return s

def snare_steps(section_pat):
    s=set()
    for bar in range(4):
        b=bar*16
        s |= {b+4,b+12}
        if section_pat>=6 and bar==3: s.add(b+15)
    return s

def hat_steps(section_pat):
    # returns dict step->(type, volraw) type 'c' closed (EC2), 'o' open
    d={}
    for bar in range(4):
        b=bar*16
        for st in range(16):
            if section_pat<=1:
                if st%4==2: d[b+st]=('o',40)
                elif st%2==0: d[b+st]=('c',32)
            elif section_pat<=3:
                if st%4==2: d[b+st]=('o',42)
                elif st%2==0: d[b+st]=('c',33)
                elif st in (7,15): d[b+st]=('c',24)
            elif section_pat<=5:
                if st%4==2: d[b+st]=('o',43)
                else: d[b+st]=('c',30 if st%2==0 else 26)
            else:
                if st%8==4: d[b+st]=('o',40)
                elif st%4==0: d[b+st]=('c',30)
    return d

# ---------- build calls ----------
calls=[]
def add(tool, **args): calls.append({"name":tool,"arguments":args})

add("module_new", channels=8, name="NEON KEYGEN")
add("song_set", bpm=BPM, speed=SPEED, length=8, loop_start=0)

SAMP_DIR = "/workspace/work/samples"
# (inst, name, file, sample_set meta)  -- looped cycles: 1024 samples = 16 cycles; rel=-41 tunes C-4 note to pitch (8-bit load, measured)
samples_def = [
 (1,"LEAD SQ", "lead.wav", {"relative_note":12,"volume":40,"panning":128,"loop_start":0,"loop_length":64,"flags":1}),
 (2,"ECHO SQ", "lead.wav", {"relative_note":12,"volume":22,"panning":176,"loop_start":0,"loop_length":64,"flags":1}),
 (3,"BASS TRI", "bass.wav", {"relative_note":12,"volume":32,"panning":128,"loop_start":0,"loop_length":64,"flags":1}),
 (4,"PLUCK", "pluck.wav", {"relative_note":0,"finetune":6,"volume":44,"panning":112}),
 (5,"ARP P25", "arp.wav", {"relative_note":12,"volume":32,"panning":96,"loop_start":0,"loop_length":64,"flags":1}),
 (6,"SPARKLE", "sparkle.wav", {"relative_note":-12,"finetune":2,"volume":36,"panning":150}),
 (7,"KICK", "kick.wav", {"relative_note":0,"finetune":-90,"volume":44,"panning":128}),
 (8,"NOISE HAT", "noise.wav", {"relative_note":0,"finetune":-90,"volume":48,"panning":128}),
 (9,"SNARE", "snare.wav", {"relative_note":0,"finetune":-90,"volume":42,"panning":128}),
]
for inst, iname, fname, meta in samples_def:
    add("sample_load", path=f"{SAMP_DIR}/{fname}", instrument=inst, sample=0)
    add("instrument_set", instrument=inst, name=iname)
    sm = {"instrument":inst,"sample":0}
    sm.update(meta)
    add("sample_set", **sm)

for pat in range(8):
    add("pattern_set_length", pattern=pat, rows=64)
    add("order_set", position=pat, pattern=pat)

# cell helper (adds to calls)
def cell(pat,row,ch,note=None,inst=None,vol=None,eff=None,ep=None):
    a={"pattern":pat,"row":row,"channel":ch}
    if note is not None: a["note"]=note
    if inst is not None: a["instrument"]=inst
    if vol is not None: a["volume"]=vol
    if eff is not None: a["effect"]=eff
    if ep is not None: a["effect_param"]=ep
    add("pattern_set_cell", **a)

V = 64  # full-ish (48/64) for headroom under trusted renderer
def Vv(v): return 16+int(round(v*0.75))  # scaled for headroom

# Lead echo/delay channel helper state: list of (pat,row,midi)
echo_queue=[]

def place_lead(pat, row, midi, vol=V, cutoff_steps=None, glide_from=None):
    """place lead note; optionally cutoff after cutoff_steps via EC2 on separate row cell if free.
       glide_from unused (we use plain attacks). Add echo queue note delayed +3 steps if fits."""
    cell(pat,row,0,note=m2n(midi),inst=1,vol=vol)
    if cutoff_steps is not None:
        crow=row+cutoff_steps
        if crow<64:
            cell(pat,crow,0,eff=0xE,ep=0xC2)
    if row+3<64:
        echo_queue.append((pat,row+3,midi))

def finalize_echoes():
    for pat,row,midi in echo_queue:
        cell(pat,row,1,note=m2n(midi),inst=2,vol=Vv(30))
        if row+1<64:
            cell(pat,row+1,1,eff=0xE,ep=0xC2)

# Arp occupied rows per pattern to avoid sparkle collisions: compute later as set
arp_rows={p:set() for p in range(8)}

for pat in range(8):
    bars = ALL_SECTIONS[pat]
    kicks=kick_steps(pat); snares=snare_steps(pat); hats=hat_steps(pat)
    # drums: kick on ch6 inst7, hats/snare ch7 (snare overrides hat)
    for s in kicks:
        cell(pat,s,6,note="C-4",inst=7,vol=V)
    for s,(typ,vol) in hats.items():
        if s in snares: continue
        if typ=='c':
            cell(pat,s,7,note="C-6",inst=8,vol=vol,eff=0xE,ep=0xC2)
        else:
            cell(pat,s,7,note="C-6",inst=8,vol=vol,eff=0xE,ep=0xC7)
    for s in snares:
        cell(pat,s,7,note="C-5",inst=9,vol=Vv(58))
    # bass
    for bi,(bname, rootm) in enumerate(bars):
        seq=bass_line(bname)
        # section developments
        if pat>=6:
            # sparser halftime-ish: 0 and 8 only + approach 14
            seq=[None]*16; r=BASSROOT[bname]; seq[0]=r; seq[8]=r; seq[14]=r+ (7 if bname!='E' else 8)
        elif pat>=2:
            # add octave hop at step 12
            seq=list(seq); seq[12]=BASSROOT[bname]+12
        if pat in (1,3,5,7) and bi==3:
            # turnaround approach last bar: steps 12,13,14,15 chromatic up to next section root (A or E etc) - simple scale climb
            r=BASSROOT[bname]
            seq=list(seq); seq[12]=r+7; seq[13]=r+9; seq[14]=r+10; seq[15]=r+11
        for st,m in enumerate(seq):
            if m is not None:
                row=bi*16+st
                cell(pat,row,2,note=m2n(m),inst=3,vol=Vv(56))
                # gate: cut 2 steps later unless next bass note sooner (2 steps spacing default)
                if pat<6 and row+2<64:
                    cell(pat,row+2,2,eff=0xE,ep=0xC2)
    # ARP (sections >=2 patterns 2..5 only? Actually pat>=2) pattern per bar: 16ths chord cycle with octave flips
    if pat>=2:
        cyc=[0,1,2,3,2,1, 0,1,2,3,2,1, 0,2,1,3]  # indices into chord tones extended
        for bi,(bname,rootm) in enumerate(bars):
            offs=CHORD_OFF[bname]
            tones=[rootm+o for o in offs]  # rootm ~53-57 -> tones ~53-72
            for st in range(16):
                row=bi*16+st
                if pat>=4 and st%2==1 and st not in (7,15):
                    pass  # play all 16ths in B too but with accent pattern below
                idx=cyc[st]
                m=tones[idx % len(tones)]
                if st>=8: m+=0  # keep register; octave flip on idx 3 already +12 in offs
                if pat==5 and row>=52:
                    continue
                vol = Vv(36) if st%4==0 else (Vv(26) if st%2==0 else Vv(20))
                cell(pat,row,4,note=m2n(m),inst=5,vol=vol)
                arp_rows[pat].add(row)
                if row+1<64:
                    cell(pat,row+1,4,eff=0xE,ep=0xC2)
    # LEAD / PLUCK / SPARKLE per section
    if pat==0:
        for st,m in enumerate(A_THEME):
            if m is not None:
                cut = 1 if (st % 16 == 4) else None
                place_lead(pat, st, m, vol=V, cutoff_steps=cut)
                # pluck doubles lead sparse on chord roots every 8 steps offset 4
        for st in range(0,64,8):
            # pluck accent: chord tone from current bar
            bar=bars[st//16]; offs=CHORD_OFF[bar[0]]
            m=bar[1]+offs[(st//8)%len(offs)]+12
            if st != 0:
                cell(pat,st+4,3,note=m2n(m),inst=4,vol=Vv(40))
        # sparkle sparse
        for st in (28,60):
            bar=bars[st//16]; m=bar[1]+24
            cell(pat,st,5,note=m2n(m),inst=6,vol=Vv(34))
    elif pat==1:
        for st,m in enumerate(A_THEMEVAR):
            if m is not None:
                place_lead(pat, st, m, vol=V)
        for st in range(0,64,8):
            bar=bars[st//16]; offs=CHORD_OFF[bar[0]]
            m=bar[1]+offs[(st//8+1)%len(offs)]+12
            if st != 0:
                cell(pat,st+4,3,note=m2n(m),inst=4,vol=Vv(42))
        for st in (12,28,44,60):
            bar=bars[st//16]; m=bar[1]+24+ (7 if st in (28,60) else 0)
            cell(pat,st,5,note=m2n(m),inst=6,vol=Vv(36))
        # bridge out: descending lead fill last 4 steps already in theme; add sparkle run steps 56-63? keep theme
    elif pat in (2,3):
        for (st,m,length) in B_LEAD_EVENTS[pat]:
            # long notes: cut after length steps (if length<6) else sustain (looped sq) - we cut with EC2 at end for phrasing on len>=6 also? Use cut for len 6/10 to articulate next
            place_lead(pat, st, m, vol=V, cutoff_steps=(length if length<=4 else None))
            if length>4:
                cell(pat, st+length-1,0,eff=0xE,ep=0xC2) if (length>4 and st+length<64) else (cell(pat, st+length,0,eff=0xE,ep=0xC2) if st+length<64 else None)
        for st,m in B_PLUCK[pat].items():
            cell(pat,st,3,note=m2n(m),inst=4,vol=Vv(42))
            if st not in arp_rows[pat]:
                cell(pat,st,5,note=m2n(m+12),inst=6,vol=Vv(30))
    elif pat in (4,5):
        for (st,m,length) in B_LEAD_EVENTS[pat]:
            place_lead(pat, st, m, vol=V, cutoff_steps=(length if length<=4 else None))
            if length>4 and st+length<64:
                cell(pat, st+length-1,0,eff=0xE,ep=0xC2)
        for st,m in B_PLUCK[pat].items():
            cell(pat,st,3,note=m2n(m),inst=4,vol=Vv(44))
            if st not in arp_rows[pat]:
                cell(pat,st,5,note=m2n(m+12),inst=6,vol=Vv(32))
        if pat==5:
            # run at steps 56.. handled in lead events; extra sparkle octave ping at 48
            cell(pat,48,5,note=m2n(88),inst=6,vol=Vv(36))
    else:  # 6,7 C tension: lead long, pluck motif, no arp rows (arp_rows empty) so sparkle mirrors pluck
        for (st,m,length) in B_LEAD_EVENTS[pat]:
            place_lead(pat, st, m, vol=V, cutoff_steps=None)
            if length>4 and st+length<64:
                cell(pat, st+length-1,0,eff=0xE,ep=0xC2)
            elif st+length<64:
                cell(pat, st+length,0,eff=0xE,ep=0xC2)
        for st,m in B_PLUCK[pat].items():
            cell(pat,st,3,note=m2n(m),inst=4,vol=Vv(44))
            cell(pat,st,5,note=m2n(m+12),inst=6,vol=Vv(30))
        if pat==7:
            # final steps: lead cut at 60 event len4 ends at 64 clean; add sparkle at 62? avoid over lead? ch5
            cell(pat,62,5,note=m2n(83),inst=6,vol=Vv(34))

finalize_echoes()

open(f"{WORK}/build_batch.json","w").write(json.dumps(calls))
print(f"calls={len(calls)}")
# summary stats per pattern notes
from collections import Counter
c=Counter()
for it in calls:
    if it["name"]=="pattern_set_cell" and "note" in it["arguments"]:
        c[it["arguments"]["channel"]]+=1
print(c)
