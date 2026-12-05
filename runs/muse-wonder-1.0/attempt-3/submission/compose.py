#!/usr/bin/env python3
"""NEON LICENCE - original keygen tune, A minor, 145 BPM speed 6, 12 patterns x64 rows, 10 channels.
All instruments are one-shot samples synthesized at SR=8363 (XM unity rate at C-5, relative_note=0),
so every pattern note plays its true equal-tempered pitch x (sample length scales inversely? No -
sample CONTENT is at C-5 reference freq 523.25 Hz; transposition resamples it, preserving baked
pitch-envelope ratios (kick/sweep/arp-gliss) and baked decay shapes).
Envelopes unavailable -> all shaping baked into samples. ECx cuts + volume column (vol-16 scaling) used.
"""
import json, base64, subprocess, struct, os
import numpy as np

SR = 8363
OUT_XM = "/workspace/work/tune_draft.xm"
OUT_WAV = "/workspace/work/tune_draft.wav"
BPM = 145; SPEED = 6
NCH = 10
rng = np.random.default_rng(20261203)

def b64(arr):
    return base64.b64encode(np.clip(arr, -32768, 32767).astype('<i2').tobytes()).decode()

def hz(note):  # pattern note int -> Hz (A-4=58 -> 440)
    return 440.0 * 2 ** ((note - 58) / 12.0)

NOTE = {}
_names = ['C-','C#','D-','D#','E-','F-','F#','G-','G#','A-','A#','B-']
for _n in range(1, 97):
    # note 49 = C-4 ; octave = (n-1)//12 , pitch class...
    _pc = (_n - 49) % 12
    _oct = 4 + (_n - 49)//12 if _n>=49 else 4 - (49-_n+11)//12
    # simpler: midi-like: C-4=49 => semitone index
    NOTE[_n] = f"{_names[_pc]}{_oct}"
def N(name):
    # "E-5" -> int
    pc = {'C-':0,'C#':1,'D-':2,'D#':3,'E-':4,'F-':5,'F#':6,'G-':7,'G#':8,'A-':9,'A#':10,'B-':11}
    return 49 + (int(name[2:]) - 4)*12 + pc[name[:2]]

# sanity
assert N('C-4')==49 and N('A-4')==58 and N('C-5')==61 and N('A-2')==34 and N('E-6')==77

# ---------------- sample synthesis (all at C-5 ref 523.251 Hz unless noted) ----------------
F0 = hz(61)  # 523.25

def env_exp(t, tau, attack=0.003):
    e = np.exp(-t/tau)
    e *= np.minimum(1.0, t/max(attack,1e-4))
    return e

def mk_lead():
    dur=0.42; Nn=int(SR*dur); t=np.arange(Nn)/SR
    s = np.tanh(3.0*np.sin(2*np.pi*F0*t)) + 0.35*np.tanh(3.0*np.sin(2*np.pi*2*F0*t))
    # slight pitch settle: +18 cents -> 0 over 25ms
    ph = 2*np.pi*F0*t * (1 + 0.010*np.exp(-t/0.008))
    s = np.tanh(3.0*np.sin(ph)) + 0.30*np.tanh(3.0*np.sin(2*ph))
    e = env_exp(t, 0.13, 0.002)
    # gentle late fade to zero to avoid click if retriggered late
    return s/np.max(np.abs(s))*e*0.92

def mk_pluck():
    dur=0.34; Nn=int(SR*dur); t=np.arange(Nn)/SR
    x=np.mod(F0*t,1.0)
    tri = 2*np.abs(2*x-1)-1
    s = 0.7*tri + 0.5*np.sin(2*np.pi*F0*t) + 0.18*np.sin(2*np.pi*3*F0*t)
    e = env_exp(t, 0.075, 0.002)
    return s/np.max(np.abs(s))*e*0.92

def mk_arp():
    dur=0.30; Nn=int(SR*dur); t=np.arange(Nn)/SR
    duty=0.5
    ph=np.mod(F0*t,1.0)
    sq=np.where(ph<duty,1.0,-1.0)
    # smooth a touch
    s = sq + 0.25*np.sin(2*np.pi*2*F0*t)
    e = env_exp(t, 0.085, 0.0015)
    return s/np.max(np.abs(s))*e*0.9

