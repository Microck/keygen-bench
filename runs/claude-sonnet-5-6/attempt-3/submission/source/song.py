"""'License to Loop' - original keygen tune, composed as data on a global row grid.

Tempo 140 BPM, speed 3 (row = 1/32 note).  72 bars, 18 patterns of 4 bars,
restart at pattern 2 (the first verse).  Key: E minor, final chorus lifts to F# minor.
"""
import numpy as np
from xm import Song, Instrument, note_num
import synth

BPM, SPEED = 140, 3
ROW16 = 2                 # rows per 16th
BAR = 16 * ROW16          # 32 rows
BARS = 72
PATLEN = 4 * BAR          # 128 rows
CHANNELS = 20
(KICK, SNARE, CLAP, HAT, PERC, BASS, STAB, LEAD, ECHO,
 PAD1, PAD2, PAD3, SPARK, CTR, FX, FX2, STAB2, LEAD2, ECHO2, SHIM) = range(CHANNELS)
NOTE_OFF = 97
C4 = note_num('C-4')

def N(s):
    return note_num(s)

# ------------------------------------------------------------------ harmony
def ch(bass, arpbase, i1, i2, pad, tones):
    return dict(bass=N(bass), arp=(N(arpbase), i1, i2), pad=[N(p) for p in pad],
                pcs={(N(t + '4') - 1) % 12 for t in tones.split()})

CHORDS = {
    'Em':     ch('E2',  'E5', 3, 7, ['E4', 'G4', 'B4'],   'E G B'),
    'C':      ch('C2',  'E5', 3, 8, ['E4', 'G4', 'C5'],   'C E G'),
    'G':      ch('G2',  'D5', 5, 9, ['D4', 'G4', 'B4'],   'G B D'),
    'D':      ch('D2',  'D5', 4, 7, ['D4', 'F#4', 'A4'],  'D F# A'),
    'Am':     ch('A1',  'E5', 5, 8, ['E4', 'A4', 'C5'],   'A C E'),
    'Am7':    ch('A1',  'E5', 3, 8, ['E4', 'G4', 'C5'],   'A C E G'),
    'B7':     ch('B1',  'D#5', 3, 6, ['D#4', 'F#4', 'A4'], 'B D# F# A'),
    'Bm':     ch('B1',  'D5', 4, 9, ['D4', 'F#4', 'B4'],  'B D F#'),
    'Cmaj7':  ch('C2',  'E5', 3, 7, ['E4', 'G4', 'B4'],   'C E G B'),
    'Gmaj7':  ch('G2',  'D5', 4, 9, ['D4', 'F#4', 'B4'],  'G B D F#'),
    'F#m7b5': ch('F#2', 'E5', 5, 8, ['E4', 'A4', 'C5'],   'F# A C E'),
    'E7':     ch('E2',  'D5', 6, 9, ['D4', 'G#4', 'B4'],  'E G# B D'),
    'A7':     ch('A1',  'C#5', 3, 6, ['E4', 'G4', 'C#5'], 'A C# E G'),
    # the lifted (F# minor) section
    'D^':     ch('D2',  'F#5', 3, 8, ['F#4', 'A4', 'D5'], 'D F# A'),
    'E':      ch('E2',  'E5', 4, 7, ['E4', 'G#4', 'B4'],  'E G# B'),
    'C#m':    ch('C#2', 'E5', 4, 9, ['E4', 'G#4', 'C#5'], 'C# E G#'),
    'F#m':    ch('F#2', 'F#5', 3, 7, ['F#4', 'A4', 'C#5'], 'F# A C#'),
    'D^maj7': ch('D2',  'F#5', 3, 7, ['F#4', 'A4', 'C#5'], 'D F# A C#'),
    'A':      ch('A1',  'E5', 5, 9, ['E4', 'A4', 'C#5'],  'A C# E'),
}

PROG = (['Cmaj7', 'D', 'Bm', 'Em'] + ['Em', 'C', 'Am', 'B7']              # intro  0-7 (teases the hook)
        + ['Em', 'C', 'G', 'D'] + ['Em', 'C', 'Am', 'B7']            # verse  8-15
        + ['Cmaj7', 'D', 'Bm', 'Em'] + ['Cmaj7', 'D', 'G', 'B7']     # chorus 16-23
        + ['Em', 'C', 'G', 'D'] + ['Em', 'C', 'Am', 'B7']            # verse2 24-31
        + ['Cmaj7', 'D', 'Bm', 'Em'] + ['Cmaj7', 'D', 'G', 'E7']     # chorus 32-39
        + ['Am7', 'D', 'Gmaj7', 'Cmaj7'] + ['F#m7b5', 'B7', 'Em', 'B7']  # break 40-47
        + ['Em', 'C', 'G', 'D'] + ['Em', 'C', 'Am', 'B7']            # solo   48-55
        + ['Cmaj7', 'D', 'Bm', 'Em'] + ['Cmaj7', 'D', 'Em', 'A7']    # final  56-63
        + ['D^maj7', 'E', 'C#m', 'F#m'] + ['D^maj7', 'E', 'A', 'B7'])  # lift 64-71
assert len(PROG) == BARS

# ------------------------------------------------------------------ timeline
class Timeline:
    def __init__(self):
        self.cells = {}
        self.master = 0.93

    def put(self, row, chan, note=None, ins=None, vol=None, fx=None, par=None):
        if row < 0 or row >= BARS * BAR:
            return
        c = self.cells.setdefault((row, chan), [0, 0, 0, 0, 0])
        if note is not None:
            c[0] = note
        if ins is not None:
            c[1] = ins
        if vol is not None:
            c[2] = 0x10 + int(round(min(64, max(0, vol * self.master))))
        if fx is not None:
            c[3] = fx
        if par is not None:
            c[4] = par

    def has_note(self, row, chan):
        c = self.cells.get((row, chan))
        return bool(c and c[0] and c[0] != NOTE_OFF)

T = Timeline()
INS, IDX = synth.build_instruments(BAR * 60.0 / (BPM * 8))
I = IDX

