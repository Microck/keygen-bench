import json, os, math, subprocess, sys

# ---------------- note utilities ----------------
def tn(midi):  # MIDI -> tracker note integer (C4=49)
    return int(midi) - 11

# MIDI note constants
C2,Cs2,D2,Ds2,E2,F2,Fs2,G2,Gs2,A2,As2,B2 = 36,37,38,39,40,41,42,43,44,45,46,47
C3,Cs3,D3,Ds3,E3,F3,Fs3,G3,Gs3,A3,As3,B3 = 48,49,50,51,52,53,54,55,56,57,58,59
C4,Cs4,D4,Ds4,E4,F4,Fs4,G4,Gs4,A4,As4,B4 = 60,61,62,63,64,65,66,67,68,69,70,71
C5,Cs5,D5,Ds5,E5,F5,Fs5,G5,Gs5,A5,As5,B5 = 72,73,74,75,76,77,78,79,80,81,82,83
C6,Cs6,D6,Ds6,E6,F6,Fs6,G6,Gs6,A6,As6,B6 = 84,85,86,87,88,89,90,91,92,93,94,95

CH = {
    'F#m': [Fs4, A4, Cs5],  # 66,69,73
    'D':   [D4, Fs4, A4],   # 62,66,69
    'A':   [E4, A4, Cs5],   # 64,69,73
    'E':   [E4, Gs4, B4],   # 64,68,71
    'Bm':  [D4, Fs4, B4],   # 62,66,71
    'C#7': [Cs4, F4, Gs4],  # 61,65,68
}
ROOT = {'F#m': Fs2, 'D': D2, 'A': A2, 'E': E2, 'Bm': B2, 'C#7': Cs2}
ARP = {
    'F#m': [Fs5, A5, Cs6, A5, Fs5, A5, Cs6, E6],
    'D':   [D5, Fs5, A5, D6, Fs5, A5, D6, A5],
    'A':   [A5, Cs6, E6, Cs6, A5, Cs6, E6, Cs6],
    'E':   [E5, Gs5, B5, E6, Gs5, B5, E6, B5],
    'Bm':  [B5, D6, Fs6, D6, B5, D6, Fs6, D6],
    'C#7': [Cs5, F5, Gs5, B5, Cs6, B5, Gs5, F5],
}

# ---------------- instrument definitions ----------------
# index, file, name, pan, rel, fin, loop_start, loop_len
INSTRUMENTS = [
    (1,  'kick.wav',       'KICK',        128, 28, 104, 0, 0),
    (2,  'snare.wav',      'SNARE',       128, 28, 104, 0, 0),
    (3,  'hat_c.wav',      'HAT_C',       160, 28, 104, 0, 0),
    (4,  'hat_o.wav',      'HAT_O',        96, 28, 104, 0, 0),
    (5,  'crash.wav',      'CRASH',       128, 28, 104, 0, 0),
    (6,  'shaker.wav',     'SHAKER',      184, 28, 104, 0, 0),
    (7,  'bass.wav',       'BASS',        128, 52, 104, 0, 0),
    (8,  'sub.wav',        'SUB',         128, 52, 104, 0, 3377),
    (9,  'pluck_a.wav',    'PLUCK_L',      24, 16, 104, 0, 0),
    (10, 'pluck_b.wav',    'PLUCK_R',     232, 16, 104, 0, 0),
    (11, 'lead.wav',       'LEAD',        108, 16, 104, 260, 22033),
    (12, 'lead.wav',       'LEAD_DET',    216, 16, 104, 260, 22033),
    (13, 'pad_a.wav',      'PAD_L',        28, 28, 104, 9702, 44066),
    (14, 'pad_b.wav',      'PAD_R',       228, 28, 104, 9702, 44066),
    (15, 'pad_a.wav',      'PAD_M',       128, 28, 104, 9702, 44066),
    (16, 'bell.wav',       'BELL',        120, 16, 104, 0, 0),
    (17, 'riser.wav',      'RISER',       128, 28, 104, 0, 0),
    (18, 'tom.wav',        'TOM',          96, 40, 104, 0, 0),
    (19, 'zap.wav',        'ZAP',         160, 28, 104, 0, 0),
    (20, 'bass_short.wav', 'BASS_SHORT',  128, 52, 104, 0, 0),
    (21, 'clap.wav',       'CLAP',        150, 28, 104, 0, 0),
]
SAMPLE_DIR = '/workspace/work/samples'
INSTR_COUNT = 21

