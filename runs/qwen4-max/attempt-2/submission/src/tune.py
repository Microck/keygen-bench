"""KEYGEN TUNE -- original composition, arrangement and pattern data."""
import numpy as np, sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xmwrite import Module, Instrument, Sample, Pattern, volbyte
import synth as S, sounds as SND

BPM = 132
SPEED = 6
ROWS = 16           # one bar per pattern
NCH = 16

# ---------------------------------------------------------------- note names
_LET = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def N(s):
    if s in (0, None, ''): return 0
    if isinstance(s, int): return s
    i = 0; pc = _LET[s[0]]; i = 1
    while i < len(s) and s[i] in '#b':
        pc += 1 if s[i] == '#' else -1; i += 1
    if s[i] == '-': i += 1
    octv = int(s[i:])
    return 12*octv + pc + 1          # C-4 -> 49

# ---------------------------------------------------------------- chords
CH = {
 'Am': ('A-4','C-5','E-5'), 'F': ('F-4','A-4','C-5'), 'C': ('C-4','E-4','G-4'),
 'G':  ('G-4','B-4','D-5'), 'Dm':('D-4','F-4','A-4'), 'E': ('E-4','G#4','B-4'),
 'Em': ('E-4','G-4','B-4'),
}
ROOT = {'Am':'A-2','F':'F-2','C':'C-3','G':'G-2','Dm':'D-3','E':'E-2','Em':'E-2'}
SCALE = {  # diatonic material per chord (pitch classes, ascending from root)
 'Am':[9,11,0,2,4,5,7], 'F':[5,7,9,11,0,2,4], 'C':[0,2,4,5,7,9,11],
 'G':[7,9,11,0,2,4,6], 'Dm':[2,4,5,7,9,11,0], 'E':[4,6,8,9,11,0,2],
 'Em':[4,6,7,9,11,0,2],
}
def chord_notes(c): return [N(x) for x in CH[c]]
def scale_of(c): return SCALE[c]

def harm_note(lead, chord, steps=-2):
    """consonant harmony: nearest chord tone a third/fourth below the lead"""
    pcs = [x % 12 for x in chord_notes(chord)]
    cands = []
    for oct in (-2, -1, 0):
        for pc in pcs:
            n = lead + 12*oct + ((pc - lead) % 12) - 12
            if n < lead: cands.append(n)
    cands = sorted(set(cands), reverse=True)
    for pref in ((3,4,5),(7,8,9),(12,),(10,11),(2,),(1,6)):
        for n in cands:
            if lead - n in pref: return n
    return cands[0] if cands else lead - 3

# ---------------------------------------------------------------- channels
LEAD, LEAD2, ARPL, ARPR, BASS, PAD1, PAD2, PAD3, KICK, SNARE, HAT, OPEN, BELL, CLAP, FX, TOM = range(16)
# instruments
I_LEAD, I_LEAD2, I_ARP, I_ARPR, I_BASS, I_PAD, I_PADC, I_PADR, I_BELL, I_KICK, I_SNARE, I_HAT, I_OPEN, I_CRASH, I_CLAP, I_TOM, I_RISER, I_IMPACT = range(1, 19)
PADINS = (I_PAD, I_PADC, I_PADR)

MIXG = 1.12
MIX = {LEAD:0.86, LEAD2:0.78, ARPL:0.84, ARPR:0.84, BASS:0.70,
       PAD1:0.58, PAD2:0.58, PAD3:0.58, KICK:0.70, SNARE:0.96,
       HAT:1.45, OPEN:1.30, BELL:0.86, CLAP:0.96, FX:0.78, TOM:0.88}
PAN = {LEAD:98, LEAD2:164, ARPL:38, ARPR:218, BASS:128, PAD1:52, PAD2:128, PAD3:204,
       KICK:128, SNARE:134, HAT:172, OPEN:82, BELL:74, CLAP:122, FX:128, TOM:108}