# ------------------------------------------------------------------ melody
def parse(text, bar0):
    bars = [b.split() for b in text.strip().split('|')]
    out = []
    for bi, toks in enumerate(bars):
        pos = 0
        for tok in toks:
            name, dur = tok.split(':')
            dur = float(dur)            # in 16ths; .5 = one row
            flags = ''
            while name and name[0] in '^_&':
                flags += name[0]; name = name[1:]
            note = None if name == 'r' else N(name)
            out.append(((bar0 + bi) * BAR + int(pos * ROW16), int(dur * ROW16), note, flags))
            pos += dur
        assert pos == 16, (bar0 + bi, toks, pos)
    return out

def bar_of(row):
    return row // BAR

def lead_line(events, chan, vol, lo, hi, pan, split='C-6', vib=0x83, vib_min=8,
              echo=None, echo_vol=0.36, echo_pan=214, echo_delay=6, tap2=0.16, tap2_pan=24,
              swell=False):
    sp = N(split)
    starts = {row for row, d, n, f in events if n is not None}
    def emit(c, shift, v, p, ornaments=True):
        prev = None
        for row, dur, n, fl in events:
            if n is None:
                prev = None
                continue
            r = row + shift
            ins = hi if (n >= sp or '&' in fl) else lo
            # phrasing: lean on downbeats, relax passing 16ths
            v_n = v * (1.06 if row % BAR == 0 else 0.90 if dur <= ROW16 and row % (4 * ROW16) else 1.0)
            v_n *= 10 ** (-0.11 * max(0, n - N('E5')) / 20)    # tame the top of the range
            if v == vol and n < N('E5'):
                v_n *= 1.06
            if '_' in fl and ornaments:         # scoop up into the note from a semitone below
                T.put(r, c, note=n - 1, ins=ins, vol=v_n, fx=8, par=p)
                T.put(r + 1, c, note=n, fx=3, par=0x0C)
            elif '^' in fl and prev is not None:
                speed = min(255, max(1, abs(n - prev) * 4))
                T.put(r, c, note=n, vol=v_n, fx=3, par=speed)
                T.put(r + 1, c, fx=3, par=0)
                T.put(r + 2, c, fx=3, par=0)
            else:
                T.put(r, c, note=n, ins=ins, vol=v_n, fx=8, par=p)
            if '&' in fl and ornaments:         # chiptune triad flourish on a held note
                for rr in range(r + 2, r + dur):
                    T.put(rr, c, fx=0, par=0x74)
            elif dur >= vib_min:
                for rr in range(r + 5, r + dur):
                    T.put(rr, c, fx=4, par=vib)
            if swell and dur >= 6 * ROW16 // 2:    # breathe into held notes
                for j in range(min(dur, 10)):
                    T.put(r + j, c, vol=v_n * (0.62 + 0.38 * j / 9))
            if (row + dur) not in starts:
                T.put(r + dur, c, note=NOTE_OFF)
            prev = n
    emit(chan, 0, vol, pan)
    if echo is not None:
        emit(echo, echo_delay, vol * echo_vol, echo_pan, ornaments=False)
        if tap2:
            emit(ECHO2, echo_delay * 2, vol * tap2, tap2_pan, ornaments=False)

def harmony_line(events, chan, vol, lo, hi, pan):
    """a consonant second voice: nearest chord tone at least a minor third below"""
    starts = {row for row, d, n, f in events if n is not None}
    for row, dur, n, fl in events:
        if n is None:
            continue
        pcs = CHORDS[PROG[bar_of(row)]]['pcs']
        h = n - 3
        while (h - 1) % 12 not in pcs:
            h -= 1
        T.put(row, chan, note=h, ins=(hi if h >= N('C-6') else lo), vol=vol, fx=8, par=pan)
        if dur >= 8:
            for rr in range(row + 5, row + dur):
                T.put(rr, chan, fx=4, par=0x82)
        if (row + dur) not in starts:
            T.put(row + dur, chan, note=NOTE_OFF)

# ------------------------------------------------------------------ parts
def seq(bar, chan, ins, pattern, vols, note=C4, pan=None):
    """16th-step drum string: x = hit, X = accent, g = ghost"""
    assert len(pattern) == 16, pattern
    for i, c in enumerate(pattern):
        if c in vols:
            extra = {}
            if pan is not None:
                extra = dict(fx=8, par=pan)
            T.put(bar * BAR + i * ROW16, chan, note=note, ins=ins, vol=vols[c], **extra)

def kick(bar, pattern, v=70):
    seq(bar, KICK, I['kick'], pattern, {'x': v, 'X': v, 'g': v * 0.6})

def snare(bar, pattern, v=60):
    seq(bar, SNARE, I['snare'], pattern, {'x': v, 'X': v * 1.15, 'g': v * 0.33})

def clap(bar, pattern, v=34):
    seq(bar, CLAP, I['clap'], pattern, {'x': v, 'g': v * 0.4})

def hats(bar, chh, ohh='................', vc=29, vo=31, pan_wiggle=True):
    for i in range(16):
        r = bar * BAR + i * ROW16
        pan = (146 if i % 4 < 2 else 188) if pan_wiggle else 160
        if ohh[i] in 'xX':
            T.put(r, HAT, note=C4, ins=I['ohh'], vol=vo, fx=8, par=170)
        elif chh[i] != '.':
            v = {'x': vc, 'X': vc * 1.3, 'g': vc * 0.45}[chh[i]]
            T.put(r, HAT, note=C4, ins=I['chh'], vol=v, fx=8, par=pan)

def shaker(bar, v=18):
    for i in range(16):
        acc = (0.55, 0.75, 1.0, 0.7)[i % 4]
        T.put(bar * BAR + i * ROW16, PERC, note=C4, ins=I['shaker'], vol=v * acc, fx=8,
              par=64)