# ---------------- pattern cell store ----------------
# cells[(pat,row,ch)] = dict(note, inst, vol, eff, par)
cells = {}
conflicts = []

# Per-channel mix gains (applied to requested cell volumes)
CH_GAIN = {
    0: 0.70,   # kick
    1: 1.00,   # snare
    2: 1.60,   # closed hat
    3: 1.20,   # bass
    4: 0.55,   # sub
    5: 1.85,   # arp L
    6: 1.85,   # arp R
    7: 1.10,   # lead main (sample itself also saturated)
    8: 1.20,   # lead double
    9: 1.35, 10: 1.35, 11: 1.35,  # pads
    12: 1.60,  # open hat / shaker
    13: 1.45,  # bell
    14: 1.05,  # crash / clap / tom
    15: 1.10,  # riser / shaker
}
MASTER_GAIN = 0.90

def scaled_vol(ch, vol):
    return max(0.0, min(64.0, float(vol) * CH_GAIN.get(ch, 1.0) * MASTER_GAIN))

def fade_param_for_vol(vol):
    # volume slide down that reaches zero by the end of a 6-tick row
    return max(1, min(15, int(math.ceil(vol / 6.0))))

def cell_add(pat, row, ch, note=None, inst=None, vol=None, eff=None, par=None, allow_overwrite=False):
    if row < 0 or row >= 64:
        raise ValueError(f'row out of range: {pat} {row} {ch}')
    key = (pat, row, ch)
    c = cells.setdefault(key, {})
    if note is not None and c.get('note') is not None and not allow_overwrite:
        conflicts.append((pat, row, ch, c.get('note'), note))
    if note is not None: c['note'] = note
    if inst is not None: c['inst'] = inst
    if vol is not None:
        sv = scaled_vol(ch, vol)
        c['vol'] = max(0, min(64, int(round(sv)))) + 16  # API expects raw XM volume byte
    if eff is not None: c['eff'] = eff
    if par is not None: c['par'] = par
    return c

# ---------------- drums ----------------
def kick(pat, bar, row, vol=54):
    cell_add(pat, bar*16+row, 0, note=49, inst=1, vol=vol)

def snare(pat, bar, row, vol=46):
    cell_add(pat, bar*16+row, 1, note=49, inst=2, vol=vol)

def clap(pat, bar, row, vol=30):
    cell_add(pat, bar*16+row, 14, note=49, inst=21, vol=vol)

def hatc(pat, bar, row, vol=26):
    cell_add(pat, bar*16+row, 2, note=49, inst=3, vol=vol)

def hato(pat, bar, row, vol=34):
    cell_add(pat, bar*16+row, 12, note=49, inst=4, vol=vol)

def shaker(pat, bar, row, vol=19, ch=15):
    cell_add(pat, bar*16+row, ch, note=49, inst=6, vol=vol)

def crash(pat, row, vol=28):
    cell_add(pat, row, 14, note=49, inst=5, vol=vol)

def tom(pat, row, midi, vol=40):
    cell_add(pat, row, 15, note=tn(midi), inst=18, vol=vol)

def add_drums_bar(pat, bar, style):
    if style == 'intro1':
        kick(pat,bar,0,50); kick(pat,bar,8,48)
        for r in [0,2,4,6,8,10,12,14]:
            hatc(pat,bar,r, 32 if r in (0,8) else 26)
        for r in [1,3,5,7,9,11,13,15]:
            shaker(pat,bar,r,20, ch=12)
    elif style == 'intro2':
        for r in [0,4,8,12]: kick(pat,bar,r,52)
        for r in range(16):
            hatc(pat,bar,r, 32 if r in (0,4,8,12) else 22)
        snare(pat,bar,12,38)
        for r in [1,3,5,7,9,11,13,15]:
            shaker(pat,bar,r,20, ch=12)
    elif style == 'full':
        for r in [0,4,8,12]: kick(pat,bar,r,54)
        for r in [4,12]: snare(pat,bar,r,46)
        for r in range(16):
            v = 34 if r in (0,4,8,12) else (28 if r in (2,6,10,14) else 23)
            hatc(pat,bar,r,v)
        for r in [2,6,10,14]: hato(pat,bar,r,34)
    elif style == 'full_drive':
        for r in [0,4,8,12]: kick(pat,bar,r,54)
        kick(pat,bar,14,38)
        cell_add(pat, bar*16+14, 0, eff=10, par=0x0F)
        for r in [4,12]: snare(pat,bar,r,48)
        for r in range(16):
            v = 36 if r in (0,4,8,12) else (29 if r in (2,6,10,14) else 24)
            hatc(pat,bar,r,v)
        for r in [2,6,10,14]: hato(pat,bar,r,36)
    elif style == 'break':
        for r in [0,3,8,10]: kick(pat,bar,r,52)
        for r in [4,12]: snare(pat,bar,r,46)
        for r in range(16):
            v = 34 if r in (0,4,8,12) else 25
            hatc(pat,bar,r,v)
        for r in [2,6,10,14]: hato(pat,bar,r,32)
    elif style == 'build':
        for r in [0,4,8,10,12,14]: kick(pat,bar,r,54 if r in (0,4,8,12) else 38)
        for r in [10,14]: cell_add(pat, bar*16+r, 0, eff=10, par=0x0F)
        for r in [4,12]: snare(pat,bar,r,48)
        for r in range(16):
            v = 36 if r in (0,4,8,12) else (29 if r in (2,6,10,14) else 24)
            hatc(pat,bar,r,v)
        for r in [2,6,10,14]: hato(pat,bar,r,38)
    else:
        raise ValueError(style)