def mk_bass():
    dur=0.44; Nn=int(SR*dur); t=np.arange(Nn)/SR
    s = np.sin(2*np.pi*F0*t) + 0.45*np.sin(2*np.pi*2*F0*t) + 0.18*np.sin(2*np.pi*3*F0*t) + 0.35*np.tanh(2*np.sin(2*np.pi*F0*t))
    e = env_exp(t, 0.16, 0.003)
    return s/np.max(np.abs(s))*e*0.95

def mk_pad():
    dur=1.75; Nn=int(SR*dur); t=np.arange(Nn)/SR
    ph=np.mod(F0*t,1.0)
    sq=np.where(ph<0.5,1.0,-1.0)
    s = 0.55*sq + 0.45*np.sin(2*np.pi*F0*t) + 0.2*np.sin(2*np.pi*2*F0*t)
    # slow attack, long release; tremolo baked very gentle
    atk = np.minimum(1.0, t/0.09)
    rel = np.where(t>1.35, np.exp(-(t-1.35)/0.16), 1.0)
    e = atk*rel*(1+0.05*np.sin(2*np.pi*2.2*t))
    # fade last 30ms hard to zero in case of long notes into pattern end? keep rel, plus final fade
    e *= np.minimum(1.0, (dur-t)/0.03)
    return s/np.max(np.abs(s))*e*0.85

def mk_kick():
    dur=0.30; Nn=int(SR*dur); t=np.arange(Nn)/SR
    f = 48 + 105*np.exp(-t/0.028)
    ph = 2*np.pi*np.cumsum(f)/SR
    s = np.sin(ph)
    e = np.exp(-t/0.085)*np.minimum(1.0,t/0.0015)
    click = (rng.standard_normal(Nn)*np.exp(-t/0.002))*0.25
    return np.clip((s*e + click*np.exp(-t/0.01))*0.98, -1, 1)

def mk_snare():
    dur=0.22; Nn=int(SR*dur); t=np.arange(Nn)/SR
    noise = rng.standard_normal(Nn)
    # crude band emphasis: differentiate + smooth
    noise = np.diff(np.concatenate([[0],noise]))
    body = np.sin(2*np.pi*190*t)*np.exp(-t/0.045)
    s = noise*0.8*np.exp(-t/0.055) + body*0.7
    s *= np.minimum(1.0,t/0.001)
    return s/np.max(np.abs(s))*0.92

def mk_hat(open_hat=False):
    dur=0.28 if open_hat else 0.09; Nn=int(SR*dur); t=np.arange(Nn)/SR
    noise = rng.standard_normal(Nn)
    hp = np.diff(np.concatenate([[0],noise]))
    hp = np.diff(np.concatenate([[0],hp]))
    tau = 0.075 if open_hat else 0.020
    s = hp*np.exp(-t/tau)*np.minimum(1.0,t/0.0008)
    return s/np.max(np.abs(s))*0.85

def mk_echo():
    dur=0.30; Nn=int(SR*dur); t=np.arange(Nn)/SR
    ph=np.mod(F0*t,1.0)
    pulse=np.where(ph<0.25,1.0,-1.0)
    s = pulse*0.8 + 0.3*np.sin(2*np.pi*F0*t)
    e = env_exp(t, 0.07, 0.0015)
    return s/np.max(np.abs(s))*e*0.9

def mk_sweep():
    dur=0.62; Nn=int(SR*dur); t=np.arange(Nn)/SR
    # gliss up 2 octaves in sample domain (multiplies under transposition: play at C-5)
    f = F0*0.5 * (4.0**(t/dur))
    ph = 2*np.pi*np.cumsum(f)/SR
    s = np.tanh(2.0*np.sin(ph))
    e = np.sin(np.pi*np.minimum(1.0,t/dur))**1.5
    return s/np.max(np.abs(s))*e*0.8

def mk_crash():
    dur=0.85; Nn=int(SR*dur); t=np.arange(Nn)/SR
    noise=rng.standard_normal(Nn)
    hp=np.diff(np.concatenate([[0],noise])); hp=np.diff(np.concatenate([[0],hp]))
    s=hp*np.exp(-t/0.22)*np.minimum(1.0,t/0.002)
    return s/np.max(np.abs(s))*0.8