def bass(bar, pattern, v=34, chord=None):
    c = CHORDS[chord or PROG[bar]]
    for row, semi, length, acc in pattern:
        r = bar * BAR + row
        T.put(r, BASS, note=c['bass'] + semi, ins=I['bass'], vol=v * acc)
        if length == 1:                     # tight 16th: note cut on the second row
            T.put(r + 1, BASS, fx=0x0E, par=0xC1)
        elif not T.has_note(r + length, BASS):
            T.put(r + length, BASS, note=NOTE_OFF)

BASS_VERSE = [(0, 0, 3, 1.0), (6, 0, 3, 0.85), (12, 12, 3, 0.95), (16, 0, 3, 1.0),
              (20, 0, 2, 0.75), (22, 7, 2, 0.8), (24, 12, 3, 0.95), (28, 0, 3, 0.85)]
BASS_VERSE_B = [(0, 0, 3, 1.0), (6, 0, 3, 0.85), (10, 0, 2, 0.7), (12, 12, 3, 0.95),
                (16, 0, 3, 1.0), (22, 7, 3, 0.85), (26, 10, 2, 0.8), (28, 12, 4, 0.95)]
BASS_CHORUS = [(0, 0, 4, 1.0), (4, 12, 3, 1.0), (8, 0, 4, 1.0), (12, 12, 3, 1.0),
               (16, 0, 4, 1.0), (20, 12, 3, 1.0), (24, 0, 4, 1.0), (28, 12, 3, 1.0)]
BASS_CHORUS_TURN = BASS_CHORUS[:6] + [(24, 0, 2, 1.0), (26, 12, 2, 0.9), (28, 7, 2, 0.9),
                                      (30, 10, 2, 0.95)]
BASS_CHORUS_5 = BASS_CHORUS[:7] + [(28, 7, 3, 1.0)]
BASS_SOLO = [(i * 2, (12 if i % 8 in (2, 5, 7) else 0), 2 if i % 8 in (2, 5, 7) else 1,
              (1.0 if i % 4 == 2 else 0.82)) for i in range(16)]

EMIN = [4, 6, 7, 9, 11, 0, 2]          # pitch classes of E natural minor

def walk_bass(bar):
    """turn the last bass note of a bar into a scale step that leads to the next root"""
    cur = CHORDS[PROG[bar]]['bass']
    nxt = CHORDS[PROG[bar + 1]]['bass']
    if nxt == cur:
        note = cur + 7
    else:
        step = 1 if cur > nxt else -1
        note = nxt + step
        while (note - 1) % 12 not in EMIN:
            note += step
    c = T.cells.get((bar * BAR + 28, BASS))
    if c and c[0] and c[0] != NOTE_OFF:
        c[0] = note

def stabs(bar, rhythm, v=26, chord=None, vmul=None):
    c = CHORDS[chord or PROG[bar]]
    base, i1, i2 = c['arp']
    param = (i2 << 4) | i1          # FT2 plays base, low nibble, high nibble
    for k, (pos, length) in enumerate(rhythm):
        r = bar * BAR + pos * ROW16
        vv = v * (vmul[k % len(vmul)] if vmul else 1.0)
        rows = int(length * ROW16)
        T.put(r, STAB, note=base, ins=I['arp'], vol=vv, fx=0, par=param)
        for j in range(1, rows):
            T.put(r + j, STAB, fx=0, par=param, vol=vv * (1.0 - 0.45 * j / rows))
        if not T.has_note(r + rows, STAB):
            T.put(r + rows, STAB, note=NOTE_OFF)

PUMP = [0.22, 0.40, 0.58, 0.76, 0.90, 1.0, 1.0, 1.0]
pad_state = {}

def pads(bar, v=18, pump=True, chord=None, retrig=False, fade=None):
    c = CHORDS[chord or PROG[bar]]
    pans = (26, 230, 128)
    for k, chan in enumerate((PAD1, PAD2, PAD3)):
        note = c['pad'][k]
        r0 = bar * BAR
        vol_at = lambda row: (v if fade is None else fade(row)) * (PUMP[row % 8] if pump else 1.0) \
            * (0.85 if k == 2 else 1.0)
        if retrig or pad_state.get(chan) != note:
            if not pump and chan in pad_state:
                # already sounding: skip the slow attack (9xx) so chords cross over cleanly;
                # no instrument number, so the panning stays
                T.put(r0, chan, note=note, vol=vol_at(r0), fx=0x09, par=0x1C)
            else:
                T.put(r0, chan, note=note, ins=I['pad'], vol=vol_at(r0), fx=8, par=pans[k])
            pad_state[chan] = note
        last = None
        for row in range(r0, r0 + BAR):
            val = int(round(vol_at(row)))
            if val != last or row == r0:
                T.put(row, chan, vol=val)
                last = val

def pads_off(row):
    for chan in (PAD1, PAD2, PAD3):
        T.put(row, chan, note=NOTE_OFF)
        pad_state.pop(chan, None)

def tones_of(chord, base_oct=1):
    p = CHORDS[chord]['pad']
    return [x + 12 * base_oct for x in p] + [x + 12 * (base_oct + 1) for x in p]

def arpline(bar, order, v, ins, step=1, pans=(56, 200), acc=(1.0, 0.7, 0.85, 0.7),
            chord=None, octave=1, chan=SPARK, limit='C-7'):
    """written-out arpeggio on 16th steps"""
    tones = tones_of(chord or PROG[bar], octave)
    for i, idx in enumerate(order):
        r = bar * BAR + i * step * ROW16
        if r >= (bar + 1) * BAR:
            break
        if idx is None:
            continue
        n = tones[idx]
        while n > N(limit):
            n -= 12
        T.put(r, chan, note=n, ins=ins, vol=v * acc[i % len(acc)], fx=8,
              par=pans[i % len(pans)])

SPARK_A = [0, 1, 2, 3, 4, 5, 4, 3, 2, 3, 4, 5, 4, 3, 2, 1]
SPARK_B = [3, 2, 1, 0, 1, 2, 3, 4, 5, 4, 3, 2, 3, 4, 5, 4]
OSTINATO = [0, 2, 1, 3, 2, 4, 1, 3, 0, 2, 1, 3, 2, 5, 4, 3]