def snare_roll(pat, bar, vols=(30,36,44), rows=(13,14,15)):
    for r,v in zip(rows,vols):
        snare(pat,bar,r,v)

def tom_fill(pat, bar, notes=(C3,A2,G2,E2), vols=(42,40,38,36), rows=(12,13,14,15)):
    for r,n,v in zip(rows,notes,vols):
        tom(pat, bar*16+r, n, v)

# ---------------- bass ----------------
def add_bass_bar(pat, bar, chord, style='8', vol_add=0):
    root = ROOT[chord]
    base = bar*16
    if style == '8':
        rows = [0,2,4,6,8,10,12,14]
        offs = [0,0,12,0,0,12,0,7]
        vols = [44,34,40,34,44,36,40,36]
        inst = 7
    elif style == '8oct':
        rows = [0,2,4,6,8,10,12,14]
        offs = [0,12,0,12,0,12,0,12]
        vols = [44,34,40,34,44,34,40,34]
        inst = 7
    elif style == '16':
        rows = list(range(16))
        offs = [0,0,12,0, 0,12,0,12, 0,0,12,0, 0,12,7,12]
        vols = [44,28,36,28, 42,34,28,34, 44,28,36,28, 42,34,38,34]
        inst = 20
    elif style == 'break':
        rows = [0,3,6,8,10,14]
        offs = [0,0,12,0,12,7]
        vols = [46,34,40,44,38,36]
        inst = 7
    elif style == 'quarter':
        rows = [0,4,8,12]
        offs = [0,12,0,7]
        vols = [46,38,44,38]
        inst = 7
    else:
        raise ValueError(style)
    for r,off,v in zip(rows,offs,vols):
        cell_add(pat, base+r, 3, note=tn(root+off), inst=inst, vol=v+vol_add)

# ---------------- sub ----------------
def add_sub_bar(pat, bar, chord, vol=26):
    root = ROOT[chord]
    sv = scaled_vol(4, vol)
    cell_add(pat, bar*16, 4, note=tn(root-12), inst=8, vol=vol)
    cell_add(pat, bar*16+15, 4, eff=10, par=fade_param_for_vol(sv))

# ---------------- pads ----------------
def add_pad_chord(pat, start_row, chord, dur_rows=16, vol=22):
    notes = CH[chord]
    # root -> PAD_L, third -> PAD_M, fifth -> PAD_R
    mapping = [(9, 13, notes[0]), (11, 15, notes[1]), (10, 14, notes[2])]
    for ch, inst, midi in mapping:
        sv = scaled_vol(ch, vol)
        cell_add(pat, start_row, ch, note=tn(midi), inst=inst, vol=vol)
        cell_add(pat, start_row + dur_rows - 1, ch, eff=10, par=fade_param_for_vol(sv))