class Song:
    def __init__(self, nbars):
        self.nbars = nbars
        self.total = nbars*ROWS
        self.cells = {}
        self.chord_at = []
    def cell(self, ch, row, **kw):
        d = self.cells.setdefault((ch, row), {})
        d.update(kw)
    def note(self, ch, row, note, inst, vol=64, dur=None, eff=0, param=0):
        if row >= self.total: return
        vol = int(round(vol*MIX.get(ch, 1.0)*MIXG))
        self.cell(ch, row, note=note, inst=inst, vol=volbyte(vol), eff=eff, param=param)
        if dur is not None:
            end = row + dur
            if end < self.total:
                nxt = self.cells.get((ch, end), {})
                if not nxt.get('note'):
                    self.cell(ch, end, eff=0x0E, param=0xC0)
    def fx(self, ch, row, eff, param):
        if row < self.total:
            self.cell(ch, row, eff=eff, param=param)
    def cut(self, ch, row):
        if row < self.total and not self.cells.get((ch, row), {}).get('note'):
            self.cell(ch, row, eff=0x0E, param=0xC0)

# ---------------------------------------------------------------- melodies
def mel(*bars):
    """bars: list of lists of (row, 'note', dur)"""
    return [[(r, N(n), d) for (r, n, d) in b] for b in bars]

A_MEL = mel(
 [(0,'E-5',2),(2,'C-5',2),(4,'A-4',4),(8,'A-4',2),(10,'C-5',2),(12,'E-5',2),(14,'D-5',2)],
 [(0,'F-5',4),(4,'E-5',2),(6,'C-5',2),(8,'A-4',6),(14,'G-4',2)],
 [(0,'G-5',2),(2,'E-5',2),(4,'C-5',4),(8,'D-5',2),(10,'E-5',2),(12,'G-5',4)],
 [(0,'D-5',4),(4,'B-4',2),(6,'D-5',2),(8,'G-5',6),(14,'F#5',2)],
 [(0,'E-5',2),(2,'A-5',4),(6,'G-5',2),(8,'E-5',4),(12,'C-5',2),(14,'D-5',2)],
 [(0,'F-5',4),(4,'A-5',4),(8,'G-5',2),(10,'F-5',2),(12,'E-5',4)],
 [(0,'D-5',2),(2,'F-5',2),(4,'A-5',4),(8,'G-5',2),(10,'F-5',2),(12,'E-5',2),(14,'D-5',2)],
 [(0,'B-4',2),(2,'E-5',2),(4,'G#5',4),(8,'B-5',4),(12,'G#5',2),(14,'E-5',2)],
)
A_MEL2 = mel(
 [(0,'E-5',2),(2,'C-5',2),(4,'A-4',4),(8,'A-4',2),(10,'C-5',2),(12,'E-5',2),(14,'D-5',2)],
 [(0,'F-5',4),(4,'E-5',2),(6,'C-5',2),(8,'A-4',6),(14,'G-4',2)],
 [(0,'G-5',2),(2,'E-5',2),(4,'C-5',4),(8,'D-5',2),(10,'E-5',2),(12,'G-5',4)],
 [(0,'D-5',4),(4,'B-4',2),(6,'D-5',2),(8,'G-5',6),(14,'F#5',2)],
 [(0,'A-5',4),(4,'E-5',2),(6,'C-5',2),(8,'A-5',2),(10,'G-5',2),(12,'E-5',4)],
 [(0,'F-5',2),(2,'A-5',2),(4,'C-6',4),(8,'A-5',4),(12,'G-5',2),(14,'F-5',2)],
 [(0,'A-5',2),(2,'F-5',2),(4,'D-5',4),(8,'F-5',2),(10,'A-5',2),(12,'D-6',4)],
 [(0,'B-5',2),(2,'G#5',2),(4,'E-5',4),(8,'G#5',2),(10,'B-5',2),(12,'E-6',4)],
)
B_MEL = mel(
 [(0,'C-5',2),(2,'F-5',2),(4,'A-5',4),(8,'G-5',2),(10,'F-5',2),(12,'C-5',4)],
 [(0,'D-5',2),(2,'G-5',2),(4,'B-5',4),(8,'A-5',2),(10,'G-5',2),(12,'D-5',4)],
 [(0,'E-5',2),(2,'G-5',2),(4,'B-5',4),(8,'A-5',2),(10,'G-5',2),(12,'E-5',4)],
 [(0,'A-5',6),(6,'G-5',2),(8,'E-5',4),(12,'C-5',2),(14,'D-5',2)],
 [(0,'F-5',2),(2,'A-5',2),(4,'C-6',4),(8,'A-5',2),(10,'G-5',2),(12,'F-5',4)],
 [(0,'G-5',2),(2,'B-5',2),(4,'D-6',4),(8,'B-5',2),(10,'G-5',2),(12,'D-5',4)],
 [(0,'E-5',2),(2,'G-5',2),(4,'C-6',6),(10,'B-5',2),(12,'G-5',4)],
 [(0,'G#5',2),(2,'B-5',2),(4,'E-6',4),(8,'D-6',2),(10,'B-5',2),(12,'G#5',4)],
)
BREAK_MEL = mel(
 [(0,'A-5',12),(12,'C-6',4)],
 [(0,'E-6',8),(8,'C-6',8)],
 [(0,'F-5',12),(12,'A-5',4)],
 [(0,'C-6',8),(8,'A-5',8)],
 [(0,'G-5',12),(12,'E-5',4)],
 [(0,'C-6',16)],
 [(0,'B-5',8),(8,'G#5',8)],
 [(0,'E-5',8),(8,'B-5',8)],
)
C_MEL = mel(
 [(0,'A-5',2),(2,'E-5',2),(4,'A-5',2),(6,'C-6',2),(8,'E-6',4),(12,'C-6',2),(14,'A-5',2)],
 [(0,'G-5',2),(2,'D-5',2),(4,'G-5',2),(6,'B-5',2),(8,'D-6',4),(12,'B-5',2),(14,'G-5',2)],
 [(0,'F-5',2),(2,'C-5',2),(4,'F-5',2),(6,'A-5',2),(8,'C-6',4),(12,'A-5',2),(14,'F-5',2)],
 [(0,'E-5',2),(2,'B-4',2),(4,'E-5',2),(6,'G#5',2),(8,'B-5',4),(12,'G#5',2),(14,'E-5',2)],
 [(0,'A-5',2),(2,'C-6',2),(4,'E-6',2),(6,'A-6',2),(8,'G-6',4),(12,'E-6',2),(14,'C-6',2)],
 [(0,'G-5',2),(2,'B-5',2),(4,'D-6',2),(6,'G-6',2),(8,'F-6',4),(12,'D-6',2),(14,'B-5',2)],
 [(0,'F-5',2),(2,'A-5',2),(4,'C-6',2),(6,'F-6',2),(8,'E-6',4),(12,'C-6',2),(14,'A-5',2)],
 [(0,'E-5',2),(2,'G#5',2),(4,'B-5',2),(6,'E-6',2),(8,'G#6',4),(12,'E-6',2),(14,'B-5',2)],
)