def hit(bar, chan, ins, v, note=C4, pos=0, pan=None):
    extra = {} if pan is None else dict(fx=8, par=pan)
    T.put(bar * BAR + pos * ROW16, chan, note=note, ins=I[ins], vol=v, **extra)

def tom_fill(bar, start=8, v=36):
    """descending toms tuned to the chord of the bar"""
    pcs = CHORDS[PROG[bar]]['pcs']
    notes = [n for n in range(N('G#4'), N('D#3'), -1) if (n - 1) % 12 in pcs]
    pans = [90, 100, 118, 128, 140, 156, 170, 180]
    for j in range(16 - start):
        k = j * 8 // (16 - start)
        T.put(bar * BAR + (start + j) * ROW16, FX2, note=notes[min(len(notes) - 1, k)], ins=I['tom'],
              vol=v * (0.7 + 0.3 * j / (16 - start)), fx=8, par=pans[k])

def roll(row0, row1, v0, v1):
    """accelerating snare roll between two rows"""
    r = row0
    while r < row1:
        prog = (r - row0) / (row1 - row0)
        step = 8 if prog < 0.25 else 4 if prog < 0.5 else 2 if prog < 0.75 else 1
        T.put(r, SNARE, note=C4 + (0 if prog < 0.5 else int((prog - 0.5) * 10)), ins=I['snare'],
              vol=v0 + (v1 - v0) * prog ** 1.3)
        r += step

# ------------------------------------------------------------------ melodies
INTRO_BELL = """
E5:3 G5:3 B5:4 A5:2 G5:2 E5:2 | F#5:3 A5:3 D6:4 B5:2 A5:2 F#5:2 |
B5:3 D6:3 F#6:4 E6:2 D6:2 B5:2 | E6:6 D6:2 B5:4 G5:4 |
B5:6 E6:6 F#6:4 | G6:6 E6:4 C6:6 | A5:6 C6:6 E6:4 | D#6:8 B5:8
"""
VERSE1 = """
B4:3 E5:3 F#5:2 G5:4 F#5:2 E5:2 |
G5:6 E5:2 r:2 C5:2 D5:2 E5:2 |
D5:3 G5:3 A5:2 _B5:4 A5:2 G5:2 |
A5:6 F#5:2 r:4 E5:2 D5:2 |
B4:3 E5:3 F#5:2 G5:4 F#5:2 E5:2 |
_C6:6 D6:2 G5:4 E5:2 G5:2 |
A5:3 C6:3 _E6:2 D6:4 C6:2 A5:2 |
B5:6 A5:2 F#5:4 D#5:4
"""
VERSE2 = """
B4:2 E5:2 F#5:2 G5:2 B5:4 F#5:2 E5:2 |
G5:4 E5:2 G5:2 C6:4 B5:2 G5:2 |
D5:2 G5:2 A5:2 B5:2 D6:4 B5:2 G5:2 |
A5:6 F#5:2 D5:4 E5:2 F#5:2 |
B4:2 E5:2 F#5:2 G5:2 B5:4 F#5:2 E5:2 |
_C6:6 D6:2 G5:4 C6:2 E6:2 |
E6:3 C6:3 A5:2 D6:4 E6:2 C6:2 |
D#6:6 B5:2 F#5:4 D#5:4
"""
CHORUS_A = """
_E5:3 G5:3 B5:4 A5:2 G5:2 E5:2 |
F#5:3 A5:3 D6:4 B5:2 A5:2 F#5:2 |
B5:3 D6:3 _F#6:4 E6:2 D6:2 B5:2 |
E6:6 D6:2 B5:4 G5:2 B5:2
"""
CHORUS_B = """
_E5:3 G5:3 B5:4 D6:2 E6:2 G6:2 |
F#6:3 E6:3 D6:4 A5:2 B5:2 D6:2 |
B5:6 G5:2 D6:4 _G6:4 |
F#6:6 D#6:2 B5:4 F#5:2 A5:2
"""
CHORUS_B2 = """
_E5:3 G5:3 B5:4 D6:2 E6:2 G6:2 |
F#6:3 E6:3 D6:4 A5:2 B5:2 D6:2 |
B5:6 G5:2 D6:4 G6:4 |
E6:6 D6:2 B5:4 G#5:2 B5:2
"""
BREAK = """
r:2 C6:4 B5:2 C6:4 E6:4 |
D6:6 A5:2 F#5:4 A5:4 |
r:2 B5:4 A5:2 B5:4 D6:4 |
E6:10 G5:2 B5:4 |
C6:6 B5:2 A5:4 E6:4 |
D#6:8 B5:4 F#5:4 |
G5:6 F#5:2 E5:4 B5:4 |
F#5:4 A5:4 &B5:8
"""
SOLO = """
E5:1 G5:1 B5:1 E6:1 D6:1 B5:1 G5:1 B5:1 D6:4 B5:2 A5:2 |
G5:1 C6:1 E6:1 G6:1 E6:1 C6:1 G5:1 C6:1 B5:4 G5:2 E5:2 |
D5:1 G5:1 B5:1 D6:1 G6:1 D6:1 B5:1 D6:1 F#6:4 D6:2 E6:2 |
^A6:6 F#6:2 D6:2 A5:2 F#5:4 |
_E6:6 F#6:2 ^G6:4 F#6:2 E6:2 |
E6:4 ^D6:2 C6:2 G5:2 A5:2 C6:2 E6:2 |
A5:.5 C6:.5 E6:.5 A6:.5 C7:.5 A6:.5 E6:.5 C6:.5 A5:.5 C6:.5 E6:.5 A6:.5 E6:.5 C6:.5 A5:.5 C6:.5 E6:2 ^A6:2 G6:2 E6:2 |
F#6:2 D#6:2 B5:2 A5:2 B5:.5 D#6:.5 F#6:.5 A6:.5 B5:.5 D#6:.5 F#6:.5 A6:.5 B6:4
"""
# the last lap of the hook is played with a few flourishes
FINAL_A = """
_E5:3 G5:3 B5:4 A5:2 G5:2 E5:2 |
F#5:3 A5:3 D6:2 E6:1 D6:1 B5:2 A5:2 F#5:2 |
B5:3 D6:3 _F#6:4 E6:2 D6:2 B5:2 |
E6:4 F#6:1 E6:1 D6:2 B5:4 G5:2 B5:2 |
_E5:3 G5:3 B5:4 D6:2 E6:2 G6:2 |
F#6:3 E6:3 D6:4 A5:2 B5:1 D6:1 E6:1 F#6:1 |
B5:6 G5:2 E6:4 G6:4 |
E6:6 C#6:2 A5:4 C#5:2 E5:2
"""
FINAL_B = """
_F#5:3 A5:3 C#6:4 B5:2 A5:2 F#5:2 |
G#5:3 B5:3 E6:4 C#6:2 B5:2 G#5:2 |
C#6:3 E6:3 _G#6:4 F#6:2 E6:2 C#6:2 |
F#6:6 E6:2 C#6:4 A5:2 C#6:2 |
F#5:3 A5:3 C#6:4 E6:2 F#6:2 A6:2 |
G#6:3 F#6:3 E6:4 B5:2 C#6:2 E6:2 |
C#6:6 A5:2 E6:4 _A6:4 |
F#6:6 D#6:2 &B5:8
"""

