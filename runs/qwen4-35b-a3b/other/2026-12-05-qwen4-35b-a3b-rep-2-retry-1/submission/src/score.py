"""Musical score for the keygen tune: patterns of cells across 20 channels."""
import sys, json
sys.path.insert(0, '/workspace/src')
from synth import shift, ni, note_int, nm

MAN = json.load(open('/workspace/wav/manifest.json'))
OFF = {e['inst']: e['off'] for e in MAN}
OFF.update({18: OFF[11], 19: OFF[12], 20: OFF[14]})   # duplicate instruments

BPM = 152
SPEED = 6
BAR = 16          # rows per bar
ROWS = 64         # rows per 4-bar pattern

CH = dict(KICK=0, SNARE=1, CLAP=2, HATC=3, HATO=4, BASSP=5, SUBS=6, LEAD=7, LEAD2=8,
          ARP=9, ARP2=10, STAB=11, STAB2=12, PLUCK=13, PAD=14, PAD2=15, CRASH=16,
          RISER=17, ZAP=18, IMPACT=19)
INST = dict(KICK=1, SNARE=2, CLAP=3, HATC=4, HATO=5, BASSP=7, SUBS=8, LEAD=9, LEAD2=10,
            ARP=11, ARP2=18, STAB=12, STAB2=19, PLUCK=13, PAD=14, PAD2=20, CRASH=6,
            RISER=15, ZAP=17, IMPACT=16)
DRUMCH = ('KICK', 'SNARE', 'CLAP', 'HATC', 'HATO')

TRI = {'m': [0, 3, 7, 12], 'M': [0, 4, 7, 12], 'dim': [0, 3, 6, 12],
       'sus': [0, 5, 7, 12], '7': [0, 4, 7, 10], 'm7': [0, 3, 7, 10]}

# chord table: name -> (sounding bass root, quality)
CHORDS = {
    'F#m':  ('F#1', 'm'),
    'F#m7': ('F#1', 'm7'),
    'D':    ('D-2', 'M'),
    'Dm':   ('D-2', 'm'),
    'A':    ('A-1', 'M'),
    'Am':   ('A-1', 'm'),
    'E':    ('E-2', 'M'),
    'Em':   ('E-2', 'm'),
    'Bm':   ('B-1', 'm'),
    'C#m':  ('C#2', 'm'),
    'G#dim': ('G#1', 'dim'),
    'F#':   ('F#1', 'M'),
}


def wnote(name, inst):
    """sounding note name -> written note integer for that instrument"""
    return shift(name, OFF[inst])



# ------------------------------------------------- register mapping helpers
ARP_REG, ARP_CAP = 55, 70      # F#4 .. A-5
STAB_REG, STAB_CAP = 43, 64    # F#3 .. E-5
PAD_REG, PAD_CAP = 31, 52      # F#2 .. E-4
LEAD_REG, LEAD_CAP = 55, 72    # F#4 .. B-5
PLUCK_REG, PLUCK_CAP = 55, 73  # F#4 .. C#6
BASS_REG, BASS_CAP = 19, 43    # F#1 .. F#3


def chord_tones(chord, base_low, cap=96):
    """triad of a chord mapped into a register whose floor is base_low"""
    root, q = CHORDS[chord]
    ri = note_int(root)
    base = base_low + ((ri - 19) % 12)
    tones = [base + o for o in TRI[q]]
    while max(tones) > cap:
        tones = [t - 12 for t in tones]
    while min(tones) < base_low - 12:
        tones = [t + 12 for t in tones]
    return tones


def clamp(note, lo, hi):
    n = note_int(note) if isinstance(note, str) else int(note)
    while n > hi:
        n -= 12
    while n < lo:
        n += 12
    return n


def harm_notes(mel, semis, lo, hi):
    """transpose a melody by `semis` and clamp into [lo, hi]"""
    out = []
    for n, l in mel:
        if n is None:
            out.append((None, l))
        else:
            out.append((nm(clamp(shift(n, semis), lo, hi)), l))
    return out