# ---------------- arps ----------------
def add_arp_bar(pat, bar, chord, mode='ping16', vol=26, vol2=None, skip_last=False):
    seq = ARP[chord]
    base = bar*16
    if mode == 'ping8':
        for i in range(8):
            r = base + i*2
            ch = 5 if i % 2 == 0 else 6
            inst = 9 if ch == 5 else 10
            v = vol + (6 if i % 4 == 0 else 0)
            cell_add(pat, r, ch, note=tn(seq[i]), inst=inst, vol=v)
    elif mode in ('ping16', 'ping16soft'):
        for i in range(16):
            r = base + i
            ch = 5 if i % 2 == 0 else 6
            inst = 9 if ch == 5 else 10
            v = vol + (6 if i % 4 == 0 else 0)
            cell_add(pat, r, ch, note=tn(seq[i % 8]), inst=inst, vol=v)
    elif mode == 'double16':
        # ARP_L plays the full 16th sequence
        for i in range(16):
            if skip_last and i == 15:
                continue
            r = base + i
            v = vol + (6 if i % 4 == 0 else 0)
            cell_add(pat, r, 5, note=tn(seq[i % 8]), inst=9, vol=v)
        # ARP_R plays a one-row delayed echo at lower level
        ev = vol2 if vol2 is not None else max(16, vol - 6)
        for i in range(15):
            if skip_last and i == 14:
                continue
            r = base + i + 1
            v = ev + (4 if i % 4 == 0 else 0)
            cell_add(pat, r, 6, note=tn(seq[i % 8]), inst=10, vol=v)
    else:
        raise ValueError(mode)

# ---------------- leads / bells ----------------
def add_lead_melody(pat, ch, inst, bars_events, start_bar=0, vol_scale=1.0, vol_add=0):
    for bi, events in enumerate(bars_events):
        bar = start_bar + bi
        for row, midi, dur, vol in events:
            r = bar*16 + row
            v = int(round(vol*vol_scale)) + vol_add
            sv = scaled_vol(ch, v)
            cell_add(pat, r, ch, note=tn(midi), inst=inst, vol=v)
            if dur == 1:
                cell_add(pat, r, ch, eff=10, par=0x0F)
            elif dur > 1:
                cell_add(pat, r+dur-1, ch, eff=10, par=fade_param_for_vol(sv))

def add_bell_notes(pat, ch, events, inst=16, vol_scale=1.0):
    for bar, row, midi, vol in events:
        cell_add(pat, bar*16+row, ch, note=tn(midi), inst=inst, vol=int(round(vol*vol_scale)))