# ------------------------------------------------------------------ arrangement
def arrange():
    lo, hi = I['lead'], I['leadhi']

    # ---- intro A (0-3): pads swell, pluck arpeggio, glass bells
    hit(0, FX, 'impact', 40)
    intro_fade = lambda row: 16 + 10 * min(1.0, row / (6 * BAR))
    for b in range(0, 8):
        pads(b, pump=False, fade=intro_fade)
    for b in range(0, 4):
        arpline(b, SPARK_A, 27 + 3 * b, I['pluck'], octave=0)
    lead_line(parse(INTRO_BELL, 0), LEAD, 50, I['bell'], I['bell'], 108, vib=0x71,
              echo=ECHO, echo_vol=0.45, echo_pan=200)
    # ---- intro B (4-7): groove assembles
    hit(4, FX, 'crash', 22)
    for b in range(4, 8):
        arpline(b, SPARK_A if b % 2 == 0 else SPARK_B, 26 + (b - 4), I['pluck'], octave=0)
        hats(b, 'xgXgxgXgxgXgxgXg', vc=9 + 3 * (b - 4))
    for b in (4, 5):
        kick(b, 'x.......x.......', 40 + 6 * (b - 4))
    kick(6, 'x...x...x...x...', 54)
    kick(7, 'x...x...x.......', 56)
    for b in (4, 5):
        bass(b, [(0, 0, 24, 0.55)])
    bass(6, [(4, 0, 3, 0.8), (12, 0, 3, 0.8), (20, 0, 3, 0.85), (28, 0, 3, 0.9)])
    bass(7, [(4, 0, 3, 0.9), (12, 0, 3, 0.9), (20, 0, 3, 0.95)])
    hit(6, FX2, 'riser', 40)
    roll(7 * BAR, 8 * BAR - 4, 10, 44)
    hit(3, FX2, 'rev', 22)
    hit(7, FX, 'rev', 36)

    # ---- verse 1 (8-15)
    pads_off(8 * BAR)
    lead_line(parse(VERSE1, 8), LEAD, 54, lo, hi, 112, echo=ECHO)
    hit(8, FX, 'crash', 36)
    hit(8, FX2, 'impact', 30)
    for b in range(8, 16):
        k = 'x.....x...x.....' if b % 2 == 0 else 'x.....x...x..x..'
        kick(b, k, 62)
        snare(b, '....x.......x...', 58)
        hats(b, 'XgxgXgxgXgxgXg.g', '..............x.')
        bass(b, BASS_VERSE if b % 4 != 3 else BASS_VERSE_B, v=33)
        if b % 4 != 3:
            walk_bass(b)
        stabs(b, [(0, 2), (3, 2), (6, 2), (10, 1.5), (12, 2.5)], v=24 if b < 12 else 31,
              vmul=(1.0, 0.8, 0.9, 0.7, 0.85))
    for b in (9, 11):
        arpline(b, [None] * 8 + [0, 1, 2, 3, 4, 3, 2, 1], 27, I['pluck'], octave=1)
    arpline(13, [None] * 12 + [3, 4, 5, 4], 24, I['pluck'], octave=0)
    for b in range(12, 16):                 # pads creep in ahead of the chorus
        pads(b, v=9 + 2 * (b - 12), pump=True, retrig=True)
        shaker(b, 7 + 2 * (b - 12))
    # fill
    snare(15, '....x.......xgxX')
    tom_fill(15, start=12, v=30)
    hit(15, FX, 'rev', 40)
    floor_drop(15)

    # ---- chorus 1 (16-23)
    lead_line(parse(CHORUS_A + '|' + CHORUS_B, 16), LEAD, 66, lo, hi, 116, echo=ECHO)
    chorus_bed(16, 24, final=False)
    snare(23, '....x.......x.xx')
    tom_fill(23, start=12, v=30)
    hit(23, FX, 'rev', 32)

    # ---- verse 2 (24-31)
    pads_off(24 * BAR)
    lead_line(parse(VERSE2, 24), LEAD, 54, I['pulse'], I['pulse'], 112, echo=ECHO)
    hit(24, FX, 'crash', 32)
    for b in range(24, 32):
        kick(b, 'x.....x.x.x.....' if b % 2 == 0 else 'x.....x...x..x..', 62)
        snare(b, '....x..g.g..x...' if b % 4 != 3 else '....x..g.g..x..g', 58)
        clap(b, '....x.......x...', 20)
        hats(b, 'XgxgXgxgXgxgXgx.', '..............x.' if b % 2 else '................')
        shaker(b, 14)
        bass(b, BASS_VERSE if b % 4 != 3 else BASS_VERSE_B, v=33)
        if b % 4 != 3:
            walk_bass(b)
        stabs(b, [(2, 1.5), (6, 1.5), (10, 1.5), (14, 1.5)], v=31)
        arpline(b, OSTINATO, 18 + (4 if b >= 28 else 0), I['pluck'], octave=0,
                pans=(188, 200), acc=(1.0, 0.65, 0.8, 0.65), chan=CTR)
    for b in range(28, 32):
        pads(b, v=9 + 2 * (b - 28), pump=True, retrig=True)
    snare(31, '....x...x.x.xxxx')
    tom_fill(31, start=12, v=32)
    hit(31, FX, 'rev', 40)
    floor_drop(31)

    # ---- chorus 2 (32-39), ending on E7 to open the breakdown
    lead_line(parse(CHORUS_A + '|' + CHORUS_B2, 32), LEAD, 66, lo, hi, 116, echo=ECHO)
    chorus_bed(32, 40, final=False, bells=True)
    for b in range(32, 40):
        shaker(b, 11)
    snare(39, '....x...x.x.x.xx', 50)
    tom_fill(39, start=8, v=32)
    hit(39, FX, 'rev', 36)

    # ---- breakdown (40-47)
    for c in (KICK, SNARE, CLAP, HAT, PERC, BASS, STAB, SPARK, CTR):
        T.put(40 * BAR, c, note=NOTE_OFF)
    hit(40, FX, 'impact', 42)
    hit(40, FX2, 'crash', 30)
    brk_fade = lambda row: 24 if row < 44 * BAR else 19 + 14 * (row - 44 * BAR) / (4 * BAR)
    for b in range(40, 48):
        pads(b, pump=False, fade=brk_fade, retrig=True)
        arpline(b, [0, 1, 2, 3, 4, 3, 2, 1], 13, I['bell'], step=2, octave=1,
                pans=(48, 208), acc=(1.0, 0.75, 0.85, 0.75), limit='C-7')
    lead_line(parse(BREAK, 40), LEAD, 47, I['soft'], I['soft'], 120, vib=0x84, echo=ECHO,
              echo_vol=0.45, echo_delay=12, echo_pan=192, swell=True)
    for b in range(40, 44):                  # a little air over the quiet part
        for i in range(2, 16, 4):
            T.put(b * BAR + i * ROW16, PERC, note=C4, ins=I['shaker'], vol=17 + 2 * (b - 40), fx=8,
                  par=64 if i % 8 == 2 else 192)
    for b in (42, 43):
        bass(b, [(0, 0, 28, 0.6)])
    for b in (44, 45):
        bass(b, [(0, 0, 14, 0.7), (16, 0, 14, 0.7)])
        hats(b, 'x...x...x...x...', vc=12)
    bass(46, [(i * 4, 0, 3, 0.55 + 0.05 * i) for i in range(8)])
    bass(47, [(i * 2, 0 if i % 2 == 0 else 12, 1, 0.6 + 0.025 * i) for i in range(14)])
    kick(46, 'x...x...x...x...', 44)
    kick(47, 'x...x...x.x.x...', 52)
    hats(46, 'x.x.x.x.x.x.x.x.', vc=14)
    hats(47, 'xxxxxxxxxxxxxx..', vc=14)
    stabs(46, [(0, 1.5), (2, 1.5), (4, 1.5), (6, 1.5), (8, 1.5), (10, 1.5), (12, 1.5), (14, 1.5)],
          v=30, vmul=(0.55, 0.45, 0.65, 0.55, 0.75, 0.65, 0.85, 0.75))
    stabs(47, [(i, 0.5) for i in range(14)], v=32,
          vmul=tuple(0.6 + 0.035 * i for i in range(14)))
    hit(46, FX2, 'riser', 52)
    roll(46 * BAR, 48 * BAR - 4, 6, 46)
    hit(47, FX, 'rev', 42)

    # ---- solo (48-55)
    pads_off(48 * BAR)
    lead_line(parse(SOLO, 48), LEAD, 51, I['solo'], I['solohi'], 120, vib=0x84, vib_min=8,
              echo=ECHO, echo_vol=0.29, echo_pan=200, echo_delay=6, tap2=0.10)
    hit(48, FX, 'crash', 40)
    hit(48, FX2, 'impact', 34)
    # two lyrical bars of the solo become a duet
    duet = [e for e in parse(SOLO, 48) if 52 <= bar_of(e[0]) < 54]
    harmony_line(duet, CTR, 17, I['pulse'], I['pulse'], 72)
    for b in range(48, 56):
        kick(b, 'x..x......xx....' if b % 2 == 0 else 'x..x...x..x..x..')
        snare(b, '....x..g.g..x..g')
        clap(b, '....x.......x...', 22)
        hats(b, 'XgxgXgxgXgxgXgxg', '..............x.' if b % 2 else '......x.........')
        bass(b, BASS_SOLO, v=34)
        stabs(b, [(2, 1.5), (5, 1), (10, 1.5), (13, 1)], v=28)
    for b in range(52, 56):
        pads(b, v=13, pump=True, retrig=(b == 52))
    snare(55, '....x.x.x.xxxxxX')
    tom_fill(55, start=8, v=30)
    hit(55, FX, 'rev', 44)
    floor_drop(55)

    # ---- final chorus (56-63) and lift (64-71)
    fa = parse(FINAL_A, 56)
    fb = parse(FINAL_B, 64)
    lead_line(fa + fb, LEAD, 61, lo, hi, 108, echo=ECHO, echo_vol=0.3, echo_pan=208)
    harmony_line(fa + fb, CTR, 23, I['pulse'], I['pulse'], 188)
    chorus_bed(56, 64, final=True)
    snare(63, '....x.......x.xx', 52)
    hit(62, FX2, 'riser', 34)               # wind up into the key change
    hit(63, FX, 'rev', 38)
    hit(64, FX2, 'impact', 36)
    chorus_bed(64, 72, final=True)
    # last bar: big turnaround back to the verse
    snare(71, '....x...x.xxxxxX')
    tom_fill(71, start=10, v=34)
    hit(71, FX, 'rev', 46)
    floor_drop(71)
    # last-beat stutter: retriggered snare swelling into the wrap
    for i in range(4):
        T.put(71 * BAR + 28 + i, SNARE, note=C4 + i, ins=I['snare'], vol=26 + 9 * i, fx=0x0E,
              par=0x91 if i >= 2 else 0x92)