class Pat:
    def __init__(self, rows=ROWS):
        self.rows = rows
        self.ev = []

    def add(self, chname, row, name=None, vol=50, inst=None, eff=None, par=None):
        i = INST[chname] if inst is None else inst
        self.ev.append(dict(ch=CH[chname], row=row % self.rows,
                            note=(None if name is None else wnote(name, i)),
                            inst=i, vol=vol, eff=eff, par=par))

    def seq(self, chname, start, notes, vol=50, inst=None, eff=None, par=None):
        """notes: list of (name_or_None, length_in_rows)"""
        r = start
        for name, ln in notes:
            if name is not None:
                self.add(chname, r, name, vol=vol, inst=inst, eff=eff, par=par)
            r += ln
        return r

    # ---- drums
    def kick(self, row, vol=64):
        self.add('KICK', row, 'C-4', vol=vol)

    def snare(self, row, vol=48):
        self.add('SNARE', row, 'C-4', vol=vol)

    def clap(self, row, vol=42):
        self.add('CLAP', row, 'C-4', vol=vol)

    def hatc(self, row, vol=32):
        self.add('HATC', row, 'C-4', vol=vol)

    def hato(self, row, vol=28):
        self.add('HATO', row, 'C-4', vol=vol)

    def crash(self, row, vol=46):
        self.add('CRASH', row, 'C-4', vol=vol)

    def riser(self, row, vol=44, dur=26):
        self.add('RISER', row, 'C-5', vol=vol)

    def impact(self, row, vol=56):
        self.add('IMPACT', row, 'C-4', vol=vol)

    def zap(self, row, vol=50, eff=None, par=None):
        self.add('ZAP', row, 'C-5', vol=vol, eff=eff, par=par)

    # ---- harmonic helpers
    def bass(self, motif, root, row0, vol=56, inst='BASSP', porta=None):
        for (r, semi, ln) in MOTIF[motif]:
            n = shift(root, semi)
            self.add(inst, row0 + r, nm(n), vol=vol,
                     eff=(porta[0] if porta and r == porta[1] else None),
                     par=(porta[1] if porta else None))

    def sub(self, root, row0, dur=16, vol=44, semi=0, eff=None, par=None):
        self.add('SUBS', row0, nm(shift(root, semi)), vol=vol, eff=eff, par=par)

    def arp(self, chord, row0, style='updn', step=1, count=16, vol=38, ch='ARP', oct=36,
            ping=False, panL=0x5A, panR=0xA6):
        tones = chord_tones(chord, ARP_REG, cap=ARP_CAP)
        seqs = {'up': [0, 1, 2, 3], 'updn': [0, 1, 2, 3, 2, 1], 'wide': [0, 2, 1, 3],
                'down': [3, 2, 1, 0], 'alt': [0, 2, 3, 1]}
        sq = seqs[style]
        for i in range(count):
            eff = par = None
            if ping:
                eff = 8
                par = panL if (i % 2 == 0) else panR
            self.add(ch, row0 + i*step, nm(tones[sq[i % len(sq)]]), vol=vol, eff=eff, par=par)

    def stab(self, chord, row0, rows=(2, 6, 10, 14), vol=40, ch='STAB', oct=24, which=None):
        tones = chord_tones(chord, STAB_REG, cap=STAB_CAP)
        for i, r in enumerate(rows):
            idx = (which[i] if which else i % len(tones))
            self.add(ch, row0 + r, nm(tones[idx % len(tones)]), vol=vol)

    def pad(self, chord, row0, dur=16, vol=34, oct=12):
        tones = chord_tones(chord, PAD_REG, cap=PAD_CAP)
        self.add('PAD', row0, nm(tones[0]), vol=vol)
        self.add('PAD2', row0, nm(tones[2]), vol=int(vol*0.85))

    def fade(self, channels, row0=0, step=2, values=(36, 30, 24, 20, 17, 17)):
        """volume-column only cells: fade sustaining layers down (no note retrigger)"""
        for chn in channels:
            for i, v in enumerate(values):
                self.ev.append(dict(ch=CH[chn], row=(row0 + i*step) % self.rows, note=None,
                                    inst=INST[chn], vol=v, eff=None, par=None))

    def lead(self, notes, row0=0, vol=50, ch='LEAD', eff=None, par=None):
        return self.seq(ch, row0, notes, vol=vol, eff=eff, par=par)

    def lead2(self, notes, row0=0, vol=32, ch='LEAD2', eff=None, par=None):
        return self.seq(ch, row0, notes, vol=vol, eff=eff, par=par)