# ---------------- melodies ----------------
MEL_A1a = [
    [(0,Fs5,4,40),(4,A5,2,38),(6,Cs6,2,40),(8,B5,4,38),(12,A5,2,38),(14,Gs5,2,36)],
    [(0,Fs5,4,40),(4,A5,2,38),(6,D6,2,40),(8,Cs6,4,40),(12,A5,4,38)],
    [(0,E5,2,38),(2,A5,2,40),(4,Cs6,4,42),(8,B5,2,38),(10,A5,2,38),(12,E5,4,36)],
    [(0,Gs5,4,40),(4,B5,2,38),(6,E6,2,42),(8,D6,2,40),(10,Cs6,2,40),(12,B5,4,38)],
]
MEL_A1b = [
    [(0,Fs5,2,40),(2,Cs6,2,42),(4,B5,2,40),(6,A5,2,38),(8,Gs5,2,38),(10,B5,2,40),(12,A5,4,38)],
    [(0,Fs5,4,40),(4,A5,2,38),(6,D6,2,42),(8,Cs6,4,40),(12,A5,2,38),(14,Fs5,2,36)],
    [(0,B5,4,40),(4,D6,2,40),(6,Fs6,2,42),(8,E6,4,40),(12,D6,2,38),(14,Cs6,2,38)],
    [(0,E5,2,38),(2,Gs5,2,38),(4,B5,4,40),(8,A5,2,38),(10,Gs5,2,38),(12,Fs5,2,36),(14,E5,2,36)],
]
MEL_A2a = [
    [(0,Fs5,2,40),(2,A5,2,40),(4,Cs6,4,42),(8,B5,2,40),(10,Cs6,2,42),(12,D6,2,42),(14,Cs6,2,40)],
    [(0,D6,4,42),(4,Cs6,2,40),(6,A5,2,38),(8,Fs5,4,40),(12,A5,2,38),(14,D6,2,42)],
    [(0,E6,4,42),(4,Cs6,2,40),(6,A5,2,38),(8,B5,2,40),(10,Cs6,2,40),(12,E6,4,42)],
    [(0,D6,2,42),(2,B5,2,40),(4,Gs5,4,40),(8,B5,2,38),(10,E6,2,42),(12,D6,4,40)],
]
MEL_A2b = [
    [(0,Fs5,2,40),(2,Cs6,2,42),(4,B5,2,40),(6,A5,2,38),(8,Gs5,2,38),(10,B5,2,40),(12,A5,4,38)],
    [(0,Fs5,4,40),(4,A5,2,38),(6,D6,2,42),(8,Cs6,4,40),(12,A5,2,38),(14,Fs5,2,36)],
    [(0,B5,4,40),(4,D6,2,40),(6,Fs6,2,42),(8,E6,4,40),(12,D6,2,38),(14,Cs6,2,38)],
    [(0,E5,2,38),(2,Gs5,2,38),(4,B5,4,40),(8,A5,2,38),(10,Gs5,2,38),(12,Fs5,2,36),(14,E5,2,36)],
]
MEL_B2 = [
    [(0,B5,4,40),(4,D6,2,42),(6,Fs6,2,42),(8,E6,4,42),(12,D6,2,40),(14,Cs6,2,38)],
    [(0,D6,4,42),(4,A5,2,40),(6,D6,2,42),(8,Fs6,4,42),(12,E6,2,40),(14,D6,2,40)],
    [(0,E6,4,42),(4,B5,2,40),(6,E6,2,42),(8,Gs6,4,42),(12,Fs6,2,40),(14,E6,2,40)],
    [(0,Cs6,4,40),(4,F6,4,42),(8,Gs6,4,42),(12,F6,2,40),(14,Cs6,2,40)],
]
MEL_A3a = [
    [(0,Fs5,2,42),(2,Cs6,2,42),(4,E6,2,42),(6,D6,2,42),(8,Cs6,2,42),(10,B5,2,40),(12,A5,2,40),(14,Gs5,2,40)],
    [(0,A5,2,40),(2,D6,2,42),(4,Fs6,2,42),(6,E6,2,42),(8,D6,2,42),(10,Cs6,2,40),(12,A5,4,40)],
    [(0,E5,2,40),(2,A5,2,40),(4,Cs6,2,42),(6,E6,2,42),(8,Fs6,2,42),(10,E6,2,42),(12,Cs6,2,40),(14,A5,2,40)],
    [(0,Gs5,2,40),(2,B5,2,40),(4,E6,2,42),(6,Gs6,2,42),(8,Fs6,2,42),(10,E6,2,40),(12,D6,2,40),(14,B5,2,40)],
]
MEL_A3b = [
    [(0,Fs5,2,42),(2,A5,2,40),(4,Cs6,2,42),(6,B5,2,40),(8,A5,2,40),(10,Gs5,2,40),(12,A5,2,40),(14,B5,2,40)],
    [(0,D6,2,42),(2,A5,2,40),(4,Fs5,2,40),(6,A5,2,40),(8,D6,2,42),(10,Cs6,2,40),(12,A5,4,40)],
    [(0,B5,2,42),(2,D6,2,42),(4,Fs6,2,42),(6,E6,2,40),(8,D6,2,40),(10,B5,2,40),(12,A5,2,40),(14,Fs5,2,40)],
    [(0,E5,2,40),(2,Gs5,2,40),(4,B5,2,40),(6,E6,2,42),(8,D6,2,40),(10,Cs6,2,40),(12,B5,2,40),(14,Gs5,2,40)],
]
MEL_OUTRO = [
    [(0,Fs5,2,42),(2,A5,2,40),(4,Cs6,2,42),(6,B5,2,40),(8,A5,2,40),(10,Gs5,2,40),(12,A5,2,40),(14,B5,2,40)],
    [(0,D6,2,42),(2,A5,2,40),(4,Fs5,2,40),(6,A5,2,40),(8,D6,2,42),(10,Cs6,2,40),(12,A5,4,40)],
    [(0,E5,4,40),(4,B5,2,40),(6,E6,2,42),(8,D6,2,40),(10,Cs6,2,40),(12,B5,4,40)],
    [(0,Cs6,4,40),(4,F6,4,42),(8,Gs6,4,42),(12,F6,2,40),(14,Cs6,2,40)],
]
BELL_B1 = [
    (0,0,D6,36),(0,4,A5,32),(0,6,Fs5,32),(0,8,A5,34),(0,12,D6,36),
    (1,0,E6,38),(1,4,B5,34),(1,6,Gs5,32),(1,8,B5,34),(1,12,E6,38),
    (2,0,Fs6,38),(2,4,Cs6,34),(2,6,A5,32),(2,8,B5,34),(2,10,Cs6,36),(2,12,E6,38),
    (3,0,E6,38),(3,4,Cs6,34),(3,6,A5,32),(3,8,B5,34),(3,10,Cs6,36),(3,12,E6,38),
]
BELL_INTRO = [
    (2,0,D6,20),(2,4,A5,18),(2,8,Fs5,18),(2,12,A5,18),
    (3,0,E6,20),(3,4,B5,18),(3,8,Gs5,18),(3,12,B5,18),
]