def floor_drop(bar, channels=(KICK, BASS, STAB)):
    """mute the low end for the last beat so the next downbeat lands harder"""
    for c in channels:
        for row in range(bar * BAR + 24, (bar + 1) * BAR):
            T.cells.pop((row, c), None)
        T.put(bar * BAR + 24, c, note=NOTE_OFF)

def chorus_bed(b0, b1, final=False, bells=False):
    hit(b0, FX, 'crash', 40)
    hit(b0 + 4, FX, 'crash', 24)
    if b0 != 64:
        hit(b0, FX2, 'impact', 30)
    for b in range(b0, b1):
        kick(b, 'x...x...x...x.x.' if (b - b0) % 4 == 3 else 'x...x...x...x...')
        snare(b, '....x.......x...', 59)
        clap(b, '....x.......x...', 36)
        hats(b, 'xg.gxg.gxg.gxg.g' if b0 == 64 else '.g.g.g.g.g.g.g.g', '..x...x...x...x.', vc=26, vo=29)
        if final:
            shaker(b, 13)
        turn = (b - b0) % 8 == 7
        fifth = (b - b0) % 4 == 1            # every fourth bar answers on the fifth
        bass(b, BASS_CHORUS_TURN if turn else BASS_CHORUS_5 if fifth else BASS_CHORUS, v=33)
        stabs(b, [(2, 1.5), (6, 1.5), (10, 1.5), (13, 1), (15, 1)], v=30)
        pads(b, v=23, pump=True, retrig=True)
        if not (b0 == 16 and b < 20):        # first chorus: the sparkle joins halfway
            arpline(b, SPARK_A if b % 2 == 0 else SPARK_B, 22 if not final else 21,
                    I['pluck'], octave=1, pans=(32, 224), acc=(0.65, 0.85, 1.0, 0.85))
        if bells and (b - b0) % 4 == 0:
            tones = tones_of(PROG[b], 1)
            T.put(b * BAR, CTR, note=tones[3], ins=I['bell'], vol=18, fx=8, par=176)