# instruments: (name, maker, volume, panning)
INSTR = [
    (1, "lead square",   mk_lead,  44, 128),
    (2, "pluck tri",     mk_pluck, 38, 80),
    (3, "arp square",    mk_arp,   30, 56),
    (4, "bass round",    mk_bass,  46, 128),
    (5, "pad soft sq",   mk_pad,   24, 128),
    (6, "kick drum",     mk_kick,  48, 128),
    (7, "snare noise",   mk_snare, 38, 128),
    (8, "hat closed",    lambda: mk_hat(False), 26, 192),
    (9, "hat open",      lambda: mk_hat(True),  28, 64),
    (10,"echo pulse25",  mk_echo,  28, 224),
    (11,"sweep up",      mk_sweep, 32, 128),
    (12,"crash noise",   mk_crash, 30, 128),
]

# ---------------- music data ----------------
# Chords (4 bars each pattern unless noted): Am F C G etc. Roots pattern-note ints for bass (octave 2/3)
# Progression list per pattern index 0..11, each = list of 4 roots (one per bar)
# Use minor scale A B C D E F G
PROG = [
    [('A',),('A',),('F',),('G',)],   # P0 intro (bars Am Am F G) - handled specially (sparse)
    [('A',),('A',),('F',),('G',)],   # P1
    [('A',),('F',),('C',),('G',)],   # P2
    [('A',),('F',),('C',),('G',)],   # P3
    [('F',),('G',),('A',),('A',)],   # P4 bridge-ish
    [('A',),('F',),('C',),('G',)],   # P5 B
    [('A',),('F',),('C',),('G',)],   # P6 B var
    [('F',),('G',),('E',),('A',)],   # P7 pre-break (E major colour: G#)
    [('A',),('A',),('F',),('G',)],   # P8 break (sparse)
    [('A',),('F',),('C',),('G',)],   # P9 final
    [('A',),('F',),('C',),('G',)],   # P10 final var / climax
    [('F',),('G',),('A',),('A',)],   # P11 outro loop-bridge
]
ROOTNOTE = {'A': N('A-2'), 'F': N('F-2'), 'C': N('C-3'), 'G': N('G-2'), 'E': N('E-2'), 'D': N('D-3')}
# chord tones (root, third, fifth) as pitch classes relative semitones; minor vs major
CHORDTYPE = {'A':'min','F':'maj','C':'maj','G':'maj','E':'maj','D':'min'}
def chord_notes(rootname, octave=4):
    # return [root, third, fifth] pattern notes at given octave (root note name at octave)
    r = N(f"{rootname}-{octave}")
    third = r+ (3 if CHORDTYPE[rootname]=='min' else 4)
    return [r, third, r+7]