# ---------------- build all 10 patterns ----------------
PROGS = [
    # pattern 0 intro
    ['F#m','F#m','D','E'],
    # 1 A1a
    ['F#m','D','A','E'],
    # 2 A1b
    ['F#m','D','Bm','E'],
    # 3 A2a
    ['F#m','D','A','E'],
    # 4 A2b
    ['F#m','D','Bm','E'],
    # 5 B1
    ['D','E','F#m','A'],
    # 6 B2
    ['Bm','D','E','C#7'],
    # 7 A3a
    ['F#m','D','A','E'],
    # 8 A3b
    ['F#m','D','Bm','E'],
    # 9 outro / turnaround
    ['F#m','D','E','C#7'],
]

# Pattern 0
p = 0
crash(p, 0, 26)
add_drums_bar(p,0,'intro1'); add_drums_bar(p,1,'intro2'); add_drums_bar(p,2,'full'); add_drums_bar(p,3,'full')
snare_roll(p,3,(30,36,44),(13,14,15)); kick(p,3,14,38); cell_add(p, 3*16+14, 0, eff=10, par=0x0F)
add_bass_bar(p,1,'F#m','8',-6); add_bass_bar(p,2,'D','8',-4); add_bass_bar(p,3,'E','8',-2)
add_sub_bar(p,2,'D',24); add_sub_bar(p,3,'E',26)
add_pad_chord(p,0,'F#m',32,20); add_pad_chord(p,32,'D',16,20); add_pad_chord(p,48,'E',16,22)
add_arp_bar(p,0,'F#m','ping8',24); add_arp_bar(p,1,'F#m','ping16',24)
add_arp_bar(p,2,'D','ping16',26); add_arp_bar(p,3,'E','ping16',28)
# lead pickup in last bar
add_lead_melody(p,7,11,[[(12,B5,2,34),(14,Cs6,2,36)]],start_bar=3)
add_bell_notes(p,13,BELL_INTRO,16,1.0)
# riser leading into pattern 1
cell_add(p, 48, 15, note=49, inst=17, vol=30)

# Pattern 1 A1a
p = 1
crash(p,0,28)
for b,style in enumerate(['full','full_drive','full','full_drive']): add_drums_bar(p,b,style)
snare_roll(p,3,(30,36,44),(13,14,15))
for b,c in enumerate(PROGS[p]):
    add_bass_bar(p,b,c,'8',0); add_sub_bar(p,b,c,26)
    add_pad_chord(p,b*16,c,16,20)
    add_arp_bar(p,b,c,'ping16',26)
add_lead_melody(p,7,11,MEL_A1a,0,1.0)

# Pattern 2 A1b
p = 2
crash(p,0,26)
for b,style in enumerate(['full','full','full_drive','full_drive']): add_drums_bar(p,b,style)
snare_roll(p,3,(30,36,44),(13,14,15))
for b,c in enumerate(PROGS[p]):
    add_bass_bar(p,b,c,'8',0); add_sub_bar(p,b,c,26)
    add_pad_chord(p,b*16,c,16,20)
    add_arp_bar(p,b,c,'ping16',26)
add_lead_melody(p,7,11,MEL_A1b,0,1.0)

# Pattern 3 A2a
p = 3
crash(p,0,28)
for b in range(4): add_drums_bar(p,b,'full_drive')
snare_roll(p,3,(30,36,44),(13,14,15))
for b,c in enumerate(PROGS[p]):
    add_bass_bar(p,b,c,'8',2); add_sub_bar(p,b,c,28)
    add_pad_chord(p,b*16,c,16,22)
    add_arp_bar(p,b,c,'double16',26,20)
add_lead_melody(p,7,11,MEL_A2a,0,0.95)
add_lead_melody(p,8,12,MEL_A2a,0,0.60)

# Pattern 4 A2b
p = 4
crash(p,0,26)
for b in range(4): add_drums_bar(p,b,'full_drive')
snare_roll(p,3,(30,36,44),(13,14,15))
for b,c in enumerate(PROGS[p]):
    style = '16' if b == 3 else '8'
    add_bass_bar(p,b,c,style,2 if b<3 else 0); add_sub_bar(p,b,c,28)
    add_pad_chord(p,b*16,c,16,22)
    add_arp_bar(p,b,c,'double16',26,20)
