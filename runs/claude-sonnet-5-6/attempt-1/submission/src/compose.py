"""Arrangement: writes tune.xm (20 channels, 64-row patterns, 138 BPM, speed 6, restart at order 2)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth
from xmwriter import Module, Instrument, Pattern, NOTE_OFF

BPM, SPEED = 138, 6
ROW_S = SPEED * 2.5 / BPM
CHANNELS = 20
(KICK, SNARE, HAT, FX, SWEEP, BASS, ARP, ARPE, LEAD, LEADE,
 HARM, STAB, PAD1, PAD2, PAD3, BELL, LEAD2, FX2, ARP2, ARPE2) = range(20)
ROWS_PAT, BAR = 64, 16

# ------------------------------------------------------------------ instruments
instruments = []
def add(name, sample):
    instruments.append(Instrument(name, sample))
    return len(instruments)

I_KICK   = add('kick  - swept sine',      synth.kick())
I_SNARE  = add('snare + clap',            synth.snare())
I_CHH    = add('closed hat',              synth.hat('closed hat', 0.016, 0.09, 64, 164))
I_OHH    = add('open hat',                synth.hat('open hat', 0.085, 0.32, 64, 90))
I_CRASH  = add('crash',                   synth.crash())
I_REV    = add('reverse cymbal (8 rows)', synth.reverse_cymbal(8 * ROW_S))
I_RISE   = add('riser (32 rows)',         synth.riser(32 * ROW_S))
I_IMP    = add('impact',                  synth.impact())
I_TOM    = add('tom',                     synth.tom())
I_BASS   = add('filter bass',             synth.bass())
I_BASSO  = add('filter bass open',        synth.bass('bass open', base=700.0, sweep=4200.0))
I_SNAREB = add('snare big (choruses)',    synth.snare(big=True))
I_LEADL  = add('lead low register',       synth.lead('lead lo', 22, 660.0, loop_cyc=192))
I_LEADM  = add('lead mid register',       synth.lead('lead mid', 16, 1050.0, loop_cyc=320))
I_LEADH  = add('lead high register',      synth.lead('lead hi', 11, 1480.0, loop_cyc=448))
I_CHPL   = add('pulse theme low',         synth.chiplead('pulse lo', 22, 660.0))
I_CHPM   = add('pulse theme mid',         synth.chiplead('pulse mid', 16, 1050.0, loop_cyc=384))
I_CHPH   = add('pulse theme high',        synth.chiplead('pulse hi', 11, 1480.0, loop_cyc=512))
I_PWML   = add('pwm solo low',            synth.pwm('pwm lo', 22, 660.0))
I_PWMM   = add('pwm solo mid',            synth.pwm('pwm mid', 16, 1050.0))
I_PWMH   = add('pwm solo high',           synth.pwm('pwm hi', 11, 1480.0, loop_cyc=512))
I_PLKL   = add('pluck low register',      synth.pluck('pluck lo', 24, 587.0, 0.5))
I_PLKH   = add('pluck high register',     synth.pluck('pluck hi', 13, 1047.0, 0.4))
I_CHIP   = add('chip 12.5% right',        synth.chip('chip R', 16, 0.125, pan=208))
I_CHIPL  = add('chip 12.5% left',         synth.chip('chip L', 16, 0.125, pan=52))
I_SOFT   = add('mellow square',           synth.mellow('mellow', 600.0))
I_PADL   = add('ensemble pad L',          synth.pad('pad L', 11, pan=14))
I_PADC   = add('ensemble pad C',          synth.pad('pad C', 23, pan=128))
I_PADR   = add('ensemble pad R',          synth.pad('pad R', 37, pan=242))
I_BELL   = add('fm bell',                 synth.bell(pan=96))
I_BLIP   = add('chirp',                   synth.blip(pan=190))
I_PLKD   = add('pluck muted',             synth.pluck('pluck dark', 14, 440.0, 0.5, cutoff=(520, 1500)))
I_PLKM   = add('pluck half open',         synth.pluck('pluck mid', 20, 440.0, 0.5, cutoff=(650, 2600)))
I_WIDEL  = add('lead double low',         synth.lead('lead lo wide', 22, 660.0, duty=0.4, loop_cyc=192,
                                                     phases=(2.6, 0.3, 5.2), finetune=8))
I_WIDEM  = add('lead double mid',         synth.lead('lead mid wide', 16, 1050.0, duty=0.4, loop_cyc=320,
                                                     phases=(2.6, 0.3, 5.2), finetune=8))
I_WIDEH  = add('lead double high',        synth.lead('lead hi wide', 11, 1480.0, duty=0.4, loop_cyc=448,
                                                     phases=(2.6, 0.3, 5.2), finetune=8))

# ------------------------------------------------------------------ timeline
SECTIONS = ['intro1', 'intro2', 'a1', 'a1b', 'a2', 'a2b', 'b1', 'b1b', 'b2', 'b2b',
            'brk1', 'brk2', 'a3', 'a3b', 'b3', 'b3b', 'turn']
TOTAL = len(SECTIONS) * ROWS_PAT
cells = {}

def start(name):
    return SECTIONS.index(name) * ROWS_PAT

MASTER = 1.0                                        # peaks stay about 1.3 dB under full scale

def put(row, ch, note=None, ins=None, vol=None, eff=None, par=None):
    if vol is not None:
        vol = vol * MASTER
    if not 0 <= row < TOTAL:
        return
    c = cells.setdefault((row, ch), [0, 0, 0, 0, 0])
    if note is not None: c[0] = note
    if ins is not None:  c[1] = ins
    if vol is not None:  c[2] = 0x10 + max(0, min(64, int(round(vol))))
    if eff is not None:  c[3] = eff
    if par is not None:  c[4] = par

NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def midi(s):
    n = NAMES[s[0]]
    i = 1
    if s[i] == '#': n += 1; i += 1
    elif s[i] == 'b': n -= 1; i += 1
    return 12 * (int(s[i:]) + 1) + n

def xm(m):
    return m - 11 if isinstance(m, int) else midi(m) - 11

def phrase(text):
    """'E5:3 -:2 /F#6:4' -> list of (note or None, rows, slide)."""
    out = []
    for tok in text.split():
        name, dur = tok.split(':')
        slide = name.startswith('/')
        if slide: name = name[1:]
        out.append((None if name == '-' else midi(name), int(dur), slide))
    return out

def bars(*texts):
    """One phrase string per bar; verifies every bar is exactly 16 rows."""
    out = []
    for k, t in enumerate(texts):
        p = phrase(t)
        assert sum(d for _, d, _ in p) == BAR, (k, t, sum(d for _, d, _ in p))
        out += p
    return out

# ------------------------------------------------------------------ harmony tables
# name: (bass midi, arp voicing, pad voicing, stab base, stab arpeggio xy)
def V(bass, arp, pad, stab, xy):
    return (midi(bass), [midi(x) for x in arp.split()], [midi(x) for x in pad.split()], midi(stab), xy)

CHORDS = {
    'Em7':   V('E2',  'E4 B4 D5 G5 B5',   'D4 G4 B4',   'G4', 0x47),
    'A7':    V('A1',  'E4 A4 C#5 G5 A5',  'C#4 E4 G4',  'G4', 0x26),
    'Cmaj7': V('C2',  'C4 G4 B4 E5 G5',   'E4 G4 B4',   'G4', 0x49),
    'B7':    V('B1',  'D#4 A4 B4 F#5 A5', 'D#4 F#4 A4', 'F#4', 0x39),
    'C':     V('C2',  'C4 G4 C5 E5 G5',   'E4 G4 C5',   'G4', 0x59),
    'D':     V('D2',  'D4 A4 D5 F#5 A5',  'D4 F#4 A4',  'F#4', 0x38),
    'Em':    V('E2',  'E4 B4 E5 G5 B5',   'E4 G4 B4',   'G4', 0x49),
    'E':     V('E2',  'E4 B4 E5 G#5 B5',  'E4 G#4 B4',  'G#4', 0x38),
    'Am7':   V('A1',  'E4 A4 C5 G5 A5',   'C4 E4 G4',   'G4', 0x25),
    'D7':    V('D2',  'F#4 A4 C5 F#5 A5', 'C4 F#4 A4',  'F#4', 0x36),
    'Bm7':   V('B1',  'D4 F#4 A4 D5 F#5', 'D4 F#4 A4',  'F#4', 0x38),
    'Gmaj7': V('G1',  'D4 G4 B4 F#5 G5',  'B3 D4 F#4',  'B4', 0x37),
    'E7':    V('E2',  'E4 G#4 B4 D5 G#5', 'D4 G#4 B4',  'G#4', 0x36),
    'Bsus':  V('B1',  'E4 A4 B4 F#5 A5',  'E4 F#4 A4',  'F#4', 0x3A),
    'Am9':   V('A1',  'E4 A4 B4 C5 E5',   'C4 E4 G4',   'E4', 0x37),
    'Dsus':  V('D2',  'D4 A4 D5 G5 A5',   'D4 G4 A4',   'G4', 0x27),
}

# chord charts: one entry per bar; 'X|Y' = half bar each
PROG = {
    'intro':  ['Em7', 'Em7', 'Cmaj7', 'Cmaj7', 'Am7', 'Am7', 'Bsus', 'B7'],
    'a':      ['Em7', 'A7', 'Cmaj7', 'B7', 'Em7', 'A7', 'C|D', 'Em'],
    'b1':     ['Cmaj7', 'D', 'Bm7', 'Em7', 'Am7', 'D7', 'Gmaj7', 'E7'],
    'b2':     ['Cmaj7', 'D', 'Bm7', 'Em7', 'Am7', 'Bsus|B7', 'Em', 'E7'],
    'brk':    ['Am9', 'Am9', 'Bm7', 'Bm7', 'Cmaj7', 'Cmaj7', 'Dsus', 'B7'],
    'b3':     ['Cmaj7', 'D', 'Bm7', 'Em7', 'Am7', 'Bsus|B7', 'C|D', 'E'],
    'turn':   ['C', 'D', 'Em', 'B7'],
}

def chord_at(prog, row_in_section):
    bar = prog[row_in_section // BAR]
    if '|' in bar:
        a, b = bar.split('|')
        bar = a if row_in_section % BAR < 8 else b
    return CHORDS[bar]

# ------------------------------------------------------------------ parts
def lead_ins(m):
    return I_LEADH if m >= 88 else I_LEADM if m >= 83 else I_LEADL

def pulse_ins(m):
    return I_CHPH if m >= 88 else I_CHPM if m >= 83 else I_CHPL

def pwm_ins(m):
    return I_PWMH if m >= 88 else I_PWMM if m >= 83 else I_PWML

def wide_ins(m):
    return I_WIDEH if m >= 88 else I_WIDEM if m >= 83 else I_WIDEL

def melody(row, notes, ch=LEAD, vol=36, pan=128, echo_ch=LEADE, echo_vol=0.34, delay=3,
           vib=True, ins=None, pans=(36, 220)):
    r = row
    k = 0
    for m, dur, slide in notes:
        which = None if m is None else lead_ins(m) if ins is None else ins(m) if callable(ins) else ins
        lv = vol
        if dur == 1:                            # accent the runs so the 16ths keep their pulse
            lv = vol * (1.12 if r % 4 == 0 else 0.94 if r % 2 == 0 else 0.82)
        for (c, off, v, pn) in ((ch, 0, lv, pan), (echo_ch, delay, lv * echo_vol, pans[k % 2])):
            if c is None:
                continue
            if m is None:
                put(r + off, c, note=NOTE_OFF)
            elif slide:
                put(r + off, c, note=xm(m), vol=v, eff=3, par=0x10)
                for i in range(1, dur):
                    if vib and i >= 3: put(r + off + i, c, eff=4, par=0x83)
            else:
                put(r + off, c, note=xm(m), ins=which, vol=v)
                if pn != 128 or c != ch:
                    put(r + off, c, eff=8, par=pn)
                if vib and dur >= 4:
                    for i in range(2 if dur < 6 else 3, dur):
                        put(r + off + i, c, eff=4, par=0x83 if dur >= 6 else 0x82)
        if m is not None: k += 1
        r += dur
    return r

def wide_melody(row, notes, vol, pan=(78, 178)):
    melody(row, notes, vol=vol, pan=pan[0])
    r = row
    for m, dur, slide in notes:
        if m is None:
            put(r, LEAD2, note=NOTE_OFF)
        elif slide:
            put(r, LEAD2, note=xm(m), vol=vol, eff=3, par=0x10)
            for i in range(3, dur):
                put(r + i, LEAD2, eff=4, par=0x83)
        else:
            put(r, LEAD2, note=xm(m), ins=wide_ins(m), vol=vol, eff=8, par=pan[1])
            if dur >= 4:
                for i in range(2 if dur < 6 else 3, dur):
                    put(r + i, LEAD2, eff=4, par=0x83)
        r += dur

def bell_line(row, notes, vol=28):
    r = row
    for m, dur, _ in notes:
        if m is not None:
            put(r, BELL, note=xm(m), ins=I_BELL, vol=vol)
            put(r + 3, HARM, note=xm(m), ins=I_BELL, vol=vol * 0.36, eff=8, par=214)
            put(r + 6, LEADE, note=xm(m), ins=I_BELL, vol=vol * 0.16, eff=8, par=34)
        r += dur

ARP_SHAPES = {
    'roll':   [0, 1, 2, 3, 4, 3, 2, 1],
    'skip':   [0, 2, 1, 3, 2, 4, 3, 1],
    'drive':  [0, 2, 4, 2, 1, 3, 4, 3],
}

def arp(row, prog, nbars, shape, vol, octave=0, echo=0.42, accent=True, ramp=None,
        pan=56, epan=206, rows=None, tone=None, ring=False, pump=False, main=None, mainecho=None):
    """tone: optional list of one colour per bar ('d'ark, 'm'id, 'b'right) - a filter opening."""
    pat = ARP_SHAPES[shape]
    n = nbars * BAR
    for i in range(n):
        if rows is not None and (i % BAR) not in rows:
            continue
        ch = chord_at(prog, i)
        m = ch[1][pat[i % len(pat)]] + 12 * octave
        v = vol * (1.0 if not accent else (1.15 if i % 4 == 0 else (0.9 if i % 2 == 0 else 0.72)))
        if pump: v = vol * (0.55, 0.85, 1.15, 0.95)[i % 4]      # duck with the kick
        if ramp: v *= ramp[0] + (ramp[1] - ramp[0]) * i / n
        ins = I_PLKH if m >= 81 else I_PLKL
        colour = tone[i // BAR] if tone else 'b'
        if colour == 'd': ins, v = I_PLKD, v * 1.2
        elif colour == 'm': ins, v = I_PLKM, v * 1.08
        a, b = (ARP, ARPE) if not (ring and i % 2) else (ARP2, ARPE2)
        if main is not None: a, b = main, mainecho
        put(row + i, a, note=xm(m), ins=ins, vol=v, eff=8, par=pan + (40 if ring and i % 2 else 0))
        if echo:
            er = row + i + 3
            if er >= TOTAL:                 # the echo of the last notes rings on after the restart
                er += start('a1') - TOTAL
            put(er, b, note=xm(m), ins=ins, vol=v * echo, eff=8,
                par=epan - (40 if ring and i % 2 else 0))

def stabs(row, prog, nbars, vol, hits=(2, 6, 11, 14), octave=0, length=1):
    for b in range(nbars):
        for k, h in enumerate(hits):
            i = b * BAR + h
            _, _, _, base, xy = chord_at(prog, i)
            put(row + i, STAB, note=xm(base + 12 * octave), ins=I_CHIPL if k % 2 else I_CHIP,
                vol=vol, eff=0, par=xy)
            for j in range(1, length):
                put(row + i + j, STAB, vol=vol * (1 - 0.4 * j / length), eff=0, par=xy)
            put(row + i + length, STAB, note=NOTE_OFF)

def shimmer(row, prog, nbars, vol_from, vol_to, octave=1):
    """a held 0xy chip arpeggio that swells across the section - tension before an entry."""
    n = nbars * BAR
    for i in range(n):
        _, _, _, base, xy = chord_at(prog, i)
        v = vol_from + (vol_to - vol_from) * i / (n - 1)
        v *= 1.0 if i % 2 == 0 else 0.55            # rhythmic flutter
        if i % BAR == 0:
            put(row + i, STAB, note=xm(base + 12 * octave), ins=I_CHIPL if (i // BAR) % 2 else I_CHIP,
                vol=v, eff=0, par=xy)
        else:
            put(row + i, STAB, vol=v, eff=0, par=xy)
    put(row + n, STAB, note=NOTE_OFF)

# bass figures: (row, semitones above root, length, volume scale)
BASS_FUNK = [(0, 0, 3, 1.0), (3, 0, 2, .8), (6, 12, 2, .85), (8, 0, 2, .95),
             (10, 7, 1, .8), (11, 12, 2, .85), (14, 10, 2, .8)]
BASS_FUNK2 = [(0, 0, 3, 1.0), (3, 0, 1, .8), (4, 12, 1, .6), (6, 12, 2, .85), (8, 0, 2, .95),
              (10, 0, 1, .7), (11, 7, 2, .85), (13, 10, 1, .75), (14, 12, 2, .85)]
BASS_DRIVE = [(0, 0, 2, .85), (2, 12, 2, 1.0), (4, 0, 2, .85), (6, 12, 2, 1.0),
              (8, 0, 2, .85), (10, 12, 1, 1.0), (11, 12, 1, .7), (12, 0, 2, .85), (14, 12, 2, 1.0)]

def bassline(row, prog, nbars, figure, vol=27, figure_alt=None, ins=None):
    ins = ins or I_BASS
    for b in range(nbars):
        fig = figure_alt if (figure_alt and b % 2) else figure
        for (s, semi, ln, sc) in fig:
            i = b * BAR + s
            ch = chord_at(prog, i)
            root = ch[0]
            if semi == 10 and ch in (CHORDS['Cmaj7'], CHORDS['C'], CHORDS['Gmaj7']):
                semi = 7
            put(row + i, BASS, note=xm(root + semi), ins=ins, vol=vol * sc)
            if (row + i + ln, BASS) not in cells:
                put(row + i + ln, BASS, note=NOTE_OFF)

GATE = (1.0, .9, 0, .7, 0, 1.0, 0, .75, 1.0, 0, .7, 0, 1.0, 0, .85, .5)

def pads(row, prog, nbars, vol, pump=False, swell=None, gate=None):
    last = None
    for i in range(nbars * BAR):
        ch = chord_at(prog, i)
        v = vol
        if swell: v *= swell[0] + (swell[1] - swell[0]) * i / (nbars * BAR - 1)
        if pump: v *= (0.22, 0.62, 0.86, 1.0)[i % 4]
        if gate: v *= gate[i % 16]
        for c, (m, ins) in enumerate(zip(ch[2], (I_PADL, I_PADC, I_PADR))):
            if ch is not last:
                put(row + i, PAD1 + c, note=xm(m), ins=ins, vol=v)
            elif pump or swell or gate:
                put(row + i, PAD1 + c, vol=v)
        last = ch

def pads_off(row):
    for c in (PAD1, PAD2, PAD3):
        put(row, c, note=NOTE_OFF)

SCALE = {7, 9, 11, 0, 2, 4, 6}                  # G major / E minor pitch classes
def approaches(row, prog, nbars, vol=21, ins=None):
    ins = ins or I_BASS
    """walk into the next chord: a scale step below its root on the last 16th of the bar."""
    for b in range(nbars - 1):
        nxt = chord_at(prog, (b + 1) * BAR)[0]
        step = 2 if (nxt - 2) % 12 in SCALE else 1
        if chord_at(prog, b * BAR + 15) is CHORDS['B7'] and nxt % 12 == 4:
            step = 1                            # D# leading tone into E, never D natural
        put(row + b * BAR + 15, BASS, note=xm(nxt - step), ins=ins, vol=vol)

def sweep_up(row, notes, vol=17):
    """harp run over the last four rows of a bar, two notes per row (second one delayed)."""
    base = row + 12
    for i, n in enumerate(notes.split()):
        ch = ARP if i % 2 == 0 else ARP2
        v = vol * (0.7 + 0.3 * i / 7)
        ins = I_PLKH if midi(n) >= 81 else I_PLKL
        put(base + i // 2, ch, note=xm(n), ins=ins, vol=v,
            eff=8 if i % 2 == 0 else 0xE, par=(60 + i * 20) if i % 2 == 0 else 0xD3)

# drum bar builders -------------------------------------------------------------
def swing(row):
    """delay the off-beat 16th hats by one tick - a light shuffle against the straight melody."""
    for i in range(1, 16, 2):
        c = cells.get((row + i, HAT))
        if c and c[0] and not c[3]:
            c[3], c[4] = 0xE, 0xD1

def kick(row, hits, vol=50):
    for h in hits:
        put(row + h, KICK, note=xm('C4'), ins=I_KICK, vol=vol)

def snare(row, hits, vol=40, ins=None):
    for h in hits:
        put(row + h, SNARE, note=xm('C4'), ins=ins or I_SNARE, vol=vol * 1.15)

def hats(row, style, vol=1.0):
    if style == '8th':
        for i in range(0, 16, 2):
            put(row + i, HAT, note=xm('C4'), ins=I_CHH, vol=(30 if i % 4 == 2 else 20) * vol)
    elif style == '16th':
        for i in range(16):
            put(row + i, HAT, note=xm('C4'), ins=I_CHH, vol=(22, 11, 30, 13)[i % 4] * vol)
    elif style == 'house':
        for i in range(16):
            if i % 4 == 2:
                put(row + i, HAT, note=xm('C4'), ins=I_OHH, vol=28 * vol)
            else:
                put(row + i, HAT, note=xm('C4'), ins=I_CHH, vol=(17, 13, 0, 15)[i % 4] * vol)

def funk_bar(row, variant=0, hat='8th', vol=1.0):
    kick(row, (0, 7, 10) if variant == 0 else (0, 3, 10, 11), 50 * vol)
    snare(row, (4, 12), 40 * vol)
    if variant == 1:
        snare(row, (15,), 14 * vol)
    else:
        snare(row, (9,), 10 * vol)
    hats(row, hat, vol)
    swing(row)

def house_bar(row, vol=1.0, ghost=False, big=False):
    kick(row, (0, 4, 8, 12), 52 * vol)
    snare(row, (4, 12), 40 * vol, ins=I_SNAREB if big else None)
    if ghost:
        snare(row, (15,), 13 * vol)
    hats(row, 'house', vol)
    swing(row)

def crash(row, vol=30):
    put(row, FX, note=xm('C4'), ins=I_CRASH, vol=vol)

def reverse_into(row, vol=28):
    put(row - 8, SWEEP, note=xm('C4'), ins=I_REV, vol=vol)

def fill(row, kind):
    """Fill on the last four rows of a bar starting at `row` (bar start)."""
    base = row + 12
    for c in (KICK, SNARE, HAT):
        for i in range(12, 16):
            cells.pop((row + i, c), None)
    if kind == 'snare':
        for i, v in enumerate((24, 30, 35, 42)):
            put(base + i, SNARE, note=xm('C4'), ins=I_SNARE, vol=v)
        put(base, KICK, note=xm('C4'), ins=I_KICK, vol=48)
    elif kind == 'toms':
        for i, (n, v, pn) in enumerate((('G4', 28, 70), ('E4', 30, 108), ('C4', 32, 150), ('A3', 35, 192))):
            put(base + i, SNARE, note=xm(n), ins=I_TOM, vol=v, eff=8, par=pn)
        put(base, KICK, note=xm('C4'), ins=I_KICK, vol=48)
    elif kind == 'small':
        kick(row, (14,), 46)
        snare(row, (12,), 40)
        snare(row, (14,), 24)
        snare(row, (15,), 30)

# ================================================================== arrangement
def intro():
    p = PROG['intro']
    s = start('intro1')
    put(s, FX, note=xm('C4'), ins=I_BLIP, vol=30)
    put(s, SWEEP, note=xm('C4'), ins=I_IMP, vol=24)
    arp(s, p, 4, 'roll', 38, ramp=(0.75, 1.0), echo=0.5, tone='ddmm', ring=True)
    pads(s, p[:4], 4, 22, swell=(0.3, 1.0))
    put(s + 48, HARM, note=xm('B5'), ins=I_BELL, vol=14, eff=8, par=196)
    put(s + 56, HARM, note=xm('D6'), ins=I_BELL, vol=12, eff=8, par=60)
    reverse_into(s + 64, 20)
    s2 = start('intro2')
    p2 = p[4:]
    crash(s2, 18)
    arp(s2, p2, 4, 'roll', 23, echo=0.48, tone='mbbb', ring=True)
    for i, n, v in ((0, 'E6', 22), (16, 'C6', 20), (22, 'E6', 16), (32, 'E6', 22), (48, 'D#6', 22), (54, 'F#6', 18)):
        put(s2 + i, BELL, note=xm(n), ins=I_BELL, vol=v)
        put(s2 + i + 3, HARM, note=xm(n), ins=I_BELL, vol=v * 0.4, eff=8, par=214)
    pads(s2, p2, 4, 14)
    for b in range(4):
        r = s2 + b * BAR
        kick(r, (0, 4, 8, 12), 44 + b * 2)
        hats(r, '8th', 0.55 + 0.15 * b)
    bassline(s2 + 32, p2[2:], 2, BASS_DRIVE, 34)
    for i in (0, 16):
        put(s2 + i, BASS, note=xm('A1'), ins=I_BASS, vol=22)
    put(s2 + 30, BASS, note=NOTE_OFF)
    snare(s2 + 32, (4, 12), 30)
    for k, (i, v) in enumerate(zip(range(48, 60), (10, 11, 13, 14, 16, 18, 20, 23, 26, 29, 33, 37))):
        if i % 2 == 0 or i >= 56:
            put(s2 + i, SNARE, note=xm('C4'), ins=I_SNARE, vol=v)
    put(s2 + 60, SNARE, note=xm('C4'), ins=I_SNARE, vol=40, eff=0xE, par=0x93)
    put(s2 + 62, SNARE, note=xm('C4'), ins=I_SNARE, vol=44, eff=0xE, par=0x92)
    for i in range(60, 64):
        cells.pop((s2 + i, KICK), None)
        cells.pop((s2 + i, HAT), None)
    reverse_into(s2 + 64, 30)
    pads_off(s2 + 62)
    shimmer(s2 + 32, p2[2:], 2, 4, 19)

A_MEL = bars(
    'E5:3 G5:3 B5:4 A5:2 G5:2 A5:2',
    'C#6:3 B5:3 A5:4 -:2 E5:2 G5:2',
    'G5:3 E5:3 G5:4 B5:2 C6:2 B5:2',
    'F#5:6 D#5:2 F#5:2 A5:2 B5:4',
    'E5:3 G5:3 B5:4 D6:2 B5:2 D6:2',
    'E6:3 C#6:3 A5:4 -:2 A5:2 B5:2',
    'C6:3 G5:3 E5:2 D6:3 A5:3 F#5:2')
A_END1 = bars('E6:6 -:2 B4:2 D5:2 F#5:2 D5:2')
A_END2 = bars('E6:6 -:2 G5:2 A5:2 B5:2 D6:2')

A2_VAR = bars(                                   # second statement: bars 5-7 pick up ornaments
    'E5:3 G5:3 B5:2 C#6:1 D6:1 E6:2 D6:2 B5:2',
    'E6:3 C#6:3 A5:2 B5:1 C#6:1 -:2 A5:2 B5:2',
    'C6:3 G5:3 E5:1 G5:1 D6:3 A5:3 F#5:1 A5:1')
A2_HARM = bars(
    'B4:3 E5:3 G5:2 A5:1 B5:1 C#6:2 B5:2 G5:2',
    'C#6:3 A5:3 E5:2 G5:1 A5:1 -:2 E5:2 G5:2',
    'G5:3 E5:3 C5:1 E5:1 F#5:3 F#5:3 D5:1 F#5:1',
    'B5:6 -:10')

A_COUNTER = bars(
    'B4:8 D5:8', 'C#5:8 E5:8', 'E5:8 B4:8', 'D#5:8 F#5:4 A4:4',
    'B4:8 D5:8', 'C#5:8 E5:8', 'E5:8 F#5:8', 'G5:12 -:4')

SOLO = bars(
    'E5:1 G5:1 A5:1 B5:1 G5:1 A5:1 B5:1 D6:1 A5:1 B5:1 D6:1 E6:1 D6:1 B5:1 A5:1 G5:1',
    'A5:1 C#6:1 E6:1 C#6:1 A5:1 G5:1 E5:1 G5:1 A5:2 C#6:2 E6:4',
    'G6:1 E6:1 D6:1 B5:1 E6:1 D6:1 B5:1 G5:1 D6:1 B5:1 G5:1 E5:1 G5:1 B5:1 D6:1 E6:1',
    'D#6:4 /F#6:4 B5:1 D#6:1 F#6:1 D#6:1 B5:1 A5:1 F#5:1 D#5:1',
    'E5:2 B5:2 G5:1 B5:1 E6:1 B5:1 D6:1 B5:1 G5:1 B5:1 E6:2 /G6:2',
    'F#6:1 E6:1 C#6:1 A5:1 E6:1 C#6:1 A5:1 G5:1 C#6:1 A5:1 G5:1 E5:1 A5:2 B5:2',
    'C6:1 E6:1 G6:1 E6:1 C6:1 G5:1 C6:1 E6:1 D6:1 F#6:1 D6:1 A5:1 F#5:1 A5:1 D6:1 F#6:1',
    'G6:8 -:2 D6:2 B5:2 D6:2')

SOLO_HARM = bars(
    '-:16', '-:16', '-:16', '-:16', '-:16', '-:16',
    'A5:1 C6:1 E6:1 C6:1 A5:1 E5:1 A5:1 C6:1 A5:1 D6:1 A5:1 F#5:1 D5:1 F#5:1 A5:1 D6:1',
    'E6:8 -:2 B5:2 G5:2 B5:2')

def bar_index(part, bar):
    """index of the first event of `bar` inside a phrase list."""
    rows = 0
    for i, (_, d, _) in enumerate(part):
        if rows == bar * BAR:
            return i
        rows += d

def verse(first, stage):
    """stage 1 = plain theme, 2 = with counter line then thirds, 3 = the solo."""
    p = PROG['a']
    s = start(first)
    crash(s, 30 if stage != 2 else 22)
    for b in range(8):
        r = s + b * BAR
        if stage == 3 and b >= 6:           # the solo ends with a four-on-the-floor run-up
            house_bar(r, ghost=b == 6)
        else:
            funk_bar(r, variant=1 if b % 2 else 0, hat='8th' if stage == 1 else '16th')
        if stage >= 2 and b % 2 == 1:
            put(r + 14, HAT, note=xm('C4'), ins=I_OHH, vol=24)
        if b % 4 == 1:
            put(r + 15, HAT, note=xm('C4'), ins=I_CHH, vol=18, eff=0xE, par=0x93)
    fill(s + 3 * BAR, 'small')
    fill(s + 7 * BAR, {1: 'snare', 2: 'toms', 3: 'toms'}[stage])
    bassline(s, p, 8, BASS_FUNK, 27, figure_alt=BASS_FUNK2 if stage >= 2 else None)
    if stage < 3:
        theme = A_MEL if stage == 1 else A_MEL[:bar_index(A_MEL, 4)] + A2_VAR
        melody(s, theme + (A_END2 if stage == 2 else A_END1), vol=33, ins=pulse_ins)
        for i in range(2, 6):               # the last long E breaks into a chip minor chord
            put(s + 7 * BAR + i, LEAD, eff=0, par=0x37)
            put(s + 7 * BAR + i + 3, LEADE, eff=0, par=0x37)
        if stage == 1:                      # first statement stays lean; the arpeggio opens up
            arp(s, p[:4], 4, 'roll', 14, echo=0.4, tone='mmmm')
            arp(s + 64, p[4:], 4, 'roll', 18, echo=0.4, ramp=(0.8, 1.05))
            pads(s, p, 8, 6)
        else:
            arp(s, p, 8, 'skip', 16, echo=0.4)
        stabs(s, p, 8, 20)
    if stage == 2:
        melody(s, A_COUNTER[:bar_index(A_COUNTER, 4)], ch=HARM, vol=9, pan=204, echo_ch=None, ins=I_SOFT)
        melody(s + 64, A2_HARM, ch=HARM, vol=16, pan=200, echo_ch=None, ins=pulse_ins)
        pads(s, p, 8, 7)
    if stage == 3:
        melody(s, SOLO, vol=27, echo_vol=0.26, ins=pwm_ins)
        melody(s, SOLO_HARM, ch=HARM, vol=20, pan=200, echo_ch=None)
        stabs(s, p, 8, 20, hits=(2, 6, 10, 14))
        arp(s + 96, ['C|D', 'Em'], 2, 'roll', 11, echo=0.35)
        pads(s, p, 8, 13)
    pads_off(s + 127)

B_MEL = bars(
    'E6:6 D6:2 B5:4 G5:2 A5:2',
    'A5:6 F#5:2 A5:2 B5:2 D6:4',
    'D6:3 E6:3 D6:2 B5:4 F#5:4')
B1_REST = bars(
    'G5:8 -:2 E5:2 F#5:2 G5:2',
    'C6:3 B5:3 A5:2 E5:3 A5:3 C6:2',
    'D6:3 C6:3 A5:2 F#5:3 A5:3 D6:2',
    'B5:6 A5:2 B5:2 D6:2 /F#6:4',
    'E6:8 G#5:2 B5:2 D6:2 E6:2')
B2_REST = bars(
    'G5:8 -:2 B5:2 D6:2 E6:2',
    'C6:3 E6:3 C6:2 A5:3 C6:3 E6:2',
    'E6:6 /F#6:2 D#6:4 B5:4',
    'E6:12 -:4',
    '-:8 G#5:2 B5:2 D6:2 E6:2')
B3_REST = bars(                                  # deceptive lift: C - D - E major
    'G5:8 -:2 B5:2 D6:2 E6:2',
    'C6:3 E6:3 C6:2 A5:3 C6:3 E6:2',
    'E6:6 /F#6:2 D#6:4 B5:4',
    'E6:3 G6:3 E6:2 F#6:3 A6:3 F#6:2',
    '/G#6:12 -:4')

B_HARM = bars(
    'C6:6 B5:2 G5:4 E5:2 F#5:2',
    'F#5:6 D5:2 F#5:2 G5:2 A5:4',
    'B5:3 B5:3 B5:2 F#5:4 D5:4',
    'E5:8 -:2 G5:2 B5:2 B5:2',
    'A5:3 C6:3 A5:2 E5:3 A5:3 C6:2',
    'B5:6 A5:2 F#5:4 D#5:4',
    'C6:3 E6:3 C6:2 D6:3 F#6:3 D6:2',
    'E6:12 -:4')

B_COUNTER = bars(
    'G4:8 B4:8', 'A4:8 F#4:8', 'F#4:8 A4:8', 'B4:12 -:4',
    'C5:8 E5:8', 'E5:8 D#5:8', 'E5:16', '-:16')

def chorus(first, stage):
    """stage 1 = first chorus, 2 = second (stabs + counter), 3 = final (harmonised)."""
    p = PROG['b%d' % stage]
    s = start(first)
    crash(s, 34)
    put(s, SWEEP, note=xm('C4'), ins=I_IMP, vol=34)
    for b in range(8):
        r = s + b * BAR
        house_bar(r, ghost=bool(b % 2), big=True)
        if b == 4: crash(r, 20)
        if stage == 3 and b == 7: crash(r, 28)
    fill(s + 3 * BAR, 'small')
    fill(s + 7 * BAR, 'toms' if stage != 2 else 'snare')
    bassline(s, p, 8, BASS_DRIVE, 29, ins=I_BASSO)
    approaches(s, p, 8, ins=I_BASSO)
    tail = {1: B1_REST, 2: B2_REST, 3: B3_REST}[stage]
    wide_melody(s, B_MEL + tail, vol=29)
    pads(s, p, 8, 15, pump=True)
    arp(s, p, 8, 'drive', 17 if stage == 1 else 16, echo=0.4, pump=True)
    if stage == 3:                          # an octave of glitter on top of the last chorus
        arp(s, p, 8, 'skip', 8, octave=1, echo=0.0, pump=True, pan=208, main=ARP2, mainecho=ARPE2)
    if stage >= 2:
        stabs(s, p, 8, 17, hits=(2, 6, 10, 14), octave=0)
    if stage == 2:
        melody(s, B_COUNTER, ch=HARM, vol=9, pan=204, echo_ch=None, ins=I_SOFT)
    if stage == 3:
        melody(s, B_HARM, ch=HARM, vol=17, pan=128, echo_ch=None)
        r = s
        for m, dur, _ in B_MEL + tail:
            if m is not None and (r - s) % BAR == 0:
                put(r, BELL, note=xm(m), ins=I_BELL, vol=15)
                put(r + 6, BELL, note=xm(m), ins=I_BELL, vol=6, eff=8, par=204)
            r += dur
    pads_off(s + 127)

BELL_MEL = bars(
    'E6:4 B5:2 C6:6 A5:4',
    '-:4 B5:2 C6:2 E6:4 B5:4',
    'D6:4 A5:2 B5:6 F#5:4',
    '-:4 A5:2 B5:2 D6:4 A5:4',
    'G6:4 E6:2 D6:6 B5:4',
    '-:4 B5:2 D6:2 E6:4 G6:4',
    'A6:6 G6:6 D6:4',
    'F#6:8 D#6:4 B5:4')

def breakdown():
    p = PROG['brk']
    s = start('brk1')
    crash(s, 26)
    put(s, SWEEP, note=xm('C4'), ins=I_IMP, vol=40)
    pads(s, p[:4], 4, 17)
    pads(s + 64, p[4:7], 3, 20, gate=GATE, swell=(0.8, 1.15))     # trance gate into the build
    pads(s + 112, p[7:], 1, 18, swell=(0.85, 1.2))
    bell_line(s, BELL_MEL)
    arp(s, p[:4], 4, 'roll', 15, echo=0.5, accent=False, tone='ddmm', ring=True)
    arp(s + 64, p[4:], 4, 'skip', 17, echo=0.45, ramp=(0.7, 1.15), tone='mmbb', ring=True)
    for b in range(6):                                  # long bass notes
        put(s + b * BAR, BASS, note=xm(CHORDS[p[b]][0]), ins=I_BASS, vol=23)
        put(s + b * BAR + 14, BASS, note=NOTE_OFF)
    for b in (4, 5):
        hats(s + b * BAR, '8th', 0.6)
        kick(s + b * BAR, (0, 10), 36)
    r = s + 6 * BAR                                     # build, bar 7
    kick(r, (0, 4, 8, 12), 44)
    for i, v in zip(range(0, 16, 2), (12, 14, 16, 18, 20, 23, 26, 29)):
        put(r + i, SNARE, note=xm('C4'), ins=I_SNARE, vol=v)
    hats(r, '16th', 0.7)
    bassline(r, p[6:7], 1, BASS_DRIVE, 23)
    r = s + 7 * BAR                                     # build, bar 8
    kick(r, (0, 4, 8), 48)
    for i in range(0, 8):
        put(r + i, SNARE, note=xm('C4'), ins=I_SNARE, vol=20 + i * 2)
    put(r + 8, SNARE, note=xm('C4'), ins=I_SNARE, vol=36, eff=0xE, par=0x93)
    put(r + 9, SNARE, note=xm('C4'), ins=I_SNARE, vol=38, eff=0xE, par=0x93)
    put(r + 10, SNARE, note=xm('C4'), ins=I_SNARE, vol=40, eff=0xE, par=0x92)
    put(r + 11, SNARE, note=xm('C4'), ins=I_SNARE, vol=44, eff=0xE, par=0x92)
    bassline(r, p[7:8], 1, [(0, 0, 2, .9), (2, 0, 2, .9), (4, 0, 2, .95), (6, 0, 2, .95),
                            (8, 0, 1, 1.0), (9, 0, 1, 1.0), (10, 12, 1, 1.0), (11, 12, 1, 1.0)], 25)
    put(s + 96, FX2, note=xm('C4'), ins=I_RISE, vol=26)
    shimmer(s + 96, p[6:], 2, 4, 20)
    for c in (BASS, PAD1, PAD2, PAD3, STAB):
        put(s + 127 - 3, c, note=NOTE_OFF)
    put(s + 124, FX, note=xm('C4'), ins=I_BLIP, vol=24)

def turnaround():
    p = PROG['turn']
    s = start('turn')
    crash(s, 30)
    for b in range(4):
        r = s + b * BAR
        if b < 3:
            house_bar(r, ghost=b == 2, big=True)
        else:
            kick(r, (0, 4, 8), 52)
            snare(r, (4,), 40)
            hats(r, 'house')
    r = s + 3 * BAR
    for i in range(8, 16):
        for c in (KICK, SNARE, HAT):
            cells.pop((r + i, c), None)
    put(r + 8, KICK, note=xm('C4'), ins=I_KICK, vol=52)
    for i, v in zip(range(8, 12), (24, 28, 32, 36)):
        put(r + i, SNARE, note=xm('C4'), ins=I_SNARE, vol=v)
    for i, (n, v, pn) in enumerate((('G4', 28, 70), ('E4', 31, 108), ('C4', 33, 150), ('A3', 36, 192))):
        put(r + 12 + i, SNARE, note=xm(n), ins=I_TOM, vol=v, eff=8, par=pn)
    bassline(s, p, 4, BASS_DRIVE, 29, ins=I_BASSO)
    approaches(s, p, 4, ins=I_BASSO)
    melody(s, bars(
        'G5:3 E5:3 C5:2 G5:3 E5:3 C5:2',
        'A5:3 F#5:3 D5:2 A5:3 F#5:3 D5:2',
        'B5:3 G5:3 E5:2 B5:3 G5:3 E5:2',
        'F#5:2 A5:2 B5:2 D#6:2 F#6:4 -:4'), vol=36)
    pads(s, p, 4, 14, pump=True)
    arp(s, p, 4, 'drive', 17, echo=0.4)
    stabs(s, p, 4, 18, hits=(2, 6, 10, 14))
    reverse_into(s + 64, 30)
    pads_off(s + 60)

intro()
verse('a1', 1)
verse('a2', 2)
reverse_into(start('b1'), 30)
put(start('b1') - 32, FX2, note=xm('C4'), ins=I_RISE, vol=18)
chorus('b1', 1)
chorus('b2', 2)
breakdown()
reverse_into(start('a3'), 24)
verse('a3', 3)
reverse_into(start('b3'), 30)
put(start('b3') - 32, FX2, note=xm('C4'), ins=I_RISE, vol=14)
chorus('b3', 3)
turnaround()

# bell cascade over the E major arrival
for i, (n, v) in enumerate((('E5', 15), ('G#5', 16), ('B5', 17), ('E6', 18))):
    put(start('b3') + 7 * BAR + 4 + 2 * i, BELL, note=xm(n), ins=I_BELL, vol=v, eff=8, par=50 + 52 * i)

# harp runs that hand over to the big entries
sweep_up(start('b1') - BAR, 'E4 G4 B4 D5 E5 G5 B5 D6')
sweep_up(start('a3') - BAR, 'D#4 F#4 A4 B4 D#5 F#5 A5 B5', vol=16)
sweep_up(start('b3') - BAR, 'E4 G4 B4 D5 E5 G5 B5 D6')

# the theme lands with weight, both out of the intro and every time the loop comes round
put(start('a1'), SWEEP, note=xm('C4'), ins=I_IMP, vol=28)
put(start('a3'), SWEEP, note=xm('C4'), ins=I_IMP, vol=30)        # ...and so does the solo

# the bass holds its breath for the last beat before each big entry (and before the restart)
for e in (start('a1'), start('b1'), start('a3'), start('b3'), TOTAL):
    put(e - 4, BASS, note=NOTE_OFF)
    for i in range(e - 3, e):
        cells.pop((i, BASS), None)

# the intro's left-over ringing echo must not fire again when the loop returns here
for i in range(3):
    cells.pop((start('a1') + i, ARPE2), None)

# ------------------------------------------------------------- loop hygiene
# Whatever is still sounding at a section seam is released where the next part expects silence.
RESTART_ORDER = SECTIONS.index('a1')
def release_if_free(row, chans):
    for c in chans:
        cell = cells.get((row, c))
        if cell is None or cell[0] == 0:
            put(row, c, note=NOTE_OFF)

release_if_free(start('a1'), (LEAD, LEADE, LEAD2, HARM, STAB, PAD1, PAD2, PAD3, BASS))
release_if_free(start('brk1'), (LEAD, LEAD2))
put(start('brk1') + 4, LEADE, note=NOTE_OFF)
release_if_free(start('a3'), (LEAD2,))
for name in ('a2', 'b1', 'b2', 'brk1', 'a3', 'b3', 'turn'):
    release_if_free(start(name), (HARM, STAB, PAD1, PAD2, PAD3))

# A key-off only holds if nothing sets the volume again: without envelopes a later
# volume-column value (or an instrument number, which reloads the default volume)
# would un-mute the still-running loop.
def seal_note_offs():
    for ch in range(CHANNELS):
        off = False
        for r in range(TOTAL):
            c = cells.get((r, ch))
            if not c:
                continue
            if c[0] == NOTE_OFF:
                off, c[1], c[2] = True, 0, 0
            elif c[0]:
                off = False
            elif off:
                c[2] = 0

seal_note_offs()

def build(path):
    m = Module('neon serial', CHANNELS, BPM, SPEED, restart=RESTART_ORDER)
    m.instruments = instruments
    for i in range(len(SECTIONS)):
        pat = Pattern(ROWS_PAT, CHANNELS)
        for (row, ch), c in cells.items():
            if i * ROWS_PAT <= row < (i + 1) * ROWS_PAT:
                pat.cells[(row - i * ROWS_PAT, ch)] = c
        m.patterns.append(pat)
        m.order.append(i)
    m.write(path)
    return m

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/workspace/submission/tune.xm'
    build(out)
    dur = TOTAL * ROW_S
    print('rows', TOTAL, 'duration %.1fs' % dur, 'cells', len(cells), 'bytes', os.path.getsize(out))