# Melodies: 64 steps (16th rows). None = rest/hold (no retrigger). 'OFF' handled by EC cut in builder where needed.
# Phrase A (patterns 2,5,9 with variations)
MEL_A = [
 'E-5',None,None,'C-5', None,'D-5',None,None, 'E-5',None,'G-5',None, 'A-5',None,None,None,
 'G-5',None,'E-5',None, 'D-5',None,'C-5',None, 'D-5',None,None,None, None,None,None,None,
 'E-5',None,None,'C-5', None,'D-5',None,None, 'E-5',None,'D-5','C-5', 'D-5',None,None,None,
 'C-5',None,None,None, 'D-5',None,None,None, 'E-5',None,None,None, None,None,None,None,
]
MEL_A2 = [  # variation ending up
 'E-5',None,None,'C-5', None,'D-5',None,None, 'E-5',None,'G-5',None, 'A-5',None,'G-5',None,
 'E-5',None,'D-5',None, 'C-5',None,'D-5',None, 'E-5',None,None,None, None,None,None,None,
 'F-5',None,'E-5',None, 'D-5',None,'C-5',None, 'D-5',None,'E-5',None, 'G-5',None,None,None,
 'A-5',None,None,None, 'G-5',None,'E-5',None, 'D-5',None,None,None, 'C-5',None,None,None,
]
MEL_B = [  # chorus B higher, patterns 6,10
 'A-5',None,None,'G-5', 'E-5',None,None,None, 'F-5',None,'E-5',None, 'D-5',None,None,None,
 'E-5',None,None,None, None,None,'D-5',None, 'C-5',None,'D-5',None, 'E-5',None,None,None,
 'A-5',None,None,'G-5', 'E-5',None,None,None, 'F-5',None,'G-5',None, 'A-5',None,None,None,
 'G-5',None,'E-5',None, 'D-5',None,None,None, 'E-5',None,None,None, None,None,None,None,
]
MEL_INTRO = [  # sparse pluck motif P0/P1 (played on pluck ch? lead plays it in P1)
 'A-4',None,None,None, 'C-5',None,None,None, 'E-5',None,None,None, None,None,None,None,
 None,None,'E-5',None, 'D-5',None,'C-5',None, 'D-5',None,None,None, None,None,None,None,
 'F-4',None,None,None, 'A-4',None,None,None, 'C-5',None,None,None, None,None,None,None,
 'G-4',None,None,None, 'B-4',None,None,None, 'D-5',None,None,None, None,None,None,None,
]
MEL_BREAK = [  # P8 sparse long
 'A-5',None,None,None, None,None,None,None, 'G-5',None,None,None, None,None,None,None,
 'E-5',None,None,None, None,None,None,None, 'D-5',None,None,None, 'C-5',None,None,None,
 'F-5',None,None,None, None,None,None,None, 'E-5',None,None,None, None,None,None,None,
 'D-5',None,None,None, 'E-5',None,None,None, None,None,None,None, None,None,None,None,
]
MEL_OUTRO = [  # P11 descending answer
 'E-5',None,'D-5',None, 'C-5',None,'D-5',None, 'E-5',None,None,None, None,None,None,None,
 'D-5',None,'C-5',None, 'A-4',None,'C-5',None, 'D-5',None,None,None, None,None,None,None,
 'F-5',None,'E-5',None, 'D-5',None,'C-5',None, 'D-5',None,None,None, None,None,None,None,
 'E-5',None,None,None, None,None,None,None, None,None,None,None, None,None,None,None,
]

def bass_line(rootname, style='drive'):
    # 16 rows per bar
    r = ROOTNOTE[rootname]
    rn = lambda n: n  # note int offset helper
    if style=='drive':
        # octave-driving: r r r+12 r ...
        pat = [0,None,0,None, 0,None,12,None, 0,None,0,None, 12,None,7,None]
        # use note-offs via short sample decay; Nones leave decay tail - fine
        return [ (r+o if o is not None else None) for o in pat]
    if style=='sparse':
        return [r,None,None,None, None,None,r,None, None,None,None,None, r+7,None,None,None]
    if style=='bridge':
        pat=[0,None,None,0, None,None,12,None, 0,None,None,0, None,7,None,12]
        return [ (r+o if o is not None else None) for o in pat]
    return [r]*16

ARP_PATTERNS = {
    'up':      [0,1,2,1],
    'up2':     [0,1,2,1, 0,1,2,1, 0,1,2,1, 0,1,2,2],
    'down':    [2,1,0,1],
    'sparkle': [0,2,1,2],
}

calls = []
def C(name, args): calls.append({"name":name,"arguments":args})
def cell(pat,row,ch,note=None,ins=None,vol=None,eff=None,effpar=None):
    a={"pattern":pat,"row":row,"channel":ch}
    if note is not None: a["note"]=note
    if ins is not None: a["instrument"]=ins
    if vol is not None: a["volume"]=vol
    if eff is not None: a["effect"]=eff
    if effpar is not None: a["effect_param"]=effpar
    C("pattern_set_cell", a)

C("module_new", {"channels":NCH, "name":"NEON LICENCE"})
# instruments
for num, name, maker, vol, pan in INSTR:
    data = maker()
    pcm = (np.clip(data,-1,1)*0.88*32767).astype('<i2')
    C("sample_create_from_pcm", {"instrument":num,"sample":0,"pcm":b64(pcm),"encoding":"int16","name":name[:20]})
    C("instrument_set", {"instrument":num,"name":name})
    C("sample_set", {"instrument":num,"sample":0,"volume":vol,"panning":pan,"finetune":0,"relative_note":0,"loop_start":0,"loop_length":0,"flags":16})