add_lead_melody(p,7,11,MEL_A2b,0,0.95)
add_lead_melody(p,8,12,MEL_A2b,0,0.60)

# Pattern 5 B1 breakdown
p = 5
crash(p,0,24)
for b in range(4):
    add_drums_bar(p,b,'break')
    clap(p,b,4,28); clap(p,b,12,28)
# tom fill on FX channel in last bar
tom_fill(p,3)
for b,c in enumerate(PROGS[p]):
    add_bass_bar(p,b,c,'break',-2); add_sub_bar(p,b,c,26)
    add_pad_chord(p,b*16,c,16,26)
    add_arp_bar(p,b,c,'ping16',22)
add_bell_notes(p,13,BELL_B1,16,1.0)

# Pattern 6 B2 build
p = 6
crash(p,0,28)
for b,style in enumerate(['full','full_drive','full_drive','build']): add_drums_bar(p,b,style)
snare_roll(p,3,(30,36,44),(13,14,15))
for b,c in enumerate(PROGS[p]):
    style = '16' if b == 3 else '8'
    add_bass_bar(p,b,c,style,2 if b<3 else 0); add_sub_bar(p,b,c,28)
    add_pad_chord(p,b*16,c,16,22)
    if b < 2: add_arp_bar(p,b,c,'ping16',24)
    else: add_arp_bar(p,b,c,'double16',26,20)
add_lead_melody(p,7,11,MEL_B2,0,0.90)
add_lead_melody(p,8,12,MEL_B2,0,0.55)
cell_add(p, 48, 15, note=49, inst=17, vol=32)

# Pattern 7 A3a climax
p = 7
crash(p,0,30)
for b in range(4): add_drums_bar(p,b,'full_drive')
snare_roll(p,3,(30,36,44),(13,14,15))
for b,c in enumerate(PROGS[p]):
    add_bass_bar(p,b,c,'16',0); add_sub_bar(p,b,c,30)
    add_pad_chord(p,b*16,c,16,24)
    add_arp_bar(p,b,c,'double16',28,22)
# shaker offbeats bars 0-2 on FX channel
for b in range(3):
    for r in range(1,16,2): shaker(p,b,r,18,ch=15)
cell_add(p, 48, 15, note=49, inst=17, vol=28)
add_lead_melody(p,7,11,MEL_A3a,0,1.0,3)
add_lead_melody(p,8,12,MEL_A3a,0,0.70,3)

# Pattern 8 A3b climax
p = 8
crash(p,0,28)
for b in range(4): add_drums_bar(p,b,'full_drive')
snare_roll(p,3,(30,36,44),(13,14,15))
for b,c in enumerate(PROGS[p]):
    add_bass_bar(p,b,c,'16',0); add_sub_bar(p,b,c,30)
    add_pad_chord(p,b*16,c,16,24)
    add_arp_bar(p,b,c,'double16',28,22)
for b in range(3):
    for r in range(1,16,2): shaker(p,b,r,18,ch=15)
cell_add(p, 48, 15, note=49, inst=17, vol=26)
add_lead_melody(p,7,11,MEL_A3b,0,1.0,3)
add_lead_melody(p,8,12,MEL_A3b,0,0.70,3)

# Pattern 9 outro / turnaround
p = 9
crash(p,0,28)
for b in range(4):
    add_drums_bar(p,b,'full_drive' if b < 3 else 'full')
# shorter final snare roll, no long tail across the loop point
snare_roll(p,3,(30,38),(13,14))
for b,c in enumerate(PROGS[p]):
    style = '8' if b < 2 else '16'
    add_bass_bar(p,b,c,style,2 if b<2 else 0); add_sub_bar(p,b,c,28)
    add_pad_chord(p,b*16,c,16,22)
    if b < 2: add_arp_bar(p,b,c,'ping16',26)
    else: add_arp_bar(p,b,c,'double16',28,22,skip_last=(b==3))
for b in range(3):
    for r in range(1,16,2): shaker(p,b,r,18,ch=15)
cell_add(p, 48, 15, note=49, inst=17, vol=32)
add_lead_melody(p,7,11,MEL_OUTRO,0,1.0)
add_lead_melody(p,8,12,MEL_OUTRO,0,0.65)

# --- loop-point cleanup: fade every lingering tail to zero during the final row ---
# remove the last 16th-note bass trigger so only its short predecessor can ring
cells.pop((p, 63, 3), None)
for ch in [0, 1, 3, 5, 6, 7, 8, 12]:
    cell_add(p, 63, ch, eff=10, par=0x0F)