A_PROG = ['Am','F','C','G','Am','F','Dm','E']
B_PROG = ['F','G','Em','Am','F','G','C','E']
BRK_PROG = ['Am','Am','F','F','C','C','E','E']
C_PROG = ['Am','G','F','E','Am','G','F','E']
OUT_PROG = ['Am','F','Dm','E']

# ---------------------------------------------------------------- build
def build():
    sections = []
    sections += [('intro', c, i) for i, c in enumerate(['Am','F','C','G','Am','F','Dm','E'])]
    sections += [('A', c, i) for i, c in enumerate(A_PROG*2)]
    sections += [('B', c, i) for i, c in enumerate(B_PROG)]
    sections += [('break', c, i) for i, c in enumerate(BRK_PROG)]
    sections += [('A2', c, i) for i, c in enumerate(A_PROG*2)]
    sections += [('B2', c, i) for i, c in enumerate(B_PROG)]
    sections += [('C', c, i) for i, c in enumerate(C_PROG)]
    sections += [('outro', c, i) for i, c in enumerate(OUT_PROG)]
    nbars = len(sections)
    sg = Song(nbars)
    sg.chord_at = [c for (_, c, _) in sections]

    # ---- lead vibrato helper
    def vibrato(ch, row, dur, speed=5, depth=2):
        for r in range(row, min(row+dur, sg.total)):
            if r == row: continue
            if sg.cells.get((ch, r), {}).get('note'): continue
            sg.fx(ch, r, 4, (speed << 4) | depth)

    def write_mel(ch, inst, bars, start_bar, vol=48, vib=True, transpose=0, slides=None):
        slides = slides or {}
        for bi, bar in enumerate(bars):
            base = (start_bar+bi)*ROWS
            chord = sg.chord_at[start_bar+bi]
            for (r, n, d) in bar:
                n = n + transpose
                sp = slides.get((bi, r))
                if sp:
                    sg.note(ch, base+r, n, inst, vol, dur=d, eff=3, param=sp)
                else:
                    sg.note(ch, base+r, n, inst, vol, dur=d)
                    if vib and d >= 4: vibrato(ch, base+r, d)

    # ================= INTRO =================
    for i in range(8):
        b = i*ROWS; c = sg.chord_at[i]
        cn = chord_notes(c); root = N(ROOT[c])
        # arp
        arp_seq = [cn[0], cn[1], cn[2], cn[0]+12, cn[2], cn[1]]
        v = 34 if i < 4 else 36
        for r in range(16):
            sg.note(ARPL, b+r, arp_seq[r % 6], I_ARP, v)
            sg.note(ARPR, b+r, arp_seq[(r-1) % 6], I_ARPR, int(v*0.55))
        # bass
        if True:
            basspat = [(0,root),(3,root),(6,root+12),(8,root),(11,root),(14,root+7)]
            for (r, n) in basspat: sg.note(BASS, b+r, n, I_BASS, 44 if i >= 4 else 32)
        # pads swell
        if True:
            for k, (ch, pi) in enumerate(zip((PAD1, PAD2, PAD3), PADINS)):
                sg.note(ch, b, cn[k]-12, pi, (12+2*i) if i < 4 else 20, dur=16)
        # hats
        if i >= 1:
            for r in range(0, 16, 2):
                sg.note(HAT, b+r, N('C-4'), I_HAT, 16 if r % 4 else 22)
        if i >= 4:
            for r in (0, 8): sg.note(KICK, b+r, N('C-4'), I_KICK, 52)
            for r in (4, 12): sg.note(CLAP, b+r, N('C-4'), I_CLAP, 30)
        if i == 7:
            for r in range(12, 16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 26+4*(r-12))
            sg.note(OPEN, b+14, N('C-4'), I_OPEN, 26)
    # foreshadow the hook just before the drop
    for (r, n, d) in [(8,'E-5',2),(10,'C-5',2),(12,'A-4',4)]:
        sg.note(LEAD, 7*ROWS+r, N(n), I_LEAD, 30, dur=d)
    sg.note(FX, 6*ROWS, N('C-4'), I_RISER, 30)   # 2 bar riser into the drop
    sg.note(FX, 8*ROWS, N('C-4'), I_IMPACT, 46)
    sg.note(OPEN, 8*ROWS, N('C-4'), I_CRASH, 40)

    # ================= A (16 bars) =================
    write_mel(LEAD, I_LEAD, A_MEL, 8, vol=48)
    write_mel(LEAD, I_LEAD, A_MEL2, 16, vol=48, slides={(7,12):0x20})
    for i in range(8, 24):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c); root = N(ROOT[c])
        seq = [cn[0], cn[1], cn[2], cn[0]+12, cn[2], cn[1]]
        if (i-8) % 8 >= 4: seq = [cn[0]+12, cn[2], cn[1], cn[0], cn[1], cn[2]]
        for r in range(16):
            if r % 2 == 0: sg.note(ARPL, b+r, seq[(r+i) % 6], I_ARP, 31)
            else:          sg.note(ARPR, b+r, seq[(r+i) % 6], I_ARPR, 29)
        basspat = [(0,root),(3,root),(6,root+12),(8,root),(10,root),(12,root+12),(14,root+7)]
        for (r, n) in basspat: sg.note(BASS, b+r, n, I_BASS, 48)
        for k, (ch, pi) in enumerate(zip((PAD1, PAD2, PAD3), PADINS)):
            sg.note(ch, b, cn[k]-12, pi, 17, dur=16)
        # drums
        for r in (0, 8): sg.note(KICK, b+r, N('C-4'), I_KICK, 54)
        if i % 4 == 3: sg.note(KICK, b+14, N('C-4'), I_KICK, 44)
        if i % 8 == 7: sg.note(KICK, b+10, N('C-4'), I_KICK, 46)
        for r in (4, 12): sg.note(CLAP, b+r, N('C-4'), I_CLAP, 34)
        for r in range(0, 16, 2):
            if r in (6, 14) and i % 2 == 1: continue
            sg.note(HAT, b+r, N('C-4'), I_HAT, 20 if r % 4 else 26)
        if i % 2 == 1:
            sg.note(OPEN, b+14, N('C-4'), I_OPEN, 22)
        if i % 8 == 7:
            for r in range(12, 16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 24+3*(r-12))
        if i in (8, 16): sg.note(OPEN, b, N('C-4'), I_CRASH, 34)
    # counter bell answers in A
    for i in (11, 15, 19, 23):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c)
        sg.note(BELL, b+6, cn[2]+12, I_BELL, 22)
        sg.note(BELL, b+14, cn[1]+12, I_BELL, 18)

    # ================= B (8 bars) =================
    write_mel(LEAD, I_LEAD, B_MEL, 24, vol=50, slides={(7,4):0x20})
    for i in range(24, 32):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c); root = N(ROOT[c])
        seq = [cn[0], cn[2], cn[1], cn[0]+12, cn[1], cn[2]]
        for r in range(16):
            if r % 2 == 0: sg.note(ARPL, b+r, seq[(r+i) % 6], I_ARP, 29)
            else:          sg.note(ARPR, b+r, seq[(r+i) % 6], I_ARPR, 27)
        basspat = [(0,root),(2,root),(4,root+12),(6,root),(8,root),(10,root+12),(12,root),(14,root+7)]
        for (r, n) in basspat: sg.note(BASS, b+r, n, I_BASS, 46)
        for k, (ch, pi) in enumerate(zip((PAD1, PAD2, PAD3), PADINS)):
            sg.note(ch, b, cn[k]-12, pi, 18, dur=16)
        for r in (0, 6, 8): sg.note(KICK, b+r, N('C-4'), I_KICK, 54)
        for r in (4, 12): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 40)
        for r in range(0, 16, 2):
            sg.note(HAT, b+r, N('C-4'), I_HAT, 18 if r % 4 else 25)
        for r in (2, 10): sg.note(OPEN, b+r, N('C-4'), I_OPEN, 18)
        if i == 31:
            for r in range(8, 16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 22+2*(r-8))
    sg.note(OPEN, 24*ROWS, N('C-4'), I_CRASH, 36)

    # ================= BREAK (8 bars) =================
    write_mel(BELL, I_BELL, BREAK_MEL, 32, vol=34, vib=False)
    for i in range(32, 40):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c); root = N(ROOT[c])
        for k, (ch, pi) in enumerate(zip((PAD1, PAD2, PAD3), PADINS)):
            sg.note(ch, b, cn[k]-12, pi, 23, dur=16)
        # soft arp, half speed
        seq = [cn[0], cn[1], cn[2], cn[0]+12]
        for r in range(0, 16, 2):
            sg.note(ARPL, b+r, seq[(r//2) % 4], I_ARP, 14)
            sg.note(ARPR, b+r+1, seq[(r//2) % 4], I_ARPR, 8)
        if i >= 34:
            sg.note(BASS, b, root, I_BASS, 34, dur=8)
            sg.note(BASS, b+8, root, I_BASS, 30, dur=8)
        if i >= 36:
            for r in (0, 8): sg.note(KICK, b+r, N('C-4'), I_KICK, 40)
            for r in range(0, 16, 2): sg.note(HAT, b+r, N('C-4'), I_HAT, 14)
        if i == 38:
            for r in range(0, 16, 2): sg.note(HAT, b+r, N('C-4'), I_HAT, 18)
        if i == 38:
            sg.note(FX, b, N('C-4'), I_RISER, 32)
        if i == 39:
            for r in range(16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 16+2*r)
    # lead whisper at the end of the break
    sg.note(LEAD, 39*ROWS+12, N('E-5'), I_LEAD, 30, dur=4)
    sg.note(FX, 40*ROWS, N('C-4'), I_IMPACT, 50)
    sg.note(OPEN, 40*ROWS, N('C-4'), I_CRASH, 42)

    # ================= A2 (16 bars, with harmony) =================
    write_mel(LEAD, I_LEAD, A_MEL, 40, vol=50)
    write_mel(LEAD, I_LEAD, A_MEL2, 48, vol=50, slides={(7,12):0x20})
    for start, bars in ((40, A_MEL), (48, A_MEL2)):
        for bi, bar in enumerate(bars):
            c = sg.chord_at[start+bi]
            for (r, n, d) in bar:
                h = harm_note(n, c, -2)
                sg.note(LEAD2, (start+bi)*ROWS+r, h, I_LEAD2, 26, dur=d)
    for i in range(40, 56):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c); root = N(ROOT[c])
        seq = [cn[0], cn[1], cn[2], cn[0]+12, cn[2], cn[1]]
        if (i-40) % 8 >= 4: seq = [cn[0]+12, cn[2], cn[1], cn[0], cn[1], cn[2]]
        for r in range(16):
            if r % 2 == 0: sg.note(ARPL, b+r, seq[(r+i) % 6], I_ARP, 31)
            else:          sg.note(ARPR, b+r, seq[(r+i) % 6], I_ARPR, 29)
        basspat = [(0,root),(3,root),(6,root+12),(8,root),(10,root),(12,root+12),(14,root+7)]
        for (r, n) in basspat: sg.note(BASS, b+r, n, I_BASS, 50)
        for k, (ch, pi) in enumerate(zip((PAD1, PAD2, PAD3), PADINS)):
            sg.note(ch, b, cn[k]-12, pi, 16, dur=16)
        for r in (0, 8, 10): sg.note(KICK, b+r, N('C-4'), I_KICK, 55)
        for r in (4, 12): sg.note(CLAP, b+r, N('C-4'), I_CLAP, 36)
        for r in (4, 12): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 22)
        for r in range(0, 16, 2):
            if r in (6, 14) and i % 2 == 1: continue
            sg.note(HAT, b+r, N('C-4'), I_HAT, 20 if r % 4 else 27)
        if i % 2 == 1: sg.note(OPEN, b+14, N('C-4'), I_OPEN, 22)
        if i % 8 == 7:
            for r in range(12, 16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 26+3*(r-12))
            sg.note(TOM, b+14, N('C-4'), I_TOM, 30)
        if i in (40, 48): sg.note(OPEN, b, N('C-4'), I_CRASH, 36)
    for i in (43, 47, 51, 55):
        b = i*ROWS; cn = chord_notes(sg.chord_at[i])
        sg.note(BELL, b+6, cn[2]+12, I_BELL, 22)
        sg.note(BELL, b+14, cn[1]+12, I_BELL, 18)

    # ================= B2 (8 bars) =================
    write_mel(LEAD, I_LEAD, B_MEL, 56, vol=52, slides={(7,4):0x20})
    for bi, bar in enumerate(B_MEL):
        c = sg.chord_at[56+bi]
        for (r, n, d) in bar:
            sg.note(LEAD2, (56+bi)*ROWS+r, harm_note(n, c, -2), I_LEAD2, 27, dur=d)
    for i in range(56, 64):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c); root = N(ROOT[c])
        seq = [cn[0], cn[2], cn[1], cn[0]+12, cn[1], cn[2]]
        for r in range(16):
            if r % 2 == 0: sg.note(ARPL, b+r, seq[(r+i) % 6], I_ARP, 31)
            else:          sg.note(ARPR, b+r, seq[(r+i) % 6], I_ARPR, 29)
        basspat = [(0,root),(2,root),(4,root+12),(6,root),(8,root),(10,root+12),(12,root),(14,root+7)]
        for (r, n) in basspat: sg.note(BASS, b+r, n, I_BASS, 48)
        for k, (ch, pi) in enumerate(zip((PAD1, PAD2, PAD3), PADINS)):
            sg.note(ch, b, cn[k]-12, pi, 18, dur=16)
        for r in (0, 6, 8): sg.note(KICK, b+r, N('C-4'), I_KICK, 55)
        for r in (4, 12): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 42)
        for r in range(0, 16, 2): sg.note(HAT, b+r, N('C-4'), I_HAT, 19 if r % 4 else 26)
        for r in (2, 10): sg.note(OPEN, b+r, N('C-4'), I_OPEN, 19)
        if i == 63:
            for r in range(8, 16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 24+2*(r-8))
    sg.note(OPEN, 56*ROWS, N('C-4'), I_CRASH, 36)

    # ================= C climax (8 bars) =================
    write_mel(LEAD, I_LEAD, C_MEL, 64, vol=52, slides={(4,6):0x20,(7,8):0x18})
    for bi, bar in enumerate(C_MEL):
        c = sg.chord_at[64+bi]
        for (r, n, d) in bar:
            sg.note(LEAD2, (64+bi)*ROWS+r, harm_note(n, c, -2), I_LEAD2, 26, dur=d)
    for i in range(64, 72):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c); root = N(ROOT[c])
        seq = [cn[0], cn[1], cn[2], cn[0]+12, cn[2], cn[1]]
        for r in range(16):
            if r % 2 == 0: sg.note(ARPL, b+r, seq[(r+i) % 6], I_ARP, 33)
            else:          sg.note(ARPR, b+r, seq[(r+i) % 6], I_ARPR, 31)
        for r in range(0, 16, 2):
            n = root if (r//2) % 2 == 0 else root+12
            sg.note(BASS, b+r, n, I_BASS, 50)
        for k, (ch, pi) in enumerate(zip((PAD1, PAD2, PAD3), PADINS)):
            sg.note(ch, b, cn[k]-12, pi, 18, dur=16)
        for r in (0, 4, 8, 12): sg.note(KICK, b+r, N('C-4'), I_KICK, 54)
        for r in (4, 12): sg.note(CLAP, b+r, N('C-4'), I_CLAP, 36)
        for r in range(1, 16, 2): sg.note(HAT, b+r, N('C-4'), I_HAT, 15)
        for r in range(0, 16, 2): sg.note(HAT, b+r, N('C-4'), I_HAT, 24)
        for r in (2, 6, 10, 14): sg.note(OPEN, b+r, N('C-4'), I_OPEN, 16)
        if i == 64: sg.note(OPEN, b, N('C-4'), I_CRASH, 40)
        if i == 71:
            for r in range(8, 16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 26+2*(r-8))
            sg.note(TOM, b+12, N('C-4'), I_TOM, 32)
            sg.note(TOM, b+14, N('F-4'), I_TOM, 32)
    # thin out the last two climax bars so the loop lands softly
    for i in (70, 71):
        b = i*ROWS
        for r in range(16):
            for ch in (PAD1, PAD2, PAD3):
                pass
    # ================= OUTRO (4 bars) =================
    for i in range(72, 76):
        b = i*ROWS; c = sg.chord_at[i]; cn = chord_notes(c); root = N(ROOT[c])
        seq = [cn[0], cn[1], cn[2], cn[0]+12, cn[2], cn[1]]
        v = 30 if i < 74 else 26
        for r in range(16):
            sg.note(ARPL, b+r, seq[r % 6], I_ARP, v)
            sg.note(ARPR, b+r, seq[(r-1) % 6], I_ARP, int(v*0.55))
        basspat = [(0,root),(3,root),(6,root+12),(8,root),(11,root),(14,root+7)]
        for (r, n) in basspat: sg.note(BASS, b+r, n, I_BASS, 44 if i < 74 else 38)
        if i < 74:
            for r in (0, 8): sg.note(KICK, b+r, N('C-4'), I_KICK, 48)
            for r in (4, 12): sg.note(CLAP, b+r, N('C-4'), I_CLAP, 28)
        for r in range(0, 16, 2): sg.note(HAT, b+r, N('C-4'), I_HAT, 16 if r % 4 else 21)
        if i == 75:
            for r in range(12, 16): sg.note(SNARE, b+r, N('C-4'), I_SNARE, 22+4*(r-12))
            sg.note(OPEN, b+14, N('C-4'), I_OPEN, 24)
    # fade pads out of the last climax bars
    for ch in (PAD1, PAD2, PAD3):
        for r in range(70*ROWS, 72*ROWS):
            if not sg.cells.get((ch, r), {}).get('note'):
                sg.fx(ch, r, 0x0A, 0x02)
    # ---- bass walk-ups into every section change (E -> Am/F)
    for bar in (23, 31, 63, 71):
        b = bar*ROWS
        for r in range(12, 16):
            sg.cells.pop((BASS, b+r), None)
        for k, n in enumerate(['E-2','F#2','G#2','A-2']):
            sg.note(BASS, b+12+k, N(n), I_BASS, 46)
        sg.note(TOM, b+14, N('A-3'), I_TOM, 30)
    # keep-alive marker: ft2-clone expands wholly empty patterns to 64 rows
    for bar in range(sg.nbars):
        d = sg.cells.get((FX, bar*ROWS), {})
        if not d.get('eff'):
            sg.cell(FX, bar*ROWS, eff=8, param=PAN[FX])
    return sg, sections

# ---------------------------------------------------------------- samples
def make_instruments():
    lead, la, ll = SND.lead_wave()
    pad, pa, pl = SND.pad_wave()
    ins = []
    def add(name, data, vol, pan, ls=0, ll=0, lt=0, ft=0, rel=S.REL):
        ins.append(Instrument(name, [Sample(name[:22], data, volume=vol, panning=pan,
                                           loop_start=ls, loop_length=ll, loop_type=lt,
                                           finetune=ft, relnote=rel, bits=8)]))
    arp = SND.arp_wave(); bell = SND.bell_wave()
    G = 1.00   # level lives in the volume column, not the sample header
    def addv(name, data, vol, pan, ls=0, ll=0, lt=0, ft=0):
        add(name, data, max(1, int(round(vol*G))), pan, ls, ll, lt, ft)
    addv('lead pulse', lead, 64, PAN[LEAD], la, ll, 1)
    addv('lead double', lead, 64, PAN[LEAD2], la, ll, 1, ft=7)
    addv('arp pluck L', arp, 64, PAN[ARPL])
    addv('arp pluck R', arp, 64, PAN[ARPR])
    addv('chip bass', SND.bass_wave(), 64, PAN[BASS])
    addv('warm pad L', pad, 64, PAN[PAD1], pa, pl, 1)
    addv('warm pad C', pad, 64, PAN[PAD2], pa, pl, 1)
    addv('warm pad R', pad, 64, PAN[PAD3], pa, pl, 1)
    addv('glass bell', bell, 64, PAN[BELL])
    addv('kick', SND.kick_wave(), 64, PAN[KICK])
    addv('snare', SND.snare_wave(), 64, PAN[SNARE])
    addv('hat closed', SND.hat_wave(False), 64, PAN[HAT])
    addv('hat open', SND.hat_wave(True), 64, PAN[OPEN])
    addv('crash', SND.crash_wave(), 64, PAN[OPEN])
    addv('clap', SND.clap_wave(), 64, PAN[CLAP])
    addv('tom', SND.tom_wave(), 64, PAN[TOM])
    addv('riser',        SND.riser_wave(2, BPM), 46, PAN[FX])
    addv('impact', SND.impact_wave(), 64, PAN[FX])
    return ins

def main(out='/workspace/work/tune.xm', stem=None):
    sg, sections = build()
    if stem is not None:
        keep = set(stem)
        sg.cells = {k: v for k, v in sg.cells.items() if k[0] in keep}
    for bar in range(sg.nbars):
        d = sg.cells.get((FX, bar*ROWS), {})
        if not d.get('eff'):
            sg.cell(FX, bar*ROWS, eff=8, param=128)
    ins = make_instruments()
    # patterns: one per bar, deduplicated
    pats = []; order = []; index = {}
    for bar in range(sg.nbars):
        p = Pattern(ROWS, NCH)
        for r in range(ROWS):
            for ch in range(NCH):
                d = sg.cells.get((ch, bar*ROWS+r))
                if not d: continue
                p.set(r, ch, note=d.get('note', 0), inst=d.get('inst', 0),
                      vol=d.get('vol', 0), eff=d.get('eff', 0), param=d.get('param', 0))
        key = p.pack()
        h = hashlib.sha1(key).hexdigest()
        if h not in index:
            index[h] = len(pats); pats.append(p)
        order.append(index[h])
    m = Module('NEON KEYGEN', NCH, ins, pats, order, speed=SPEED, bpm=BPM, restart=0)
    n = m.save(out)
    print('bars', sg.nbars, 'patterns', len(pats), 'orders', len(order), 'bytes', n)
    print('duration', round(sg.nbars*ROWS*SPEED/(BPM*0.4), 2), 's')
    # ---- bass walk-ups into every section change (E -> Am/F)
    for bar in (23, 31, 63, 71):
        b = bar*ROWS
        for r in range(12, 16):
            sg.cells.pop((BASS, b+r), None)
        for k, n in enumerate(['E-2','F#2','G#2','A-2']):
            sg.note(BASS, b+12+k, N(n), I_BASS, 46)
        sg.note(TOM, b+14, N('A-3'), I_TOM, 30)
    # keep-alive marker: ft2-clone expands wholly empty patterns to 64 rows
    for bar in range(sg.nbars):
        d = sg.cells.get((FX, bar*ROWS), {})
        if not d.get('eff'):
            sg.cell(FX, bar*ROWS, eff=8, param=PAN[FX])
    return sg, sections

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?', default='/workspace/work/tune.xm')
    ap.add_argument('--stem', type=int, nargs='*')
    a = ap.parse_args()
    main(a.out, a.stem)
