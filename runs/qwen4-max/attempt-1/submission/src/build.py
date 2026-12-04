import json, os, subprocess, sys

ROOT = '/workspace'
SAMP = os.path.join(ROOT, 'src', 'samples')
NAMES = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def N(s):
    if isinstance(s, int): return s
    if s in ('off','OFF'): return 97
    pc, octv = s[:-2], int(s[-1])
    return 1 + 12*octv + NAMES[pc]

CH = {
 'Am': dict(root='A-3', arp=0x37, bass='A-2', tones=['A-3','C-4','E-4']),
 'F':  dict(root='F-3', arp=0x47, bass='F-2', tones=['F-3','A-3','C-4']),
 'C':  dict(root='C-4', arp=0x47, bass='C-3', tones=['C-4','E-4','G-4']),
 'G':  dict(root='G-3', arp=0x47, bass='G-2', tones=['G-3','B-3','D-4']),
 'Dm': dict(root='D-4', arp=0x37, bass='D-3', tones=['D-4','F-4','A-4']),
 'E':  dict(root='E-4', arp=0x47, bass='E-2', tones=['E-4','G#4','B-4']),
}

# instruments: 1 lead, 2 double, 3 arp, 4 bass, 5 kick, 6 snare, 7 hat, 8 openhat, 9 crash, 10 pad
I_LEAD, I_DBL, I_ARP, I_BASS, I_KICK, I_SN, I_HAT, I_OH, I_CR, I_PAD = range(1, 11)
C_LEAD, C_DBL, C_ARP, C_BASS, C_KICK, C_SN, C_HAT, C_OH = range(8)

cells = {}  # (pat,row,ch) -> dict
def put(p, r, ch, note=0, instr=0, vol=0, eff=0, param=0):
    if r < 0 or r >= 64: return
    key = (p, r, ch)
    d = cells.setdefault(key, {})
    if note: d['note'] = N(note) if not isinstance(note, int) else note
    if instr: d['instrument'] = instr
    if vol: d['volume'] = vol
    if eff is not None and (eff or param): d['effect'] = eff; d['effect_param'] = param

def off(p, r, ch):
    cells[(p, r, ch)] = {'note': 97}