MOTIF = {
    # driving 8th-note bass
    'e8':   [(0, 0, 2), (2, 0, 2), (4, 12, 2), (6, 0, 2), (8, 0, 2), (10, 12, 2), (12, 7, 2), (14, 0, 2)],
    'e8b':  [(0, 0, 2), (2, 12, 2), (4, 0, 2), (6, 0, 2), (8, 7, 2), (10, 0, 2), (12, 12, 2), (14, 0, 2)],
    'e8c':  [(0, 0, 2), (2, 0, 2), (4, 7, 2), (6, 12, 2), (8, 0, 2), (10, 0, 2), (12, 12, 2), (14, 7, 2)],
    # 16th note runs
    's16':  [(0, 0, 1), (1, 0, 1), (2, 12, 1), (3, 0, 1), (4, 0, 1), (5, 7, 1), (6, 12, 1), (7, 0, 1),
             (8, 0, 1), (9, 0, 1), (10, 12, 1), (11, 0, 1), (12, 7, 1), (13, 12, 1), (14, 0, 1), (15, 0, 1)],
    's16b': [(0, 0, 1), (1, 12, 1), (2, 0, 1), (3, 0, 1), (4, 7, 1), (5, 0, 1), (6, 12, 1), (7, 0, 1),
             (8, 0, 1), (9, 12, 1), (10, 0, 1), (11, 0, 1), (12, 7, 1), (13, 0, 1), (14, 12, 1), (15, 0, 1)],
    # sustained / half notes
    'hold':  [(0, 0, 8), (8, 7, 8)],
    'hold1': [(0, 0, 16)],
    'hold2': [(0, 0, 8), (8, 12, 8)],
    'climb': [(0, 0, 4), (4, 7, 4), (8, 12, 4), (12, 7, 4)],
    'gallop': [(0, 0, 1), (1, 0, 1), (2, 12, 1), (3, 0, 1), (4, 0, 2), (6, 12, 1), (7, 0, 1),
               (8, 0, 2), (10, 7, 1), (11, 0, 1), (12, 12, 2), (14, 0, 2)],
    'pulse': [(0, 0, 2), (4, 0, 2), (8, 0, 2), (12, 0, 2)],
    'off':   [(2, 0, 2), (6, 0, 2), (10, 12, 2), (14, 0, 2)],
}


# ------------------------------------------------------------------ melodies
# (note, length_in_rows) within one 4-bar pattern; each bar = 16 rows
THEME_A1 = [
    ('F#4', 2), ('A4', 2), ('C#5', 2), ('E5', 2), ('F#5', 4), ('E5', 2), ('C#5', 1), ('D5', 1),
    ('D5', 2), ('F#5', 2), ('A5', 4), ('F#5', 2), ('E5', 2), ('D5', 2), ('E5', 1), ('F#5', 1),
    ('E5', 2), ('C#5', 2), ('A4', 4), ('C#5', 2), ('E5', 2), ('A5', 2), ('B5', 1), ('A5', 1),
    ('B5', 2), ('A5', 2), ('G#5', 2), ('F#5', 2), ('E5', 2), ('C#5', 2), ('D5', 2), ('E5', 2),
]
THEME_A2 = [
    ('F#5', 2), ('E5', 2), ('C#5', 2), ('D5', 2), ('E5', 4), ('F#5', 2), ('A5', 2),
    ('D5', 2), ('E5', 2), ('F#5', 4), ('A5', 4), ('F#5', 2), ('E5', 1), ('D5', 1),
    ('E5', 2), ('C#5', 2), ('A4', 4), ('C#5', 2), ('D5', 2), ('E5', 2), ('F#5', 2),
    ('B5', 2), ('A5', 2), ('G#5', 2), ('F#5', 2), ('E5', 4), ('C#5', 2), ('D5', 2),
]
THEME_B1 = [
    ('F#5', 2), ('D5', 2), ('B4', 2), ('D5', 2), ('F#5', 2), ('B5', 2), ('A5', 2), ('F#5', 2),
    ('A5', 2), ('E5', 2), ('C#5', 2), ('E5', 2), ('F#5', 2), ('A5', 2), ('G#5', 2), ('A5', 2),
    ('D5', 2), ('F#5', 2), ('A5', 4), ('F#5', 2), ('E5', 2), ('D5', 2), ('F#5', 1), ('E5', 1),
    ('E5', 2), ('G#5', 2), ('B5', 2), ('A5', 2), ('F#5', 4), ('E5', 4),
]
THEME_B2 = [
    ('B4', 2), ('D5', 2), ('F#5', 2), ('B5', 2), ('A5', 4), ('F#5', 2), ('D5', 1), ('E5', 1),
    ('E5', 2), ('C#5', 2), ('A4', 4), ('E5', 2), ('F#5', 2), ('A5', 2), ('B5', 1), ('C#6', 1),
    ('D5', 4), ('F#5', 4), ('E5', 2), ('D5', 2), ('C#5', 2), ('D5', 2),
    ('B4', 2), ('C#5', 2), ('D5', 2), ('E5', 2), ('F#5', 8),
]
SOLO_MEL = [
    ('A5', 2), ('B5', 2), ('C#6', 4), ('B5', 2), ('A5', 2), ('F#5', 4),
    ('D5', 2), ('E5', 2), ('F#5', 4), ('A5', 4), ('F#5', 2), ('E5', 1), ('D5', 1),
    ('E5', 2), ('F#5', 2), ('E5', 4), ('C#5', 2), ('D5', 2), ('E5', 4),
    ('G#5', 2), ('F#5', 2), ('E5', 4), ('B4', 4), ('F#5', 4),
]
BREAK_MEL = [
    ('F#5', 4), ('E5', 4), ('D5', 4), ('C#5', 4),
    ('D5', 4), ('F#5', 4), ('A5', 8),
    ('E5', 4), ('C#5', 4), ('A4', 4), ('C#5', 4),
    ('B4', 4), ('D5', 4), ('E5', 8),
]
for _nm, _mel in (('A1', THEME_A1), ('A2', THEME_A2), ('B1', THEME_B1), ('B2', THEME_B2),
                  ('SOLO', SOLO_MEL), ('BREAK', BREAK_MEL)):
    _tot = sum(l for _, l in _mel)
    assert _tot <= 64, (_nm, _tot)
    assert all(l >= 1 for _, l in _mel)
    print('melody %s: %d rows' % (_nm, _tot))