NPAT=12
C("song_set", {"bpm":BPM,"speed":SPEED,"length":NPAT,"loop_start":0})
for i in range(NPAT):
    C("order_set", {"position":i,"pattern":i})
    C("pattern_set_length", {"pattern":i,"rows":64})

# helpers to write sections
def vol_for_accent(row):
    return 80 if row%4==0 else 64  # volume col: actual vol = (v-16); 80=>64 full, 64=>48

def write_drums(pat, full=True, break_=False, intro=False, outro=False):
    # ch4 kick(0-idx4? channels are 0-based: kick ch4, snare ch5, hat ch6)
    for bar in range(4):
        base=bar*16
        if intro and bar>=2:
            pass
        # kick four floor (not in break except bar starts)
        for r in range(16):
            row=base+r
            if break_:
                if r in (0,):
                    cell(pat,row,4,note='C-5',ins=6)
                continue
            if intro:
                if r in (0,8):
                    cell(pat,row,4,note='C-5',ins=6)
            else:
                if r%4==0:
                    cell(pat,row,4,note='C-5',ins=6)
                if outro and bar==3 and r==14:
                    cell(pat,row,4,note='C-5',ins=6)  # extra push into loop
            # snare
            if not intro:
                if r in (4,12):
                    cell(pat,row,5,note='C-5',ins=7)
                # ghost snare in full patterns on bar4
                if full and bar==3 and r==15:
                    cell(pat,row,5,note='C-5',ins=7,vol=48)
            # hats
            if break_:
                if r%8==0:
                    cell(pat,row,6,note='C-5',ins=9)  # open
                continue
            if r%2==0:
                cell(pat,row,6,note='C-5',ins=8, vol=64 if r%4==0 else 52)
            else:
                if not intro:
                    cell(pat,row,6,note='C-5',ins=8, vol=36)
            if (not intro) and r==14:
                cell(pat,row,6,note='C-5',ins=9, vol=52)  # open hat
                if full:
                    cell(pat,row,4,note='C-5',ins=6, vol=56)  # syncopated kick push
            if full and r==15:
                cell(pat,row,6,eff=14, effpar=0xC4)  # choke open hat at bar end
    if full and not break_ and not intro:
        # crash at pattern start (except very first handled by caller)
        cell(pat,0,6,note='C-5',ins=12, vol=64)

def write_bass(pat, style='drive'):
    roots=[PROG[pat][b][0] for b in range(4)]
    for bar, rn_ in enumerate(roots):
        line=bass_line(rn_, style)
        for i,n in enumerate(line):
            if n is None: continue
            # volume accent pattern
            v = 80 if i%4==0 else 68
            cell(pat, bar*16+i, 2, note=n, ins=4, vol=v)
            # tick-5 cut for driving tightness on short notes (not on bar starts held?) EC5
            if style=='drive':
                cell(pat, bar*16+i, 2, eff=14, effpar=0xC5) if False else None
    # Note: cannot put EC on same cell via second call? pattern_set_cell merges? It sets cell fields; second call with only effect should preserve note? Safer: add cuts in initial call.
    # (handled below by rewriting drive cells with cuts - see postprocess flag)

def write_pads(pat, intro=False, break_=False):
    roots=[PROG[pat][b][0] for b in range(4)]
    for bar, rn_ in enumerate(roots):
        tones=chord_notes(rn_, octave=3)  # F-3.. etc low pads? use octave 3 notes on pad ch3: two notes root+third, fifth on pluck?
        cell(pat, bar*16, 3, note=tones[0]+12, ins=5, vol=54)
        cell(pat, bar*16+8, 3, note=tones[2]+12, ins=5, vol=44)
        cell(pat, bar*16+12, 3, note=tones[1]+12, ins=5, vol=36)