# guarantee pads/sub reach zero as well (their own slides already nearly do this)
for ch in [9, 10, 11, 4]:
    cell_add(p, 63, ch, eff=10, par=0x0F)

# ---------------- sidechain-style ducking on snare rows ----------------
# Snare hits gently duck pads/sub and slightly reduce bass/arp accents, improving punch and headroom.
snare_set = set()
for (pp, rr, cc), c in cells.items():
    if cc == 1 and 'note' in c:
        snare_set.add((pp, rr))

def set_actual_vol_raw(pat, row, ch, actual):
    c = cells.setdefault((pat, row, ch), {})
    c['vol'] = max(0, min(64, int(round(actual)))) + 16

# Reduce bass and arp note volumes on snare rows (they already have note cells)
for (pp, rr, cc), c in list(cells.items()):
    if cc in (3, 5, 6) and 'note' in c and (pp, rr) in snare_set and 'vol' in c:
        actual = c['vol'] - 16
        factor = 0.80
        c['vol'] = max(0, min(64, int(round(actual * factor)))) + 16

# Insert volume-only duck/restore cells on sustained pad and sub channels
for pp in range(10):
    sn_rows = sorted(r for (p2, r) in snare_set if p2 == pp)
    if not sn_rows:
        continue
    for ch in [9, 10, 11, 4]:
        cur = None
        cur_at = [None]*64
        for r in range(64):
            c = cells.get((pp, r, ch))
            if c and 'vol' in c:
                cur = c['vol'] - 16
            cur_at[r] = cur
        for r in sn_rows:
            base = cur_at[r]
            if base is None:
                continue
            factor = 0.55
            set_actual_vol_raw(pp, r, ch, base * factor)
            if r + 1 < 64 and (pp, r + 1) not in snare_set:
                nxt = cells.get((pp, r + 1, ch))
                if nxt is None or 'note' not in nxt:
                    restore = cur_at[r + 1] if cur_at[r + 1] is not None else base
                    set_actual_vol_raw(pp, r + 1, ch, restore)

# ---------------- checks & emit ----------------
if conflicts:
    print('NOTE CONFLICTS:', len(conflicts))
    for c in conflicts[:50]: print(' ', c)
    sys.exit(1)

# Ensure every pattern has 64 rows and every channel has at least? no need
calls = []
# New module
calls.append({'name':'module_new','arguments':{'channels':16,'name':'Neon Cipher'}})
# Load instruments
for idx, fn, name, pan, rel, fin, ls, ll in INSTRUMENTS:
    calls.append({'name':'sample_load','arguments':{'path':os.path.join(SAMPLE_DIR,fn),'instrument':idx,'sample':0}})
    args = {'instrument':idx,'sample':0,'name':name,'volume':64,'panning':pan,'relative_note':rel,'finetune':fin}
    if ll > 0:
        args.update({'flags':17,'loop_start':ls,'loop_length':ll})
    else:
        args.update({'flags':16,'loop_start':0,'loop_length':0})
    calls.append({'name':'sample_set','arguments':args})
    calls.append({'name':'instrument_set','arguments':{'instrument':idx,'name':name}})

# Song metadata and orders
num_patterns = 10
for pat in range(num_patterns):
    calls.append({'name':'pattern_clear','arguments':{'pattern':pat}})
    calls.append({'name':'pattern_set_length','arguments':{'pattern':pat,'rows':64}})
    calls.append({'name':'order_set','arguments':{'position':pat,'pattern':pat}})
calls.append({'name':'song_set','arguments':{'name':'Neon Cipher','bpm':150,'speed':6,'length':num_patterns,'loop_start':0,'channels':16}})

# Pattern cells
for (pat,row,ch), c in sorted(cells.items()):
    args = {'pattern':pat,'row':row,'channel':ch}
    if 'note' in c: args['note'] = c['note']
    if 'inst' in c: args['instrument'] = c['inst']
    if 'vol' in c: args['volume'] = c['vol']
    if 'eff' in c: args['effect'] = c['eff']
    if 'par' in c: args['effect_param'] = c['par']
    calls.append({'name':'pattern_set_cell','arguments':args})

# Save
calls.append({'name':'module_save','arguments':{'path':'/workspace/work/tune_build.xm','format':'xm'}})

batch_path = '/workspace/work/build_batch.json'
json.dump(calls, open(batch_path,'w'))
print('cells:', len(cells), 'calls:', len(calls), 'batch bytes:', os.path.getsize(batch_path))