def drums_full(p, row0=0, bars=4, hats16=False, kick_extra=(), snare_vol=48):
    for b in range(bars):
        r = row0 + b*BAR
        for k in (0, 4, 8, 12):
            p.kick(r + k, vol=64)
        for k in kick_extra:
            p.kick(r + k, vol=56)
        p.clap(r + 4, vol=52); p.snare(r + 4, vol=snare_vol)
        p.clap(r + 12, vol=52); p.snare(r + 12, vol=snare_vol)
        p.snare(r + 7, vol=20); p.snare(r + 15, vol=22)
        if hats16:
            for k in range(16):
                if k % 4 == 2:
                    p.hatc(r + k, vol=44)
                elif k % 2 == 1:
                    p.hatc(r + k, vol=30)
        else:
            for k in (2, 6, 10, 14):
                p.hatc(r + k, vol=44)
        p.hato(r + 14, vol=34)


def drums_intro(p, row0=0, bars=4):
    for b in range(bars):
        r = row0 + b*BAR
        p.kick(r, vol=60); p.kick(r + 8, vol=56)
        for k in (4, 12):
            p.hatc(r + k, vol=38)
        p.hatc(r + 14, vol=34)


def snare_roll(p, row0, rows, vol_from=24, vol_to=60):
    n = len(rows)
    for i, r in enumerate(rows):
        v = int(vol_from + (vol_to - vol_from) * i / max(n - 1, 1))
        p.snare(row0 + r, vol=v)
        if i % 4 == 0:
            p.clap(row0 + r, vol=max(22, int(v*0.6)))