def write_arp(pat, kind='up', octave=5, every=1, active=True):
    if not active: return
    roots=[PROG[pat][b][0] for b in range(4)]
    patseq = ARP_PATTERNS[kind]
    for bar, rn_ in enumerate(roots):
        tones=chord_notes(rn_, octave=octave-1)  # chord_notes octave param: tones at that octave; we want arp around 5
        # chord_notes(rn, octave=4) gives root at oct4; arp uses +12
        tones=[t+12 for t in chord_notes(rn_, octave=4)]
        # add octave root for sparkle in some patterns
        for i in range(16):
            if i%every!=0: continue
            idx = patseq[i % len(patseq)]
            n = tones[idx]
            if kind=='sparkle' and i%8==6:
                n = tones[0]+12
            v = 60 if i%4==0 else 48
            cell(pat, bar*16+i, 1, note=n, ins=3, vol=v)

def write_lead(pat, mel, ins=1, ch=0, add_echo=True, cuts=True):
    for i,n in enumerate(mel):
        if n is None: continue
        cell(pat, i, ch, note=n, ins=ins, vol=72)
        # vibrato tail on long-held notes (2+ empty rows after)
        if ins==1 and i+3 < 64 and mel[i+1] is None and mel[i+2] is None and mel[i+3] is None:
            cell(pat, i+2, ch, eff=4, effpar=0x35)
        if add_echo:
            # echo note 4 rows later if free
            j=i+4
            if j<64 and mel[j] is None:
                cell(pat, j, 8, note=n, ins=10, vol=44)
            j2=i+8
            # second echo only in fuller sections, quieter, if lead line free there approx
            # caller decides; keep single echo generally
    # cuts: end phrases at bar boundaries where next bar starts new note - sample decays anyway; add EC cut at ends of patterns
    if cuts:
        cell(pat, 63, ch, eff=14, effpar=0xC3)

def write_pluck_counter(pat, mel):
    # harmony pluck: play third-ish answer at rows offset 8 in bars 2,4 based on chord
    roots=[PROG[pat][b][0] for b in range(4)]
    for bar, rn_ in enumerate(roots):
        tones=chord_notes(rn_, octave=5)
        # simple counter rhythm rows 8,11,14
        for off, idx in [(8,1),(11,2),(14,1)]:
            nn = tones[idx] + (12 if (bar>=2 and off==14) else 0)
            cell(pat, bar*16+off, 7, note=nn, ins=2, vol=50)