# ---------- melodies (row, note, len) ----------
MELA = [
 [(0,'A-4',2),(2,'C-5',2),(4,'E-5',4),(8,'D-5',2),(10,'C-5',2),(12,'A-4',4)],
 [(0,'C-5',2),(2,'A-4',2),(4,'F-5',4),(8,'E-5',2),(10,'C-5',2),(12,'D-5',4)],
 [(0,'E-5',2),(2,'G-5',2),(4,'E-5',4),(8,'C-5',2),(10,'D-5',2),(12,'E-5',4)],
 [(0,'D-5',2),(2,'B-4',2),(4,'G-5',4),(8,'D-5',2),(10,'B-4',2),(12,'G-4',4)],
 [(0,'A-5',4),(4,'E-5',2),(6,'C-5',2),(8,'A-4',2),(10,'C-5',2),(12,'E-5',4)],
 [(0,'F-5',4),(4,'C-5',2),(6,'A-4',2),(8,'C-5',2),(10,'F-5',2),(12,'A-5',4)],
 [(0,'A-5',2),(2,'F-5',2),(4,'D-5',4),(8,'E-5',2),(10,'F-5',2),(12,'A-5',4)],
 [(0,'G#5',4),(4,'E-5',2),(6,'B-4',2),(8,'G#4',2),(10,'B-4',2),(12,'E-5',2),(14,'G#5',2)],
]
MELB = [
 [(0,'A-5',6),(6,'F-5',2),(8,'C-5',4),(12,'F-5',4)],
 [(0,'B-5',6),(6,'G-5',2),(8,'D-5',4),(12,'G-5',4)],
 [(0,'C-6',4),(4,'A-5',4),(8,'E-5',4),(12,'C-5',4)],
 [(0,'A-5',8),(8,'E-5',4),(12,'C-5',2),(14,'D-5',2)],
 [(0,'F-5',6),(6,'A-5',2),(8,'C-6',4),(12,'A-5',4)],
 [(0,'G-5',6),(6,'B-5',2),(8,'D-6',4),(12,'B-5',4)],
 [(0,'G#5',4),(4,'B-5',4),(8,'E-6',6),(14,'D-6',2)],
 [(0,'B-5',4),(4,'G#5',4),(8,'E-5',4),(12,'G#5',2),(14,'B-5',2)],
]
MEL_BD = [
 [(0,'E-5',8),(8,'C-5',4),(12,'A-4',4)],
 [(0,'C-5',8),(8,'A-4',8)],
 [(0,'D-5',8),(8,'F-5',4),(12,'A-5',4)],
 [(0,'G#5',8),(8,'B-5',4),(12,'E-5',4)],
]
MEL_BU = [
 [(0,'E-5',4),(4,'C-5',4),(8,'A-4',8)],
 [(0,'F-5',4),(4,'C-5',4),(8,'A-4',8)],
 [(0,'D-5',4),(4,'F-5',4),(8,'A-5',8)],
 [(0,'E-5',4),(4,'G#5',4),(8,'B-5',4),(12,'E-6',4)],
]
MEL_OUT = [
 [(0,'A-5',4),(4,'E-5',2),(6,'C-5',2),(8,'A-4',8)],
 [(0,'C-5',4),(4,'F-5',4),(8,'E-5',8)],
 [(0,'D-5',8),(8,'A-4',8)],
 [(0,'E-5',4),(4,'G#5',4),(8,'B-5',8)],
]
TEASER0 = [(48,'A-4',4),(52,'C-5',4),(56,'E-5',8)]
TEASER1 = [(32,'A-4',2),(34,'C-5',2),(36,'E-5',4),(40,'A-5',8),
           (48,'G#5',4),(52,'B-5',4),(56,'E-6',4),(60,'B-5',2),(62,'G#5',2)]

SCALE = [9,11,0,2,4,5,7]  # A minor
def third_above(n):
    if n == 97: return 97
    pc = (n - 1) % 12
    if pc == 8:  # G# -> B
        return n + 3
    deg = SCALE.index(pc)
    tgt = SCALE[(deg+2) % 7]
    delta = (tgt - pc) % 12
    t = n + delta
    if t > N('E-6'): t -= 12
    return t

def lead_events(pats, melbars, basevol):
    """return list of (globalrow, note, len, vol) across patterns (16 rows/bar)."""
    ev = []
    for bi, bar in enumerate(melbars):
        for (r, nt, ln) in bar:
            g = bi*16 + r
            v = basevol + (2 if r % 4 == 0 else -4)
            ev.append((g, N(nt), ln, v))
    return ev

def write_lead(pats, ev, vib=True):
    for (g, nt, ln, v) in ev:
        p, r = divmod(g, 64)
        if p >= len(pats): continue
        pp = pats[p]
        put(pp, r, C_LEAD, nt, I_LEAD, v)
        if vib and ln >= 6:
            for rr in range(r+2, r+ln):
                put(pp, rr, C_LEAD, eff=4, param=0x32)
    # note-offs where gaps >= 2 rows
    for i, (g, nt, ln, v) in enumerate(ev):
        end = g + ln
        nxt = ev[i+1][0] if i+1 < len(ev) else 10**9
        if nxt - end >= 2:
            p, r = divmod(end, 64)
            if p < len(pats) and r < 64:
                off(pats[p], r, C_LEAD)

def write_double(pats, ev, mode, volmul=0.42, fixedvol=None):
    if mode == 'echo':
        for (g, nt, ln, v) in ev:
            g2 = g + 3
            p, r = divmod(g2, 64)
            if p >= len(pats): continue
            vv = fixedvol if fixedvol else max(12, int(v*volmul))
            put(pats[p], r, C_DBL, nt, I_DBL, vv)
    else:
        for (g, nt, ln, v) in ev:
            p, r = divmod(g, 64)
            if p >= len(pats): continue
            h = third_above(nt)
            vv = fixedvol if fixedvol else 30
            put(pats[p], r, C_DBL, h, I_DBL, vv)