def fade_delay_tails(restart_bar=8):
    """the looping echo voices would hang over the wrap: slide them out quickly"""
    for chan, rows, slide in ((ECHO, 6, 0x62), (ECHO2, 12, 0x61)):
        for row in range(restart_bar * BAR, restart_bar * BAR + rows):
            c = T.cells.setdefault((row, chan), [0, 0, 0, 0, 0])
            if not c[0]:
                c[2] = slide          # volume column: slide down

def close_loop(restart_bar=8):
    """anything still sustaining when the song wraps gets silenced at the restart row"""
    looped = {I[k] for k in ('bass', 'arp', 'arp2', 'lead', 'leadhi', 'pad', 'solo', 'solohi',
                             'pulse', 'soft')}
    r0 = restart_bar * BAR
    for chan in range(CHANNELS):
        last = None
        if chan == ECHO2:
            continue
        for row in range(BARS * BAR):
            c = T.cells.get((row, chan))
            if c and c[0]:
                if c[0] == NOTE_OFF:
                    last = None
                elif c[1]:
                    last = c[1]
        here = T.cells.get((r0, chan))
        if last in looped and not (here and here[0]):
            if chan not in (ECHO, ECHO2):   # delay tails spill over; replaced a few rows later
                T.put(r0, chan, note=NOTE_OFF)

def run_up(bar, rows=8, v=20, chord=None):
    """32nd-note flourish through the chord, landing on the next downbeat"""
    base = sorted(CHORDS[chord or PROG[bar]]['pad'])
    tones = [n + o for o in (0, 12, 24) for n in base]
    tones = tones[-rows - 0:] if len(tones) >= rows else tones
    for i, n in enumerate(tones):
        r = (bar + 1) * BAR - rows + i
        T.put(r, SPARK, note=n, ins=I['pluck'], vol=v * (0.55 + 0.45 * i / rows), fx=8,
              par=40 + int(176 * i / max(1, rows - 1)))

def cascade(row0, notes, v0, v1, pan0, pan1, ins='pluck', chan=CTR):
    """harp-like 32nd-note sweep"""
    for i, n in enumerate(notes):
        k = i / max(1, len(notes) - 1)
        T.put(row0 + i, chan, note=N(n), ins=I[ins], vol=v0 + (v1 - v0) * k, fx=8,
              par=int(pan0 + (pan1 - pan0) * k))

def echo_stabs(delay=3, ratio=0.36):
    """a delayed copy of the chord stabs on the right (its instrument is panned there)"""
    for (row, chan), c in sorted(T.cells.items()):
        if chan != STAB:
            continue
        r = row + delay
        note, ins, vol, fx, par = c
        if note == NOTE_OFF:
            T.put(r, STAB2, note=NOTE_OFF)
            continue
        v = (vol - 0x10) * ratio / T.master if vol else None
        T.put(r, STAB2, note=note or None, ins=I['arp2'] if ins else None, vol=v, fx=fx, par=par)

def octave_double(b0, b1, ratio=0.30):
    for (row, chan), c in sorted(T.cells.items()):
        if chan != LEAD or not (b0 * BAR <= row < b1 * BAR):
            continue
        note, ins, vol, fx, par = c
        if note and note != NOTE_OFF:
            note -= 12
            if ins == I['leadhi'] and note < N('C-6'):
                ins = I['lead']
        v = (vol - 0x10) * ratio / T.master if vol else None
        if fx == 8:
            par = 64
        T.put(row, LEAD2, note=note or None, ins=ins or None, vol=v, fx=fx, par=par)
    T.put(b1 * BAR, LEAD2, note=NOTE_OFF)