def build_score():
    """returns (order list, {pattern_index: Pat})"""
    P = {}

    # ---------------- P0 verse 1: light arp + pad + sparse drums
    p = Pat(); P[0] = p
    p.kick(0, vol=56)
    p.bass('hold', 'F#1', 0, vol=48)
    p.bass('hold', 'D-2', 16, vol=48)
    p.bass('hold', 'A-1', 32, vol=48)
    p.bass('hold', 'E-2', 48, vol=50)
    p.pad('F#m', 0, vol=32)
    p.pad('D', 16, vol=32)
    p.pad('A', 32, vol=32)
    p.pad('E', 48, vol=34)
    p.arp('F#m', 0, style='up', step=2, count=8, vol=32, ping=True)
    p.arp('D', 16, style='up', step=2, count=8, vol=32, ping=True)
    p.arp('A', 32, style='up', step=2, count=8, vol=32, ping=True)
    p.arp('E', 48, style='up', step=2, count=8, vol=34, ping=True)
    for b in range(4):
        r = b*BAR
        p.hatc(r + 4, vol=30); p.hatc(r + 12, vol=30)
        p.hato(r + 14, vol=26)
        p.kick(r + 8, vol=50)
    p.add('ZAP', 60, 'C-5', vol=34)

    # ---------------- P1 intro + drums enter
    p = Pat(); P[1] = p
    p.kick(0, vol=62)
    p.bass('e8', 'F#1', 0, vol=52)
    p.bass('e8b', 'D-2', 16, vol=52)
    p.bass('e8', 'A-1', 32, vol=52)
    p.bass('e8c', 'E-2', 48, vol=54)
    drums_intro(p, 0, 4)
    p.arp('F#m', 0, style='updn', step=1, count=16, vol=36, ping=True)
    p.arp('D', 16, style='updn', step=1, count=16, vol=36, ping=True)
    p.arp('A', 32, style='updn', step=1, count=16, vol=36, ping=True)
    p.arp('E', 48, style='updn', step=1, count=16, vol=38, ping=True)
    p.pad('F#m', 0, vol=28); p.pad('D', 16, vol=28)
    p.pad('A', 32, vol=28); p.pad('E', 48, vol=30)
    p.add('ZAP', 62, 'C-5', vol=32)

    # ---------------- P2 build
    p = Pat(); P[2] = p
    p.bass('climb', 'F#1', 0, vol=54)
    p.bass('climb', 'F#1', 16, vol=56)
    p.bass('climb', 'D-2', 32, vol=58)
    p.bass('s16', 'E-2', 48, vol=60)
    p.sub('F#1', 0, vol=34, eff=1, par=0x02)
    p.sub('F#1', 16, vol=34, eff=1, par=0x03)
    p.sub('D-2', 32, vol=36, eff=1, par=0x04)
    p.sub('E-2', 48, vol=38)
    drums_intro(p, 0, 2)
    for b in range(2):
        r = 32 + b*BAR
        for k in (0, 4, 8, 12):
            p.kick(r + k, vol=64)
        p.clap(r + 4, vol=48); p.clap(r + 12, vol=48)
    snare_roll(p, 48, list(range(0, 16)), vol_from=22, vol_to=62)
    p.arp('F#m', 0, style='up', step=1, count=16, vol=34)
    p.arp('F#m', 16, style='up', step=1, count=16, vol=36)
    p.arp('D', 32, style='updn', step=1, count=16, vol=38)
    p.arp('E', 48, style='updn', step=1, count=16, vol=40)
    p.riser(38, vol=40)
    p.pad('F#m', 0, vol=30); p.pad('D', 32, vol=32)
    for i in range(8):
        p.zap(56 + i, vol=34 + i*2)
    p.add('CRASH', 62, 'C-4', vol=44)

    # ---------------- P3 drop: theme A part 1
    p = Pat(); P[3] = p
    p.crash(0, vol=38); p.impact(0, vol=54)
    chords = ['F#m', 'D', 'A', 'E']
    for i, c in enumerate(chords):
        p.bass('e8', CHORDS[c][0], i*BAR, vol=58)
    drums_full(p, 0, 4)
    p.lead(THEME_A1, 0, vol=52)
    p.lead2(harm_notes(THEME_A1[16:], -5, LEAD_REG, LEAD_CAP), 32, vol=26)
    p.arp('F#m', 0, style='updn', step=1, count=16, vol=34, ping=True)
    p.arp('D', 16, style='updn', step=1, count=16, vol=34, ping=True)
    p.arp('A', 32, style='updn', step=1, count=16, vol=34, ping=True)
    p.arp('E', 48, style='updn', step=1, count=16, vol=36, ping=True)
    for i, c in enumerate(chords):
        p.arp(c, i*BAR, style='up', step=2, count=8, vol=24, ch='ARP2')
    p.pad('F#m', 0, vol=26); p.pad('D', 16, vol=26)
    p.pad('A', 32, vol=26); p.pad('E', 48, vol=28)

    # ---------------- P4 drop: theme A part 2 (+ harmony, stabs)
    p = Pat(); P[4] = p
    p.crash(0, vol=34)
    for i, c in enumerate(chords):
        p.bass('e8b', CHORDS[c][0], i*BAR, vol=58)
    drums_full(p, 0, 4, hats16=True)
    p.lead(THEME_A2, 0, vol=52)
    # harmony: a third/fourth below on LEAD2
    p.lead2(harm_notes(THEME_A2, -5, LEAD_REG, LEAD_CAP), 0, vol=30)
    for i, c in enumerate(chords):
        p.stab(c, i*BAR, rows=(2, 6, 10, 14), vol=38, which=[0, 2, 1, 3])
        p.stab(c, i*BAR, rows=(0, 8), vol=30, ch='STAB2', which=[3, 1])
        tp = chord_tones(c, PLUCK_REG, cap=PLUCK_CAP)
        for j, r in enumerate((3, 7, 11, 15)):
            p.add('PLUCK', i*BAR + r, nm(tp[(j + 1) % len(tp)]), vol=26)
    p.arp('F#m', 0, style='wide', step=1, count=16, vol=32)
    p.arp('D', 16, style='wide', step=1, count=16, vol=30)
    p.arp('A', 32, style='wide', step=1, count=16, vol=30)
    p.arp('E', 48, style='wide', step=1, count=16, vol=32)
    p.pad('F#m', 0, vol=26); p.pad('D', 16, vol=26)
    p.pad('A', 32, vol=26); p.pad('E', 48, vol=28)

    # ---------------- P5 theme B part 1
    p = Pat(); P[5] = p
    chordsB = ['Bm', 'A', 'D', 'E']
    p.crash(0, vol=34)
    for i, c in enumerate(chordsB):
        p.bass('e8', CHORDS[c][0], i*BAR, vol=58)
    drums_full(p, 0, 4)
    p.lead(THEME_B1, 0, vol=52)
    for i, c in enumerate(chordsB):
        p.arp(c, i*BAR, style='updn', step=1, count=16, vol=32)
    p.pad('Bm', 0, vol=26); p.pad('A', 16, vol=26)
    p.pad('D', 32, vol=26); p.pad('E', 48, vol=28)

    # ---------------- P6 theme B part 2
    p = Pat(); P[6] = p
    p.crash(0, vol=34)
    for i, c in enumerate(chordsB):
        p.bass('s16b', CHORDS[c][0], i*BAR, vol=56)
    drums_full(p, 0, 4, hats16=True, kick_extra=(14,))
    p.lead(THEME_B2, 0, vol=52)
    p.lead2(harm_notes(THEME_B2, 7, LEAD_REG, LEAD_CAP), 0, vol=26)
    for i, c in enumerate(chordsB):
        p.stab(c, i*BAR, rows=(3, 7, 11, 15), vol=36, which=[1, 2, 0, 2])
        p.stab(c, i*BAR, rows=(4, 12), vol=28, ch='STAB2', which=[2, 0])
    p.arp('Bm', 0, style='up', step=1, count=16, vol=30)
    p.arp('A', 16, style='up', step=1, count=16, vol=30)
    p.arp('D', 32, style='up', step=1, count=16, vol=30)
    p.arp('E', 48, style='up', step=1, count=16, vol=32)
    p.pad('Bm', 0, vol=24); p.pad('A', 16, vol=24)
    p.pad('D', 32, vol=24); p.pad('E', 48, vol=26)

    # ---------------- P7 breakdown: pad + pluck melody, no drums
    p = Pat(ROWS); P[7] = p
    chordsC = ['F#m', 'D', 'Bm', 'E']
    p.add('CRASH', 0, 'C-4', vol=30)
    for i, c in enumerate(chordsC):
        p.pad(c, i*BAR, vol=40)
        p.sub(CHORDS[c][0], i*BAR, vol=38, eff=(3 if i else None), par=(0x0A if i else 0))
    p.lead(BREAK_MEL, 0, vol=44, ch='PLUCK')
    p.arp('F#m', 0, style='up', step=4, count=4, vol=24)
    p.arp('D', 16, style='up', step=4, count=4, vol=24)
    p.arp('Bm', 32, style='up', step=4, count=4, vol=24)
    p.arp('E', 48, style='up', step=4, count=4, vol=26)
    p.riser(40, vol=30)
    p.add('ZAP', 60, 'C-5', vol=30)

    # ---------------- P8 tension build
    p = Pat(); P[8] = p
    chordsD = ['F#m', 'F#m', 'D', 'E']
    for i, c in enumerate(chordsD):
        p.bass('pulse', CHORDS[c][0], i*BAR, vol=52)
    p.pad('F#m', 0, vol=34); p.pad('D', 32, vol=36)
    snare_roll(p, 0, list(range(0, 16)), vol_from=20, vol_to=44)
    snare_roll(p, 16, list(range(0, 16)), vol_from=26, vol_to=52)
    snare_roll(p, 32, list(range(0, 16, 2)), vol_from=34, vol_to=56)
    snare_roll(p, 48, list(range(0, 16)), vol_from=40, vol_to=64)
    for b in range(4):
        p.kick(b*BAR, vol=60)
    p.arp('F#m', 0, style='up', step=1, count=16, vol=30, ping=True)
    p.arp('F#m', 16, style='up', step=1, count=16, vol=34, ping=True)
    p.arp('D', 32, style='updn', step=1, count=16, vol=38, ping=True)
    p.arp('E', 48, style='updn', step=1, count=16, vol=42, ping=True)
    p.riser(38, vol=44)
    for i in range(16):
        p.zap(48 + i, vol=30 + i*2)
    p.add('CRASH', 63, 'C-4', vol=46)

    # ---------------- P9/P10 solo
    p = Pat(); P[9] = p
    chordsE = ['F#m', 'D', 'A', 'E']
    p.crash(0, vol=30)
    for i, c in enumerate(chordsE):
        p.bass('hold', CHORDS[c][0], i*BAR, vol=50)
        p.pad(c, i*BAR, vol=32)
    p.lead(SOLO_MEL, 0, vol=48, ch='PLUCK')
    p.lead2(harm_notes(SOLO_MEL, -12, LEAD_REG, LEAD_CAP), 0, vol=30)
    drums_intro(p, 0, 4)
    p.arp('F#m', 0, style='updn', step=2, count=8, vol=26)
    p.arp('D', 16, style='updn', step=2, count=8, vol=26)
    p.arp('A', 32, style='updn', step=2, count=8, vol=26)
    p.arp('E', 48, style='updn', step=2, count=8, vol=28)

    p = Pat(); P[10] = p
    p.crash(0, vol=32)
    for i, c in enumerate(chordsE):
        p.bass('e8', CHORDS[c][0], i*BAR, vol=54)
        p.pad(c, i*BAR, vol=32)
    p.lead(SOLO_MEL, 0, vol=46, ch='PLUCK')
    p.lead(THEME_A1[:16], 32, vol=40)
    p.lead2(harm_notes(THEME_A1[:16], 7, LEAD_REG, LEAD_CAP), 32, vol=26)
    drums_full(p, 0, 4)
    for i, c in enumerate(chordsE):
        p.arp(c, i*BAR, style='updn', step=1, count=16, vol=30)

    # ---------------- P11..P14 climax: themes A and B with everything
    for idx, (mel, chords, motif, hats) in enumerate([
            (THEME_A1, chords, 'e8', False),
            (THEME_A2, chords, 'e8b', True),
            (THEME_B1, chordsB, 'e8', False),
            (THEME_B2, chordsB, 's16b', True)]):
        p = Pat(); P[11 + idx] = p
        p.crash(0, vol=36)
        if idx in (0, 2):
            p.impact(0, vol=52)
        for i, c in enumerate(chords):
            p.bass(motif, CHORDS[c][0], i*BAR, vol=58)
            p.stab(c, i*BAR, rows=(2, 6, 10, 14), vol=38, which=[0, 2, 1, 3])
            if idx >= 2:
                p.stab(c, i*BAR, rows=(4, 12), vol=30, ch='STAB2', which=[3, 1])
        drums_full(p, 0, 4, hats16=hats, kick_extra=(14,) if idx % 2 else ())
        p.lead(mel, 0, vol=54)
        p.lead2(harm_notes(mel, -5, LEAD_REG, LEAD_CAP), 0, vol=28)
        for i, c in enumerate(chords):
            p.arp(c, i*BAR, style='updn' if idx % 2 else 'wide', step=1, count=16, vol=30)
            p.arp(c, i*BAR, style='up', step=2, count=8, vol=22, ch='ARP2')
        for i, c in enumerate(chords):
            p.pad(c, i*BAR, vol=26)

    # ---------------- P15/P16 final double drop
    p = Pat(); P[15] = p
    p.crash(0, vol=40); p.impact(0, vol=58)
    for i, c in enumerate(['F#m', 'D', 'A', 'E']):
        p.bass('s16', CHORDS[c][0], i*BAR, vol=60)
        p.stab(c, i*BAR, rows=(0, 4, 8, 12, 14), vol=38, which=[0, 1, 2, 3, 2])
        p.stab(c, i*BAR, rows=(6, 10), vol=30, ch='STAB2', which=[2, 3])
    drums_full(p, 0, 4, hats16=True, kick_extra=(6, 14))
    p.lead(THEME_A1, 0, vol=56)
    p.lead2(harm_notes(THEME_A1, 7, LEAD_REG, LEAD_CAP), 0, vol=30)
    for i, c in enumerate(['F#m', 'D', 'A', 'E']):
        p.arp(c, i*BAR, style='updn', step=1, count=16, vol=32)
        p.pad(c, i*BAR, vol=28)
        p.sub(CHORDS[c][0], i*BAR + 8, vol=40, semi=0)

    p = Pat(); P[16] = p
    p.crash(0, vol=38)
    for i, c in enumerate(['Bm', 'A', 'D', 'E']):
        p.bass('gallop', CHORDS[c][0], i*BAR, vol=58)
        p.stab(c, i*BAR, rows=(2, 6, 10, 14), vol=38, which=[2, 1, 3, 0])
        p.stab(c, i*BAR, rows=(0, 8), vol=30, ch='STAB2', which=[1, 3])
    drums_full(p, 0, 4, hats16=True, kick_extra=(10,))
    p.lead(THEME_B2, 0, vol=56)
    p.lead2(harm_notes(THEME_B2, -12, LEAD_REG, LEAD_CAP), 0, vol=30)
    for i, c in enumerate(['Bm', 'A', 'D', 'E']):
        p.arp(c, i*BAR, style='wide', step=1, count=16, vol=32)
        p.pad(c, i*BAR, vol=28)

    # ---------------- P18 stripped groove (builds into the final climax)
    p = Pat(); P[18] = p
    p.crash(0, vol=34)
    for i, c in enumerate(chords):
        p.bass('e8b', CHORDS[c][0], i*BAR, vol=56)
        p.stab(c, i*BAR, rows=(2, 10), vol=32, which=[0, 2])
    drums_full(p, 0, 4, hats16=False, kick_extra=(14,))
    for i, c in enumerate(chords):
        p.arp(c, i*BAR, style='updn', step=1, count=16, vol=32, ping=True)
        p.arp(c, i*BAR, style='up', step=4, count=4, vol=24, ch='ARP2')
    for i, c in enumerate(chords):
        p.pad(c, i*BAR, vol=30)
    p.sub('F#1', 0, vol=36)
    p.sub('D-2', 16, vol=36)
    p.sub('A-1', 32, vol=36)
    p.sub('E-2', 48, vol=38, eff=3, par=0x08)
    snare_roll(p, 56, list(range(0, 8)), vol_from=30, vol_to=54)
    for i in range(4):
        p.zap(60 + i, vol=36 + i*3)

    # ---------------- P17 outro fill (2 bars) - designed to decay into the loop point
    p = Pat(32); P[17] = p
    # fade the long-ringing layers so the loop point is clean
    p.fade(['SUBS', 'LEAD', 'LEAD2', 'ARP2', 'STAB2', 'PLUCK', 'PAD', 'PAD2'],
           row0=0, step=2, values=(34, 28, 22, 18, 17, 17))
    # bar 1: groove continues, only short-decay sounds
    for k in (0, 4, 8, 12):
        p.kick(k, vol=62)
    p.bass('hold', 'F#1', 0, vol=54)
    p.stab('F#m', 0, rows=(2, 6, 10, 14), vol=34, which=[0, 2, 1, 3])
    p.arp('F#m', 0, style='up', step=2, count=8, vol=30)
    p.hatc(2, vol=32); p.hatc(6, vol=32); p.hatc(10, vol=32); p.hatc(14, vol=30)
    p.hato(14, vol=26)
    # bar 2: fill that dies away so the loop point is clean
    p.add('CRASH', 16, 'C-4', vol=44)
    p.kick(16, vol=64); p.kick(20, vol=58)
    p.bass('hold', 'E-2', 16, vol=54)
    p.stab('E', 16, rows=(2, 6), vol=32, which=[0, 2])
    snare_roll(p, 16, list(range(0, 12)), vol_from=40, vol_to=22)
    for i in range(6):
        p.zap(24 + i, vol=40 - i*4)
    p.hatc(28, vol=22); p.hatc(30, vol=18)
    p.snare(27, vol=20)

    # arrangement: opens on the hook so the loop restart lands on it
    order = [3, 4, 5, 6, 7, 2, 0, 1, 8, 9, 10, 18, 11, 12, 13, 14, 15, 16, 17]
    return order, P


if __name__ == '__main__':
    order, P = build_score()
    tot = sum(len(p.ev) for p in P.values())
    print('patterns:', len(P), 'cells:', tot, 'order len:', len(order))
    for k in sorted(P):
        print(' P%-2d rows=%-3d events=%d' % (k, P[k].rows, len(P[k].ev)))