# ---------- arp / bass ----------
def arp_bar(p, bar, chord, instr=I_ARP, colvol=0):
    r0 = bar*16
    c = CH[chord]
    put(p, r0, C_ARP, c['root'], instr, colvol, 0, c['arp'])
    for r in range(r0+1, r0+16):
        put(p, r, C_ARP, eff=0, param=c['arp'])

def pad_arp_bar(p, bar, chord, vol=30):
    c = CH[chord]; r0 = bar*16
    seq = [0,1,2,1,0,1,2,1]
    for i, r in enumerate(range(r0, r0+16, 2)):
        put(p, r, C_ARP, c['tones'][seq[i]], I_PAD, vol)

def bass_bar(p, bar, chord, style='std', vol=0):
    c = CH[chord]; r0 = bar*16; R = N(c['bass'])
    if style == 'long':
        put(p, r0, C_BASS, R, I_BASS, vol or 44)
        return
    if style == 'half':
        put(p, r0, C_BASS, R, I_BASS, vol or 50)
        put(p, r0+8, C_BASS, R, I_BASS, vol or 44)
        return
    rows = [0,2,4,6,8,10,12,14]
    notes = [R,R,R,R,R,R,R+12,R+7]
    vols = [58,46,54,46,58,46,54,50]
    for r, nt, v in zip(rows, notes, vols):
        put(p, r0+r, C_BASS, nt, I_BASS, v if not vol else vol)
    if style == 'busy':
        put(p, r0+11, C_BASS, R, I_BASS, 40)
        put(p, r0+15, C_BASS, R+12, I_BASS, 44)

# ---------- drums ----------
def drums_bar(p, bar, style, odd_open=True):
    r0 = bar*16
    K, S, H, O = I_KICK, I_SN, I_HAT, I_OH
    if style == 'basic':
        for r in (0,8): put(p, r0+r, C_KICK, 'C-4', K, 56)
        for r in (4,12): put(p, r0+r, C_SN, 'C-4', S, 58)
        for r in range(0,16,2):
            put(p, r0+r, C_HAT, 'C-4', H, 50 if r%4==0 else 40)
        if odd_open and bar%2==1: put(p, r0+14, C_OH, 'C-4', O, 44)
    elif style == 'busy':
        for r in (0,8,10): put(p, r0+r, C_KICK, 'C-4', K, 56 if r!=10 else 46)
        for r in (4,12): put(p, r0+r, C_SN, 'C-4', S, 58)
        for r in range(16):
            put(p, r0+r, C_HAT, 'C-4', H, 44 if r%4==0 else 32)
        if bar%2==1: put(p, r0+14, C_OH, 'C-4', O, 38)
    elif style == 'drive':
        for r in (0,4,8,12): put(p, r0+r, C_KICK, 'C-4', K, 54)
        for r in (4,12): put(p, r0+r, C_SN, 'C-4', S, 56)
        for r in (0,4,8,12): put(p, r0+r, C_HAT, 'C-4', H, 40)
        for r in (2,6,10,14): put(p, r0+r, C_OH, 'C-4', O, 34)
    elif style == 'half':
        put(p, r0, C_KICK, 'C-4', K, 44)
        put(p, r0+8, C_SN, 'C-4', S, 40)
        for r in range(0,16,2): put(p, r0+r, C_HAT, 'C-4', H, 26)
    elif style == 'soft':
        if bar in (0,2): put(p, r0, C_KICK, 'C-4', K, 34)
        for r in range(0,16,2): put(p, r0+r, C_HAT, 'C-4', H, 20)
        if bar==3: put(p, r0+14, C_OH, 'C-4', O, 22)