def gate_pads(b0, b1):
    """16th-note trance gate written into the volume column.  Note rows drop the
    instrument number (keeps panning) and use 9xx to skip the pad's slow attack."""
    for chan in (PAD1, PAD2, PAD3):
        base_vol = None
        for row in range(b0 * BAR, b1 * BAR):
            c = T.cells.get((row, chan))
            if c and c[2]:
                base_vol = (c[2] - 0x10) / T.master
            if c and c[0] and c[0] != NOTE_OFF:
                c[1], c[3], c[4] = 0, 0x09, 0x1C
            if base_vol is not None:
                T.put(row, chan, vol=base_vol * (1.0, 1.0, 0.12, 0.12)[row % 4])

# extra tracker ornaments: hat retrigger rolls at the end of phrases
def hat_rolls(bars):
    for b in bars:
        r = b * BAR + 30
        T.put(r, HAT, note=C4, ins=I['chh'], vol=18, fx=0x0E, par=0x91)
        T.put(r - 2, HAT, note=C4, ins=I['chh'], vol=13, fx=0x0E, par=0x92)

def shimmer(b0, b1, v=13):
    """high glass-bell accents on a 3+3+2 figure for the last lap"""
    for b in range(b0, b1):
        tones = tones_of(PROG[b], 1)
        for k, (pos, idx) in enumerate(((0, 5), (6, 4), (12, 3))):
            n = tones[idx]
            T.put(b * BAR + pos * ROW16, SHIM, note=n, ins=I['bell'], vol=v - 2 * k, fx=8,
                  par=(218, 38, 180)[k])

def sus4(bar):
    """turn the first half of a B7 bar into B7sus4 so that it resolves mid-bar"""
    assert PROG[bar] == 'B7'
    r0, rm = bar * BAR, bar * BAR + BAR // 2
    ds = {N(x) for x in ('D#3', 'D#4', 'D#5', 'D#6')}
    for chan in (STAB, STAB2, SPARK, PAD1):
        for row in range(r0, rm):
            c = T.cells.get((row, chan))
            if not c:
                continue
            if c[0] in ds:
                c[0] += 1
            if chan in (STAB, STAB2) and c[3] == 0 and c[4] == 0x63:
                c[4] = 0x52                     # E F# A
    # resolve the suspended pad voice on beat three
    first = T.cells.get((r0, PAD1))
    vol = T.cells.get((rm, PAD1))
    res = N('D#4')
    if first and first[0]:
        T.put(rm, PAD1, note=res, ins=first[1] or None, fx=first[3] or None,
              par=first[4] or None, vol=(vol[2] - 0x10) / T.master if vol and vol[2] else
              (first[2] - 0x10) / T.master)
        pad_state.pop(PAD1, None)

def sidechain_bass():
    """duck the bass under every kick and let it swell back over three rows"""
    curve = (0.46, 0.80, 1.0)
    for (row, chan), c in sorted(T.cells.items()):
        if chan != BASS or not (c[0] and c[0] != NOTE_OFF) or not T.has_note(row, KICK):
            continue
        full = (c[2] - 0x10)
        after = T.cells.get((row + 1, BASS))
        if after and after[3] == 0x0E:          # a clipped 16th has no time to swell back
            T.put(row, BASS, vol=full * 0.72 / T.master)
            continue
        for j, k in enumerate(curve):
            nxt = T.cells.get((row + j, BASS))
            if j and nxt and (nxt[0] or nxt[3] == 0x0E):
                break
            T.put(row + j, BASS, vol=full * k / T.master)

def auto_pan(chan, bar, bars, p0, p1):
    """sweep a held sample across the stereo field with 8xx"""
    for i in range(bars * BAR):
        T.put(bar * BAR + i, chan, fx=0x08, par=int(round(p0 + (p1 - p0) * i / (bars * BAR - 1))))

arrange()
# a flourish to open the tune, and its mirror image as the floor drops away
cascade(0, ['C4', 'E4', 'G4', 'B4', 'C5', 'E5', 'G5', 'B5'], 20, 34, 40, 216)
cascade(40 * BAR, ['B6', 'G6', 'E6', 'C6', 'A5', 'G5', 'E5', 'C5', 'A4', 'G4', 'E4', 'C4'],
        28, 10, 216, 40)
for row in range(55 * BAR + 25, 56 * BAR):     # the solo's last note bends up into the drop
    T.put(row, LEAD, fx=0x01, par=0x02)
sidechain_bass()
auto_pan(FX2, 6, 2, 40, 216)
auto_pan(FX2, 46, 2, 216, 40)
auto_pan(FX2, 62, 2, 60, 196)
sus4(15)
shimmer(64, 72)
gate_pads(44, 48)
sus4(47)
hat_rolls([11, 19, 27, 35, 51, 59, 67])
for b, v in ((15, 34), (31, 30), (47, 32), (63, 32), (71, 34)):
    run_up(b, v=v)
octave_double(36, 40, ratio=0.24)
octave_double(64, 72)
echo_stabs()
close_loop()
fade_delay_tails()

def build_song():
    s = Song('License to Loop', CHANNELS, bpm=BPM, speed=SPEED)
    s.instruments = INS + [Instrument(g, []) for g in synth.GREETINGS]
    for p in range(BARS // 4):
        cells = {}
        for (row, chan), c in T.cells.items():
            if p * PATLEN <= row < (p + 1) * PATLEN:
                cells[(row - p * PATLEN, chan)] = c
        s.add_pattern(PATLEN, cells)
    s.order = list(range(len(s.patterns)))
    s.restart = 2
    return s

if __name__ == '__main__':
    import sys
    s = build_song()
    out = sys.argv[1] if len(sys.argv) > 1 else '/workspace/src/build.xm'
    s.save(out)
    print('wrote', out, len(T.cells), 'cells')
