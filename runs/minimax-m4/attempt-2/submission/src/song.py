"""Composition + module assembly for the keygen tune."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xm
import synth

N = xm.note_num
ROWS = 64
NCH = 10
BPM = 140
SPEED = 6

KICK, SNARE, HAT, BASS, ARP1, ARP2, LEAD, ECHO, PAD, FX = range(10)

# instrument slots (1-based)
I = dict(KICK=1, SNARE=2, CLAP=3, HATC=4, HATO=5, CRASH=6, TOM=7, BASS=8,
         LEAD=9, ECHO=10, ARP1=11, ARP2=12, PAD=13, BELL=14, RISER=15,
         SUBDROP=16, REVCRASH=17, SUB=18)

CHORDS = {
    #        arp root (note), third, arp2 root, bass, pad
    'Dm': (N('D4'), 3, N('D5'), N('D2'), N('D3')),
    'Bb': (N('Bb3'), 4, N('Bb4'), N('Bb1'), N('Bb2')),
    'C':  (N('C4'), 4, N('C5'), N('C2'), N('C3')),
    'F':  (N('F4'), 4, N('F5'), N('F2'), N('F3')),
    'Gm': (N('G3'), 3, N('G4'), N('G2'), N('G3')),
    'A':  (N('A3'), 4, N('A4'), N('A1'), N('A2')),
}


def chord_tones(name):
    root, third = CHORDS[name][0], CHORDS[name][1]
    return [root, root + third, root + 7, root + 12, root + 12 + third, root + 19]


def chord_pcs(name):
    root, third = CHORDS[name][0], CHORDS[name][1]
    return {(root - 1) % 12, (root + third - 1) % 12, (root + 7 - 1) % 12}


ARP_P1 = [0, 2, 3, 2, 4, 2, 3, 2, 0, 2, 3, 2, 4, 2, 5, 3]
ARP_P2 = [0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 0, 1, 2, 3, 4, 5]
ARP_P3 = [0, 2, 4, 3, 5, 4]
TRES = [0, 3, 6, 8, 11, 14]


class Song:
    def __init__(self):
        self.pats = []

    def new(self):
        p = xm.Pattern(ROWS, NCH)
        self.pats.append(p)
        return p

    # ---------------------------------------------------------- primitives
    def note(self, p, ch, bar, step, note, inst=0, vol=None, fx=0, fxp=0):
        if vol is not None:
            vol = int(round(vol * MASTER))
        p.set(ch, bar * 16 + step, note=note, inst=inst, vol=vol, fx=fx, fxp=fxp)

    def fx(self, p, ch, bar, step, fx, fxp):
        p.set(ch, bar * 16 + step, fx=fx, fxp=fxp)

    def seq(self, p, ch, bar, s, inst, vol=None, vib=None):
        """'D5 = = A5 ...' : '=' holds, 'off' is key-off."""
        toks = s.split()
        assert len(toks) == 16, (bar, s, len(toks))
        for i, tk in enumerate(toks):
            if tk == '=':
                continue
            if tk == 'off':
                p.set(ch, bar * 16 + i, note=97)
                continue
            p.set(ch, bar * 16 + i, note=N(tk), inst=inst, vol=int(round(vol * MASTER)))
        if vib:
            for i, tk in enumerate(toks):
                if tk in ('=', 'off'):
                    continue
                j = i + 1
                while j < 16 and toks[j] == '=':
                    j += 1
                if j - i >= 4:
                    for k in range(i + 2, j):
                        p.set(ch, bar * 16 + k, fx=4, fxp=vib)

    # ---------------------------------------------------------- drums
    def kick(self, p, bar, steps, vol=52):
        for s in steps:
            self.note(p, KICK, bar, s, N('C4'), I['KICK'], vol)

    def snare(self, p, bar, steps, vol=50, inst=None):
        for s in steps:
            self.note(p, SNARE, bar, s, N('C4'), inst or I['SNARE'], vol)

    def roll(self, p, bar, start, v0=28, v1=56, inst=None):
        n = 16 - start
        for i in range(n):
            v = int(round(v0 + (v1 - v0) * i / max(1, n - 1)))
            self.snare(p, bar, [start + i], v, inst)

    def hats(self, p, bar, steps, vol, open_=False):
        for s in steps:
            self.note(p, HAT, bar, s, N('C4'), I['HATO'] if open_ else I['HATC'], vol)

    def hat16(self, p, bar, base=20, accent=30):
        for s in range(16):
            self.hats(p, bar, [s], accent if s % 2 == 0 else base)

    def hat8(self, p, bar, vol=26):
        for s in range(0, 16, 2):
            self.hats(p, bar, [s], vol)

    def hat_open(self, p, bar, vol=32):
        self.hats(p, bar, [2, 6, 10, 14], vol, open_=True)
        for s in (0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 15):
            self.hats(p, bar, [s], 28 if s % 4 == 0 else 18)

    def toms(self, p, bar, notes, vol=56):
        """notes: list of 8 XM note numbers, one per step from step 8."""
        for i, nn in enumerate(notes):
            self.note(p, KICK, bar, 8 + i, nn, I['TOM'], vol)

    def crash(self, p, bar, vol=50, step=0):
        self.note(p, FX, bar, step, N('C4'), I['CRASH'], vol)

    def riser(self, p, bar, vol=64):
        self.note(p, FX, bar, 0, N('C4'), I['RISER'], vol)

    def revcrash(self, p, bar, vol=64):
        self.note(p, FX, bar, 12, N('C4'), I['REVCRASH'], vol)

    def subdrop(self, p, bar, vol=64):
        self.note(p, FX, bar, 0, N('C4'), I['SUBDROP'], vol)

    # ---------------------------------------------------------- harmony
    def bass_roll(self, p, bar, ch, vol=52, last=15):
        root = CHORDS[ch][3]
        for s in (2, 3, 6, 7, 10, 11, 14, 15):
            if s > last:
                continue
            self.note(p, BASS, bar, s, root + (12 if s == 15 else 0), I['BASS'], vol)

    def bass_roll16(self, p, bar, ch, vol=52):
        """Climax variant: octave pops fill the gaps between the gallops."""
        root = CHORDS[ch][3]
        for st in (1, 5, 9, 13):
            self.note(p, BASS, bar, st, root + 12, I['BASS'], vol - 10)
        for st in (2, 3, 6, 7, 10, 11, 14):
            self.note(p, BASS, bar, st, root, I['BASS'], vol)
        self.note(p, BASS, bar, 15, root + 12, I['BASS'], vol)

    def bass_off(self, p, bar, ch, vol=54):
        root = CHORDS[ch][3]
        for s in (2, 6, 10, 14):
            self.note(p, BASS, bar, s, root, I['BASS'], vol)
        self.note(p, BASS, bar, 15, root + 12, I['BASS'], vol - 6)

    def sub(self, p, bar, ch, vol=34):
        self.note(p, BASS, bar, 0, CHORDS[ch][3], I['SUB'], vol)
        self.note(p, BASS, bar, 15, 97)

    def arp(self, p, bar, ch, pat=ARP_P1, vol=27, steps=None):
        tones = chord_tones(ch)
        steps = steps if steps is not None else range(16)
        for s in steps:
            self.note(p, ARP1, bar, s, tones[pat[s % len(pat)]], I['ARP1'], vol)

    def arp2(self, p, bar, ch, steps=TRES, vol=46):
        root, third = CHORDS[ch][0], CHORDS[ch][1]
        nn = CHORDS[ch][2]
        for s in steps:
            self.note(p, ARP2, bar, s, nn, I['ARP2'], vol, fx=0, fxp=(third << 4) | 7)

    def pad(self, p, bar, ch, vol=34, duck=14):
        """Sustained chord: the 0xy arpeggio turns one channel into a triad;
        the volume dips on every kick for a little side-chain pump."""
        root, third = CHORDS[ch][0], CHORDS[ch][1]
        nn = CHORDS[ch][4]
        eff = (third << 4) | 7
        for s in range(16):
            v = int(round((vol - duck if s % 4 == 0 else vol) * MASTER))
            if s == 0:
                p.set(PAD, bar * 16, note=nn, inst=I['PAD'], vol=v, fx=0, fxp=eff)
            else:
                p.set(PAD, bar * 16 + s, vol=v, fx=0, fxp=eff)

    # ---------------------------------------------------------- derived
    def add_echo(self, ch=LEAD, dst=ECHO, delay=3, vol=20, patterns=None):
        """Dotted-8th echo of a channel, written across pattern boundaries."""
        pats = patterns if patterns is not None else self.pats
        events = []
        for pi, p in enumerate(pats):
            for r in range(ROWS):
                note, inst, v, f, fp = p.get(ch, r)
                if note:
                    events.append((pi * ROWS + r, note, inst))
        for idx, (ar, note, inst) in enumerate(events):
            end = events[idx + 1][0] if idx + 1 < len(events) else ar + 6
            if note == 97:
                continue
            r = ar + delay
            if r // ROWS >= len(pats):
                continue
            q = pats[r // ROWS]
            q.set(dst, r % ROWS, note=note, inst=I['ECHO'], vol=int(round(vol * MASTER)))
            e = min(end + delay, (r // ROWS + 1) * ROWS) - 1
            if e > r:
                q.set(dst, e - (r // ROWS) * ROWS, note=97)

    def add_harmony(self, chords, src=LEAD, dst=ECHO, vol=34, patterns=None):
        """Chord-tone-below harmony for a lead line."""
        pats = patterns if patterns is not None else self.pats
        for pi, p in enumerate(pats):
            bar_ch = chords[pi * 4:pi * 4 + 4]
            for r in range(ROWS):
                note, inst, v, f, fp = p.get(src, r)
                if not note or note == 97:
                    continue
                pcs = chord_pcs(bar_ch[r // 16])
                h = note - 1
                while h > 12 and ((h - 1) % 12) not in pcs:
                    h -= 1
                p.set(dst, r, note=h, inst=I['LEAD'], vol=int(round(vol * MASTER)))


# ====================================================================== music
THEME = [
    "D5 = = A5 = = G5 F5 = E5 = F5 = D5 = =",
    "F5 = = Bb5 = = A5 G5 = F5 = G5 = F5 = =",
    "E5 = = C6 = = Bb5 A5 = G5 = A5 = G5 = =",
    "A5 = = = = = D6 C6 = A5 = F5 = = = =",
    "D5 = = A5 = = G5 F5 = E5 = F5 = A5 = =",
    "F5 = = Bb5 = = A5 G5 = F5 = G5 = Bb5 = =",
    "E5 = = C6 = = Bb5 A5 = G5 = C6 = E6 = =",
    "E6 = = C#6 = = A5 G5 = E5 = A5 = C#5 = =",
]
THEME_GM = "D5 = = G5 = = Bb5 A5 = G5 = A5 = Bb5 = ="

A2 = [
    "D5 = F5 A5 = = G5 = F5 = E5 F5 G5 = A5 =",
    "F5 = G5 Bb5 = = A5 = G5 = F5 G5 A5 = Bb5 =",
    "E5 = G5 C6 = = Bb5 = A5 = G5 A5 Bb5 = C6 =",
    "C6 = = = = = A5 = F5 = A5 = C6 = = =",
    "D5 = G5 Bb5 = = A5 = G5 = F5 G5 Bb5 = D6 =",
    "D6 = = C6 = = Bb5 = A5 = G5 = F5 = D5 =",
    "E5 = = G5 = = C6 = E6 = D6 = C6 = G5 =",
    "A5 = = C#6 = = E6 = C#6 = A5 = G5 = E5 =",
]

CHORUS = [
    "A4 = = = C5 = = = F5 = = = = = E5 =",
    "E5 = = = D5 = C5 = G4 = = = = = C5 =",
    "Bb4 = = = D5 = = = G5 = = = = = F5 =",
    "F5 = = = E5 = D5 = Bb4 = = = = = D5 =",
    "A4 = = = C5 = = = F5 = = = = = A5 =",
    "G5 = = = E5 = C5 = E5 = = = G5 = = =",
    "A5 = = = = = G5 = E5 = = = C#5 = = =",
    "E5 = = A5 = = C#6 = E6 = = = = = = =",
]

BRIDGE_BELL = [
    "D5 = = F5 = = Bb5 = D6 = = = Bb5 = F5 =",
    "E5 = = G5 = = C6 = E6 = = = C6 = G5 =",
    "F5 = = A5 = = D6 = F6 = = = D6 = A5 =",
    "E5 = = A5 = = C#6 = E6 = = = = = = =",
]

INTRO_BELL = [
    "D5 = = = A5 = = = G5 = = = F5 = = =",
    "A5 = = = D6 = = = C6 = = = A5 = = =",
    "Bb5 = = = F5 = = = D5 = = = F5 = = =",
    "A5 = = = = = = = E5 = = = C#5 = = =",
]

VIB = 0x63          # vibrato speed 6, depth 3
MASTER = 0.43       # overall level trim applied to every note volume
TOM_FILL = [N('A3'), N('A3'), N('F3'), N('F3'), N('D3'), N('D3'), N('A2'), N('A2')]

SECTIONS = [
    ('intro', ['Dm', 'Dm', 'Bb', 'A']),
    ('a1',   ['Dm', 'Bb', 'C', 'Dm']),
    ('a2',   ['Dm', 'Bb', 'C', 'F']),
    ('a3',   ['Gm', 'Bb', 'C', 'A']),
    ('brk',  ['Bb', 'C', 'Dm', 'A']),
    ('b1',   ['F', 'C', 'Gm', 'Bb']),
    ('b2',   ['F', 'C', 'A', 'A']),
    ('c1',   ['Dm', 'Bb', 'C', 'Dm']),
    ('c2',   ['Gm', 'Bb', 'C', 'A']),
    ('out',  ['Bb', 'C', 'Dm', 'A']),
]


def build_song():
    s = Song()
    P = {}

    def groove(p, b, kick_extra=(), snare_extra=(), open14=False, hats='16', ghost=True):
        s.kick(p, b, [0, 4, 8, 12] + list(kick_extra))
        s.snare(p, b, [4, 12] + list(snare_extra))
        if ghost:                       # quiet ghost notes for a little swing
            s.snare(p, b, [15] if b % 2 == 0 else [7], 18)
        if hats == '16':
            s.hat16(p, b)
        elif hats == 'open':
            s.hat_open(p, b)
        else:
            s.hat8(p, b)
        if open14:
            s.hats(p, b, [14], 34, open_=True)

    # ------------------------------------------------------------ intro
    p = s.new(); P['intro'] = p
    ch = SECTIONS[0][1]
    for b in range(4):
        s.arp(p, b, ch[b], ARP_P1, vol=[24, 26, 28, 30][b])
        s.pad(p, b, ch[b], vol=42)
        s.seq(p, ECHO, b, INTRO_BELL[b], I['BELL'], vol=46)
    s.hat8(p, 0, 30); s.hat8(p, 1, 30)
    s.hat16(p, 2, 18, 28); s.hat16(p, 3, 20, 30)
    s.kick(p, 0, [0]); s.kick(p, 1, [0, 4, 8, 12]); s.kick(p, 2, [0, 4, 8, 12]); s.kick(p, 3, [0, 4])
    s.snare(p, 2, [4, 12], 48)
    s.roll(p, 3, 8, 28, 56)
    s.bass_roll(p, 2, ch[2], 52); s.bass_roll(p, 3, ch[3], 52, last=7)
    s.crash(p, 0, 40)
    s.riser(p, 3, 60); s.revcrash(p, 3, 64)

    # ------------------------------------------------------------ A1
    p = s.new(); P['a1'] = p
    ch = SECTIONS[1][1]
    for b in range(4):
        groove(p, b, kick_extra=(14,) if b == 3 else (), open14=b in (1, 3))
        s.bass_roll(p, b, ch[b])
        s.arp(p, b, ch[b], ARP_P1, 27)
        s.pad(p, b, ch[b], 42)
        s.seq(p, LEAD, b, THEME[b], I['LEAD'], vol=50, vib=VIB)
    s.crash(p, 0, 52)

    # ------------------------------------------------------------ A2
    p = s.new(); P['a2'] = p
    ch = SECTIONS[2][1]
    for b in range(4):
        groove(p, b, kick_extra=(14,) if b == 3 else (), open14=b in (1, 3))
        s.bass_roll(p, b, ch[b])
        s.arp(p, b, ch[b], ARP_P1, 27)
        s.arp2(p, b, ch[b], TRES, 56)
        s.pad(p, b, ch[b], 42)
        s.seq(p, LEAD, b, A2[b], I['LEAD'], vol=50, vib=VIB)
    s.roll(p, 3, 12, 42, 62)

    # ------------------------------------------------------------ A3
    p = s.new(); P['a3'] = p
    ch = SECTIONS[3][1]
    for b in range(4):
        groove(p, b, kick_extra=(14,) if b == 3 else (), open14=b in (1, 3))
        s.bass_roll(p, b, ch[b])
        s.arp(p, b, ch[b], ARP_P1, 27)
        s.arp2(p, b, ch[b], TRES, 56)
        s.pad(p, b, ch[b], 42)
        s.seq(p, LEAD, b, THEME_GM if b == 0 else THEME[4 + b], I['LEAD'], vol=50, vib=VIB)
    s.crash(p, 0, 42)
    s.roll(p, 3, 8, 30, 56)
    s.revcrash(p, 3, 50)

    # ------------------------------------------------------------ break
    p = s.new(); P['brk'] = p
    ch = SECTIONS[4][1]
    for b in range(4):
        s.pad(p, b, ch[b], 38)
        s.seq(p, ECHO, b, BRIDGE_BELL[b], I['BELL'], vol=54)
        s.sub(p, b, ch[b])
    for b in range(3):
        s.kick(p, b, [0, 10])
        s.snare(p, b, [8], 52, inst=I['CLAP'])
        s.hat8(p, b, 26)
        s.arp(p, b, ch[b], ARP_P3, 22, steps=TRES)
    s.kick(p, 3, [0, 4])
    s.toms(p, 3, TOM_FILL)
    for st in (0, 2, 4, 6):
        s.snare(p, 3, [st], 30)
    s.roll(p, 3, 8, 30, 56)
    s.hat16(p, 3, 18, 28)
    s.arp(p, 3, ch[3], ARP_P1, 27)
    s.arp2(p, 3, ch[3], TRES, 50)
    s.subdrop(p, 0, 64)
    s.note(p, HAT, 0, 0, N('C4'), I['CRASH'], 44)
    s.riser(p, 3, 64); s.revcrash(p, 3, 64)

    # ------------------------------------------------------------ B1 / B2
    for name, idx in (('b1', 5), ('b2', 6)):
        p = s.new(); P[name] = p
        ch = SECTIONS[idx][1]
        for b in range(4):
            groove(p, b, hats='open')
            s.hats(p, b, [2, 6, 10, 14], 30, open_=True)
            s.snare(p, b, [4, 12], 52, inst=I['CLAP'])
            s.bass_off(p, b, ch[b])
            s.arp(p, b, ch[b], ARP_P2, 27)
            s.arp2(p, b, ch[b], TRES, 48)
            s.pad(p, b, ch[b], 42)
            line = CHORUS[(idx - 5) * 4 + b]
            s.seq(p, LEAD, b, line, I['LEAD'], vol=50, vib=VIB)
            toks = line.split()
            bell = []
            for tk in toks:
                if tk in ('=', 'off'):
                    bell.append(tk)
                else:
                    nn = N(tk)
                    bell.append(xm.note_name(nn + 12 if nn + 12 <= N('G6') else nn))
            s.seq(p, ECHO, b, ' '.join(str(x) for x in bell), I['BELL'], vol=40)
        if name == 'b1':
            s.crash(p, 0, 52)
        else:
            s.roll(p, 3, 12, 32, 44)
            s.revcrash(p, 3, 64)

    # ------------------------------------------------------------ C1 / C2 (theme + harmony)
    for name, idx in (('c1', 7), ('c2', 8)):
        p = s.new(); P[name] = p
        ch = SECTIONS[idx][1]
        for b in range(4):
            groove(p, b, kick_extra=(14,) if b in (1, 3) else (), open14=True)
            s.bass_roll16(p, b, ch[b])
            s.arp(p, b, ch[b], ARP_P1, 27)
            s.arp2(p, b, ch[b], TRES, 56)
            s.pad(p, b, ch[b], 36)
            line = THEME[b] if name == 'c1' else (THEME_GM if b == 0 else THEME[4 + b])
            s.seq(p, LEAD, b, line, I['LEAD'], vol=50, vib=VIB)
        if name == 'c1':
            s.crash(p, 0, 54)
        else:
            s.roll(p, 3, 12, 40, 56)
            s.revcrash(p, 3, 50)

    # ------------------------------------------------------------ outro
    p = s.new(); P['out'] = p
    ch = SECTIONS[9][1]
    for b in range(3):
        groove(p, b, open14=b in (0, 2))
        s.bass_roll(p, b, ch[b])
        s.arp(p, b, ch[b], ARP_P2, 27)
        s.arp2(p, b, ch[b], TRES, 48)
        s.pad(p, b, ch[b], 42)
        s.seq(p, ECHO, b, BRIDGE_BELL[b], I['BELL'], vol=48)
    s.roll(p, 2, 12, 42, 60)
    s.crash(p, 0, 44)
    b = 3
    s.kick(p, b, [0, 4]); s.toms(p, b, TOM_FILL)
    for st in (0, 2, 4, 6):
        s.snare(p, b, [st], 34)
    s.roll(p, b, 8, 30, 56)
    s.hat16(p, b, 20, 30)
    s.bass_roll(p, b, ch[b], last=7)
    s.arp(p, b, ch[b], ARP_P1, 28)
    s.arp2(p, b, ch[b], TRES, 48)
    s.pad(p, b, ch[b], 40)
    s.seq(p, ECHO, b, BRIDGE_BELL[3], I['BELL'], vol=48)
    s.riser(p, b, 64); s.revcrash(p, b, 64)

    # lead stops cleanly where the next section has no lead
    for name in ('a3', 'c2'):
        p = P[name]
        p.set(LEAD, 62, note=97)
        p.set(LEAD, 63, note=97)

    # derived parts
    s.add_echo(patterns=[P['a1'], P['a2'], P['a3']])
    s.add_harmony([c for n, cs in SECTIONS if n in ('c1', 'c2') for c in cs],
                  patterns=[P['c1'], P['c2']])
    # the echo must not collide with the harmony/bell channels: it only exists in a1..a3
    return s, P


def build_instruments():
    sm = synth.build_all()

    def mk(name, key, pitch=49, loop_type=0, pan=128, vol=64, finetune=0):
        pcm, sr, loop, f = sm[key]
        if f is not None:
            finetune += int(round(128 * 12 * np.log2(synth.note_freq(pitch) / f)))
        return xm.Sample(name, pcm, sr=sr, volume=vol, panning=pan, loop=loop,
                         loop_type=loop_type if loop else 0, pitch=pitch, finetune=finetune)

    lead_s = mk('lead', 'lead', 61, 1)
    inst = [
        xm.Instrument('kick', mk('kick', 'kick')),
        xm.Instrument('snare', mk('snare', 'snare')),
        xm.Instrument('clap', mk('clap', 'clap')),
        xm.Instrument('hat closed', mk('hatc', 'hatc', pan=150)),
        xm.Instrument('hat open', mk('hato', 'hato', pan=150)),
        xm.Instrument('crash', mk('crash', 'crash')),
        xm.Instrument('tom', mk('tom', 'tom', pitch=37)),
        xm.Instrument('bass', mk('bass', 'bass', pitch=37),
                      vol_env=[(0, 0), (1, 64), (4, 46), (10, 30), (26, 0)]),
        xm.Instrument('lead', lead_s,
                      vol_env=[(0, 0), (1, 64), (8, 52), (14, 52), (18, 0)], vol_sustain=2),
        xm.Instrument('lead echo', mk('lead echo', 'lead', 61, 1, pan=200),
                      vol_env=[(0, 0), (1, 64), (8, 52), (14, 52), (18, 0)], vol_sustain=2),
        xm.Instrument('chip arp', mk('chip arp', 'chip1', 61, 1, pan=70),
                      vol_env=[(0, 0), (1, 64), (4, 34), (9, 16), (20, 0)]),
        xm.Instrument('chip pulse', mk('chip pulse', 'chip2', 61, 1, pan=186),
                      vol_env=[(0, 0), (1, 64), (4, 46), (8, 24), (14, 0)]),
        xm.Instrument('pad', mk('pad', 'pad', 49, 1, pan=104),
                      vol_env=[(0, 0), (3, 34), (14, 58), (30, 58), (44, 0)], vol_sustain=2),
        xm.Instrument('bell', mk('bell', 'bell', 61, pan=118)),
        xm.Instrument('riser', mk('riser', 'riser')),
        xm.Instrument('sub drop', mk('sub drop', 'subdrop')),
        xm.Instrument('rev crash', mk('rev crash', 'revcrash')),
        xm.Instrument('sub bass', mk('sub bass', 'sub', 37, 1),
                      vol_env=[(0, 0), (6, 64), (70, 64), (78, 0)], vol_sustain=2),
    ]
    assert len(inst) == len(I)
    return inst


def write(path, mute=(), order=None, engine_header=True):
    s, P = build_song()
    inst = build_instruments()
    if mute:
        for p in s.pats:
            last = [0] * NCH          # continuation rows carry no instrument number
            for row in p.cells:
                for c, cell in enumerate(row):
                    if cell[1]:
                        last[c] = cell[1]
                    if last[c] in mute and cell[2] is not None:
                        row[c] = (cell[0], cell[1], 0, cell[3], cell[4])
    if order is None:
        order = list(range(len(s.pats)))
    p0 = s.pats[0]
    # Tempo is re-stated with Fxx on the first row of every pattern, so the tune
    # plays at the intended speed no matter which header convention a player
    # uses and no matter where playback starts.
    for p in s.pats:
        n, i, v, f, fp = p.get(KICK, 0)
        p.set(KICK, 0, note=n, inst=i, vol=v, fx=0x0F, fxp=SPEED)
        n, i, v, f, fp = p.get(SNARE, 0)
        p.set(SNARE, 0, note=n, inst=i, vol=v, fx=0x0F, fxp=BPM)
    size = xm.write_xm(path, 'Skeleton Key', inst, s.pats, order, bpm=BPM, speed=SPEED,
                       restart=order.index(1) if 1 in order else 0,
                       engine_header=engine_header)
    return size


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/workspace/build/tune.xm'
    print('wrote', out, write(out), 'bytes')