def snare_roll(p, r0, r1, v0, v1, pitch_rise=True):
    n = r1 - r0
    pitches = ['C-4','D-4','E-4','G-4','A-4','C-5','D-5','E-5']
    for i, r in enumerate(range(r0, r1)):
        v = int(v0 + (v1-v0)*i/max(1,n-1))
        nt = pitches[min(7, i*8//max(1,n))] if pitch_rise else 'C-4'
        put(p, r, C_SN, nt, I_SN, v)

def crash(p, r, vol=36):
    put(p, r, C_OH, 'C-4', I_CR, vol)

# ================= arrangement =================
P = list(range(15))
# --- P0 intro1 ---
chords0 = ['Am','F','C','G']
for b,c in enumerate(chords0):
    arp_bar(0,b,c, colvol=18 if b==0 else (24 if b==1 else 0))
    bass_bar(0,b,c)
    if b==0:
        for r in range(0,16,2): put(0,r,C_HAT,'C-4',I_HAT,26)
    elif b==1:
        for r in (0,8): put(0,b*16+r,C_KICK,'C-4',I_KICK,50)
        for r in range(0,16,2): put(0,b*16+r,C_HAT,'C-4',I_HAT,32)
    else:
        drums_bar(0,b,'basic')
crash(0,0,18)
ev0 = [(g,nt,ln,48) for (g,nt,ln,v) in lead_events([0], [TEASER0], 48)]
write_lead([0], ev0, vib=False); write_double([0], ev0, 'echo', fixedvol=18)
# --- P1 intro2 ---
chords1 = ['Am','F','Dm','E']
for b,c in enumerate(chords1):
    arp_bar(1,b,c); bass_bar(1,b,c); drums_bar(1,b,'basic')
ev1 = lead_events([1], [TEASER1], 48)
write_lead([1], ev1); write_double([1], ev1, 'echo', fixedvol=18)
snare_roll(1, 60, 64, 34, 46)
# --- A sections helper ---
def A_section(pats, mel, mode, dstyle, crashvol=0, fill=None):
    chords = ['Am','F','C','G','Am','F','Dm','E']
    for i,p in enumerate(pats):
        for b in range(4):
            c = chords[i*4+b]
            arp_bar(p,b,c); bass_bar(p,b,c, 'busy' if dstyle=='busy' else 'std')
            drums_bar(p,b,dstyle)
    ev = lead_events(pats, mel, 54)
    write_lead(pats, ev); write_double(pats, ev, mode)
    if crashvol: crash(pats[0], 0, crashvol)
    if fill: fill(pats)
def B_section(pats, mel, mode, crashvol=0, fill=None):
    chords = ['F','G','Am','Am','F','G','E','E']
    for i,p in enumerate(pats):
        for b in range(4):
            c = chords[i*4+b]
            arp_bar(p,b,c); bass_bar(p,b,c)
            drums_bar(p,b,'drive')
    ev = lead_events(pats, mel, 54)
    write_lead(pats, ev); write_double(pats, ev, mode)
    if crashvol: crash(pats[0], 0, crashvol)
    if fill: fill(pats)

def fill_light(pats):
    p = pats[-1]
    snare_roll(p, 60, 64, 34, 48)
def fill_med(pats):
    p = pats[-1]
    snare_roll(p, 56, 64, 30, 54)
    put(p, 58, C_KICK, 'C-4', I_KICK, 48)

A_section([2,3], MELA, 'echo', 'basic', crashvol=32, fill=fill_light)
B_section([4,5], MELB, 'harmony', fill=fill_light)
# --- P6 breakdown ---
chords_bd = ['Am','F','Dm','E']
for b,c in enumerate(chords_bd):
    pad_arp_bar(6,b,c, vol=30)
    bass_bar(6,b,c,'long')
    drums_bar(6,b,'soft')
ev6 = lead_events([6], MEL_BD, 44)
write_lead([6], ev6); write_double([6], ev6, 'echo', fixedvol=16)
# --- P7 buildup ---
for b,c in enumerate(chords_bd):
    arp_bar(7,b,c, colvol=20 if b==0 else (26 if b==1 else 0))
    bass_bar(7,b,c)
    if b<2: drums_bar(7,b,'basic')
    elif b==2:
        drums_bar(7,b,'basic')
        for r in range(16): put(7,32+r,C_HAT,'C-4',I_HAT,32 if r%2==0 else 22)
        snare_roll(7, 40, 48, 22, 42)
    else:
        for r in (0,4,8,12): put(7,48+r,C_KICK,'C-4',I_KICK,56)
        snare_roll(7, 48, 64, 26, 62)
        for r in range(16):
            put(7,48+r,C_HAT, 49 + r*8//16, I_HAT, 28 + r)
ev7 = lead_events([7], MEL_BU, 50)
write_lead([7], ev7); write_double([7], ev7, 'echo', fixedvol=18)
# --- A' B' A'' ---
A_section([8,9], MELA, 'harmony', 'busy', crashvol=32, fill=fill_med)
B_section([10,11], MELB, 'harmony', crashvol=30, fill=fill_med)
A_section([12,13], MELA, 'echo', 'basic', crashvol=30)
put(13, 62, C_SN, 'E-4', I_SN, 40); put(13, 63, C_SN, 'G-4', I_SN, 46)
put(13, 62, C_OH, 'C-4', I_OH, 24)
# --- P14 outro ---
chords_out = ['Am','F','Dm','E']
for b,c in enumerate(chords_out):
    arp_bar(14,b,c)
    if b<2:
        bass_bar(14,b,c); drums_bar(14,b,'basic')
    elif b==2:
        bass_bar(14,b,c,'half'); drums_bar(14,b,'half')
    else:
        bass_bar(14,b,c)
        put(14,48,C_KICK,'C-4',I_KICK,52)
        for r in range(0,16,2): put(14,48+r,C_HAT,'C-4',I_HAT,30)
        snare_roll(14, 56, 64, 36, 62)
        for i,r in enumerate(range(48,56,2)): put(14,r,C_SN,'C-4',I_SN,22+i*3)
crash(14,0,28)
off(14, 63, C_DBL)
off(14, 63, C_LEAD)
ev14 = lead_events([14], MEL_OUT, 50)
write_lead([14], ev14); write_double([14], ev14, 'echo', fixedvol=15)

# ================= emit =================
calls = []
calls.append({"name":"module_new","arguments":{"channels":8,"name":"KEYGEN SUNRISE"}})
meta = [
 (1,'lead.wav','LEAD PULSE 25',56,165,17,0,32),
 (2,'double.wav','DOUBLE PULSE',44,90,17,0,32),
 (3,'arp.wav','ARP PULSE 12',30,195,17,0,32),
 (4,'bass.wav','PWM BASS',52,128,17,0,64),
 (5,'kick.wav','KICK',62,128,16,0,0),
 (6,'snare.wav','SNARE',54,110,16,0,0),
 (7,'hat.wav','HAT',30,178,16,0,0),
 (8,'openhat.wav','OPEN HAT',32,185,16,0,0),
 (9,'crash.wav','CRASH',34,65,16,0,0),
 (10,'pad.wav','TRI PAD',42,128,17,0,32),
]
for (i,fn,nm,vol,pan,flags,ls,ll) in meta:
    calls.append({"name":"sample_load","arguments":{"path":os.path.join(SAMP,fn),"instrument":i,"sample":0}})
    a = {"instrument":i,"sample":0,"name":nm,"volume":vol,"panning":pan,"flags":flags}
    if flags & 1: a["loop_start"]=ls; a["loop_length"]=ll
    calls.append({"name":"sample_set","arguments":a})
    calls.append({"name":"instrument_set","arguments":{"instrument":i,"name":nm}})
calls.append({"name":"song_set","arguments":{"name":"KEYGEN SUNRISE","bpm":150,"speed":6,"length":15,"loop_start":2}})
for pos in range(15):
    calls.append({"name":"order_set","arguments":{"position":pos,"pattern":pos}})
for p in range(15):
    calls.append({"name":"pattern_set_length","arguments":{"pattern":p,"rows":64}})
for (p,r,ch),d in sorted(cells.items()):
    a = {"pattern":p,"row":r,"channel":ch}
    a.update(d)
    calls.append({"name":"pattern_set_cell","arguments":a})
json.dump(calls, open(os.path.join(ROOT,'src','build.json'),'w'))
print("calls:", len(calls), "cells:", len(cells))