# ---- Build patterns ----
for pat in range(NPAT):
    intro = pat in (0,)
    break_ = pat in (8,)
    full = pat in (2,3,5,6,9,10)
    # drums
    if pat==0:
        write_drums(pat, full=False, intro=True)
        cell(pat,0,6,note='C-5',ins=12, vol=56)
    elif pat==8:
        write_drums(pat, full=False, break_=True)
    elif pat==11:
        write_drums(pat, full=False, intro=False)
        # no crash? add soft crash
        cell(pat,0,6,note='C-5',ins=12, vol=48)
    else:
        write_drums(pat, full=full)
    # bass
    if pat==0:
        # sparse bass bars 3-4 only (rows 32..)
        for bar in (2,3):
            rn_=PROG[pat][bar][0]; line=bass_line(rn_,'sparse')
            for i,n in enumerate(line):
                if n is not None: cell(pat, bar*16+i, 2, note=n, ins=4, vol=72)
    elif pat==8:
        for bar in range(4):
            rn_=PROG[pat][bar][0]; line=bass_line(rn_,'sparse')
            for i,n in enumerate(line):
                if n is not None: cell(pat, bar*16+i, 2, note=n, ins=4, vol=68)
    elif pat in (4,7,11):
        # bridge style - rewrite via direct
        roots=[PROG[pat][b][0] for b in range(4)]
        for bar, rn_ in enumerate(roots):
            line=bass_line(rn_,'bridge')
            for i,n in enumerate(line):
                if n is not None: cell(pat, bar*16+i, 2, note=n, ins=4, vol=72)
    else:
        roots=[PROG[pat][b][0] for b in range(4)]
        for bar, rn_ in enumerate(roots):
            line=bass_line(rn_,'drive')
            for i,n in enumerate(line):
                if n is not None:
                    cell(pat, bar*16+i, 2, note=n, ins=4, vol=(76 if i%4==0 else 64))
                    cell(pat, bar*16+i, 2, eff=14, effpar=0xC5)
    # pads (not on 0 first half? keep all, softer in intro)
    write_pads(pat, break_=break_)
    # arp
    if pat==0:
        write_arp(pat, kind='up', every=2)  # sparse 8ths
    elif pat==1:
        write_arp(pat, kind='up', every=1)
    elif pat==2:
        write_arp(pat, kind='up2', every=1)
    elif pat==3:
        write_arp(pat, kind='up', every=1)
    elif pat==4:
        write_arp(pat, kind='down', every=1)
    elif pat==5:
        write_arp(pat, kind='up2', every=1)
    elif pat==6:
        write_arp(pat, kind='sparkle', every=1)
    elif pat==7:
        write_arp(pat, kind='sparkle', every=1)
    elif pat==8:
        write_arp(pat, kind='up', every=2)
    elif pat in (9,10):
        write_arp(pat, kind='sparkle' if pat==10 else 'up2', every=1)
    elif pat==11:
        write_arp(pat, kind='down', every=1)
    # lead / melody
    if pat==0:
        write_lead(pat, MEL_INTRO, ins=2, ch=0, add_echo=False, cuts=False)  # pluck intro on lead channel
    elif pat==1:
        write_lead(pat, MEL_INTRO, ins=1, ch=0, add_echo=True)
    elif pat in (2,5,9):
        write_lead(pat, MEL_A, ins=1, ch=0, add_echo=True)
        write_pluck_counter(pat, MEL_A)
    elif pat in (3,):
        write_lead(pat, MEL_A2, ins=1, ch=0, add_echo=True)
        write_pluck_counter(pat, MEL_A2)
    elif pat in (6,10):
        write_lead(pat, MEL_B, ins=1, ch=0, add_echo=True)
        write_pluck_counter(pat, MEL_B)
    elif pat==4:
        # bridge: lead plays long chord tones (use MEL_OUTRO transposed feel) - reuse outro motif quieter? Use break motif
        write_lead(pat, MEL_OUTRO, ins=1, ch=0, add_echo=True)
    elif pat==7:
        write_lead(pat, MEL_A2, ins=1, ch=0, add_echo=True)
    elif pat==8:
        write_lead(pat, MEL_BREAK, ins=2, ch=0, add_echo=False)  # pluck sparse
        for i,n in enumerate(MEL_BREAK):
            if n is not None and i+6<64 and MEL_BREAK[i+6] is None:
                cell(pat, i+6, 8, note=n, ins=10, vol=40)
        # add soft lead echo notes manually? pad carries
    elif pat==11:
        write_lead(pat, MEL_OUTRO, ins=1, ch=0, add_echo=True)
    if pat==0:
        cell(pat, 40, 7, note='E-5', ins=2, vol=44)
        cell(pat, 52, 7, note='D-5', ins=2, vol=40)
    # sweeps at section starts
    if pat in (2,5,6,9,10):
        cell(pat, 0, 9, note='C-5', ins=11, vol=52)
        cell(pat, 60, 9, note='C-5', ins=11, vol=40)  # riser into next pattern (0.62s covers ~6 rows; starting 60 spills 2 rows over - acceptable? pattern boundary cuts? sample continues across pattern? In XM channel continues. It will spill into next pattern start - colourful. Keep vol low)
    if pat==11:
        cell(pat, 60, 9, note='C-5', ins=11, vol=36)
    if pat==7:
        cell(pat, 48, 9, note='C-5', ins=11, vol=44)
    # pattern-end cut for pad to ensure clean loop transitions (pad sample 1.75s would spill)
    cell(pat, 63, 3, eff=14, effpar=0xC2)
    # final pattern: cut lead/arp/bass at very end for loop cleanliness
    if pat==NPAT-1:
        cell(pat, 63, 0, eff=14, effpar=0xC2)
        cell(pat, 63, 1, eff=14, effpar=0xC2)
        cell(pat, 63, 2, eff=14, effpar=0xC2)

C("module_save", {"path":OUT_XM,"format":"xm"})
C("module_render", {"path":OUT_WAV,"rate":44100,"bits":16})

open("/workspace/work/calls1.json","w").write(json.dumps(calls))
print(f"calls: {len(calls)}")
# estimate cells
print("patterns", NPAT)
