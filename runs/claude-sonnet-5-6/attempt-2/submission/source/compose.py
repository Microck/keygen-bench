"""'crack of dawn' - an original keygen tune (XM, 18 channels, 140 BPM, speed 6).

Every sample is synthesized in synth.py; this script writes the patterns on a global
16th-note timeline (so echoes and fills can cross pattern borders) and then slices it into
64-row patterns.  Written in A minor, transposed up two semitones to B minor.

Form (68 bars): intro 8 | theme 16 | pre-chorus 4 | chorus 16 | break 8 | chorus 8 | solo 8
The song loops back to the start of the theme (order 2).

usage: python3 compose.py [output.xm]
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from xmlib import Module, Sample
import synth

BPM, SPEED = 140, 6          # one row = 16th note
BAR = 16
TR = 2                       # written in A minor, sounds in B minor
KEYOFF = 97

CH = dict(KICK=0, SNARE=1, HATS=2, PERC=3, BASS=4, ARP=5, ARP2=6, LEAD=7,
          ECHO=8, HARM=9, PLUCK=10, PECHO=11, PAD=12, FX=13, FX2=14, COUNTER=15,
          PAD2=16, WIDE=17)
NCH = 18


def N(name):
    letters = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    i, acc = 1, 0
    if name[i] == '#':
        acc, i = 1, i + 1
    elif name[i] == 'b':
        acc, i = -1, i + 1
    return int(name[i:]) * 12 + letters[name[0]] + acc + 1


# ------------------------------------------------------------------ instruments
mod = Module('crack of dawn', NCH, BPM, SPEED)
I = {}


def add(key, label, sample):
    I[key] = mod.add_instrument(label, sample)


def drum(key, label, data, vol, pan=128, rate=synth.R_DRUM, title=None):
    add(key, title or label, Sample(label, data, rate, N('C4'), volume=vol, panning=pan))


def tonal(key, label, spec, vol, pan=128, loop=True):
    if loop:
        data, rate, base, A, L = spec
        add(key, label, Sample(label, data, rate, base, volume=vol, panning=pan,
                               loop_start=A, loop_len=L))
    else:
        data, rate, base = spec
        add(key, label, Sample(label, data, rate, base, volume=vol, panning=pan))


ROW_SEC = SPEED * 2.5 / BPM
drum('kick', 'kick', synth.kick(), 52, title='  * crack of dawn *')
drum('snare', 'snare', synth.snare(), 40, 134, title='  an original keygen')
drum('clap', 'clap', synth.clap(), 30, 164, title='  tune - loops at A')
drum('chat', 'closed hat', synth.hat(0.07, 0.018), 22, 162, title='  synthesized in numpy')
drum('ohat', 'open hat', synth.hat(0.34, 0.11), 20, 162, title='  tracked for ft2')
drum('shaker', 'shaker', synth.shaker(), 18, 64)
drum('tom', 'tom', synth.tom(), 36)
drum('crash', 'crash', synth.crash(), 30, 128, synth.R_MID)
drum('rev', 'reverse crash', synth.rev_crash(BAR * ROW_SEC), 30, 128, synth.R_MID)
drum('riser', 'riser', synth.riser(2 * BAR * ROW_SEC), 30, 128, synth.R_MID)
drum('impact', 'impact', synth.impact(), 40, 128, synth.R_MID)
tonal('bass', 'resonant bass', synth.bass(), 44)
tonal('lead', 'pwm lead', synth.lead(20), 32, 116)
tonal('leadhi', 'pwm lead (high)', synth.lead(10), 32, 116)
tonal('chip', 'chip 25% arp', synth.chip(22, 9500), 22, 40)
tonal('chip2', 'chip arp (right)', synth.chip(16, 8000), 18, 220)
tonal('chipd', 'chip dark arp', synth.chip(10, 2200), 22, 48)
tonal('pluck', 'pluck', synth.pluck('C-5', 18), 20, 36, loop=False)
tonal('pluckhi', 'pluck (high)', synth.pluck('C-6', 9), 20, 36, loop=False)
tonal('tri', 'triangle harmony', synth.tri_lead(), 24, 200)
tonal('padmin', 'pad minor', synth.pad((0, 3, 7, 12)), 24)
tonal('padmaj', 'pad major', synth.pad((0, 4, 7, 12)), 24)
tonal('padm7', 'pad minor 7th', synth.pad((0, 3, 7, 10)), 24)
tonal('padM7', 'pad major 7th', synth.pad((0, 4, 7, 11)), 24)
tonal('blip', 'blip', synth.blip(), 18, 190, loop=False)
tonal('solo', 'solo pulse', synth.chip(20, 8500, duty_c=0.18, sustain=0.82), 26, 120)
tonal('solohi', 'solo pulse (high)', synth.chip(10, 8500, duty_c=0.19, sustain=0.82), 26, 120)

# ------------------------------------------------------------------ harmony
# pcs: chord pitch classes (C=0), arp: (base note, x, y) for effect 0xy,
# bass root, pad (instrument, root), lad: bottom of the pluck ladder
CHORDS = {
    'Am':    dict(pcs=(9, 0, 4),     arp=('A4', 3, 7),  bass='A1', pad=('padmin', 'A3'), lad='A4'),
    'F':     dict(pcs=(5, 9, 0),     arp=('A4', 3, 8),  bass='F1', pad=('padmaj', 'F3'), lad='A4'),
    'C':     dict(pcs=(0, 4, 7),     arp=('G4', 5, 9),  bass='C2', pad=('padmaj', 'C4'), lad='G4'),
    'G':     dict(pcs=(7, 11, 2),    arp=('G4', 4, 7),  bass='G1', pad=('padmaj', 'G3'), lad='G4'),
    'Dm':    dict(pcs=(2, 5, 9),     arp=('A4', 5, 8),  bass='D2', pad=('padmin', 'D4'), lad='A4'),
    'E':     dict(pcs=(4, 8, 11),    arp=('G#4', 3, 8), bass='E2', pad=('padmaj', 'E3'), lad='G#4'),
    'Esus':  dict(pcs=(4, 9, 11),    arp=('A4', 2, 7),  bass='E2', pad=('padmaj', 'E3'), lad='A4'),
    'E7':    dict(pcs=(4, 8, 11, 2), arp=('G#4', 6, 8), bass='E2', pad=('padmaj', 'E3'), lad='G#4'),
    'Fmaj7': dict(pcs=(5, 9, 0, 4),  arp=('A4', 3, 7),  bass='F1', pad=('padM7', 'F3'),  lad='A4'),
    'Em7':   dict(pcs=(4, 7, 11, 2), arp=('G4', 4, 7),  bass='E2', pad=('padm7', 'E3'),  lad='G4'),
    'Dm7':   dict(pcs=(2, 5, 9, 0),  arp=('A4', 3, 8),  bass='D2', pad=('padm7', 'D4'),  lad='A4'),
    'A7':    dict(pcs=(9, 1, 4, 7),  arp=('G4', 6, 9),  bass='A1', pad=('padmaj', 'A3'), lad='A4'),
}

# ------------------------------------------------------------------ timeline
cells = {}
offs = []            # (row, channel) pending key-offs


def put(row, ch, note=None, ins=None, vol=None, fx=None, par=None):
    ch = CH[ch] if isinstance(ch, str) else ch
    c = cells.setdefault((row, ch), dict(note=0, ins=0, vol=None, fx=0, par=0))
    if note is not None:
        c['note'] = note
    if ins is not None:
        c['ins'] = I[ins] if isinstance(ins, str) else ins
    if vol is not None:
        c['vol'] = int(round(max(0, min(64, vol))))
    if fx is not None:
        c['fx'], c['par'] = fx, par or 0
    return c


def hit(row, ch, key, vol, note='C4', fx=None, par=None):
    put(row, ch, N(note), key, vol, fx, par)


# ------------------------------------------------------------------ drum styles
def beat_a(bar, i, busy=False):
    """syncopated verse beat"""
    r0 = bar * BAR
    for r, v in ((0, 52), (6, 40), (8, 50)):
        hit(r0 + r, 'KICK', 'kick', v)
    if i % 2:
        hit(r0 + 10, 'KICK', 'kick', 38)
    for r in (4, 12):
        hit(r0 + r, 'SNARE', 'snare', 40)
    hit(r0 + 9, 'SNARE', 'snare', 7)
    if i % 2:
        hit(r0 + 15, 'SNARE', 'snare', 12)
    for r in range(0, 16, 2):
        hit(r0 + r, 'HATS', 'chat', 24 if r % 4 == 2 else 13)
    for r in ((1, 3, 5, 7, 9, 11, 13, 15) if busy else (7, 15)):
        hit(r0 + r, 'HATS', 'chat', 8)
    if i % 4 == 3:
        hit(r0 + 14, 'HATS', 'ohat', 20)


def beat_c(bar, i):
    """broken beat for the solo"""
    r0 = bar * BAR
    for r, v in ((0, 52), (2, 34), (10, 48), (11, 30)):
        if r != 11 or i % 2:
            hit(r0 + r, 'KICK', 'kick', v)
    for r in (4, 12):
        hit(r0 + r, 'SNARE', 'snare', 40)
    for r, v in ((7, 14), (9, 10), (15, 12)):
        hit(r0 + r, 'SNARE', 'snare', v)
    for r in range(0, 16, 2):
        hit(r0 + r, 'HATS', 'ohat' if r in (6, 14) else 'chat', 16 if r in (6, 14) else (24 if r % 4 == 2 else 13))
    for r in (3, 13):
        hit(r0 + r, 'HATS', 'chat', 9)
    for r in (0, 3, 6, 8, 11, 14):
        hit(r0 + r, 'PERC', 'shaker', 9)


def beat_b(bar, i):
    """four-on-the-floor chorus beat"""
    r0 = bar * BAR
    for r in (0, 4, 8, 12):
        hit(r0 + r, 'KICK', 'kick', 54)
    if i % 4 == 3:
        hit(r0 + 14, 'KICK', 'kick', 34)
    for r in (4, 12):
        hit(r0 + r, 'SNARE', 'snare', 36)
        hit(r0 + r, 'PERC', 'clap', 30)
    for r in (2, 6, 10, 14):
        hit(r0 + r, 'HATS', 'ohat', 19)
    for r in (1, 3, 5, 7, 9, 11, 13, 15):                     # 16ths ping-pong
        hit(r0 + r, 'HATS', 'chat', 12 if r % 4 == 3 else 8, fx=0x08, par=80 if r % 4 == 1 else 200)
    for r in (0, 3, 6, 8, 11, 14):
        if r not in (4, 12):
            hit(r0 + r, 'PERC', 'shaker', 10)


def clear(bar, ch, rows):
    for r in rows:
        cells.pop((bar * BAR + r, CH[ch]), None)


FILLS = [  # (snare hits, tom hits, kick hits)
    ([(8, 22), (10, 26), (12, 30), (13, 24), (14, 32), (15, 36)],
     [(11, 'G4', 30), (13, 'D#4', 32), (14, 'C4', 34), (15, 'G3', 36)], []),
    ([(10, 28), (12, 34), (13, 16), (15, 34)],
     [(14, 'D#4', 30)], [(8, 46), (11, 40), (14, 40)]),
    ([(8, 28), (10, 24), (11, 28)],
     [(12, 'G4', 34), (13, 'D#4', 34), (14, 'C4', 36), (15, 'G3', 40)], [(12, 40), (14, 36)]),
]


def fill(bar, big=False, style=0):
    r0 = bar * BAR
    clear(bar, 'SNARE', range(8, 16))
    clear(bar, 'PERC', range(8, 16))
    snares, toms, kicks = FILLS[style]
    if kicks:
        clear(bar, 'KICK', range(8, 16))
    for r, v in snares:
        hit(r0 + r, 'SNARE', 'snare', v)
    for r, note, v in toms:
        hit(r0 + r, 'PERC', 'tom', v, note)
    for r, v in kicks:
        hit(r0 + r, 'KICK', 'kick', v)
    if big:
        clear(bar, 'KICK', range(9, 16))
        hit(r0 + 15, 'SNARE', 'snare', 34, fx=0x0E, par=0x93)


def pickup(bar, variant=0):
    """small half-beat turnaround so 4-bar phrases don't repeat exactly"""
    r0 = bar * BAR
    if variant == 0:
        hit(r0 + 14, 'SNARE', 'snare', 18)
        hit(r0 + 15, 'SNARE', 'snare', 24)
        hit(r0 + 14, 'KICK', 'kick', 34)
    else:
        hit(r0 + 11, 'SNARE', 'snare', 14)
        hit(r0 + 14, 'SNARE', 'snare', 22)
        hit(r0 + 14, 'PERC', 'tom', 24, 'G4')
        hit(r0 + 15, 'PERC', 'tom', 28, 'C4')


def roll(bar, nbars=1, v0=14, v1=44):
    """snare build: 8ths -> 16ths -> retriggered 32nds"""
    total = nbars * BAR
    r0 = bar * BAR
    for r in range(total):
        cells.pop((r0 + r, CH['SNARE']), None)
    for r in range(total):
        frac = r / total
        v = v0 + (v1 - v0) * frac
        if frac < 0.5:
            if r % 4 == 0 or (frac >= 0.25 and r % 2 == 0):
                hit(r0 + r, 'SNARE', 'snare', v)
        elif r < total - 4:
            hit(r0 + r, 'SNARE', 'snare', v if r % 2 == 0 else v * 0.7)
        else:
            hit(r0 + r, 'SNARE', 'snare', v, fx=0x0E, par=0x93)


# ------------------------------------------------------------------ bass
def bass_note(row, note, vol, length, cut=4):
    put(row, 'BASS', note, 'bass', vol)
    if cut is not None:
        put(row + length - 1, 'BASS', fx=0x0E, par=0xC0 + cut)


def bass_a(bar, chord, i):
    r0 = bar * BAR
    root = N(CHORDS[chord]['bass']) + TR
    seq = [(0, 0, 3, 42), (3, 0, 3, 36), (6, 12, 2, 40), (8, 0, 2, 42), (10, 12, 2, 36),
           (12, 0, 2, 40), (14, 7 if i % 2 == 0 else 12, 2, 36)]
    for r, iv, ln, v in seq:
        bass_note(r0 + r, root + iv, v, ln)
    for r in (0, 8):
        put(r0 + r, 'BASS', vol=30)
        put(r0 + r + 1, 'BASS', vol=43)


def walkup(bar, chord, vol=38):
    """16th-note bass pickup on the last beat: root, 2nd, 3rd, 5th of the chord's scale"""
    r0 = bar * BAR
    root = N(CHORDS[chord]['bass']) + TR
    for r in range(12, 16):
        cells.pop((r0 + r, CH['BASS']), None)
    for r, iv in zip(range(12, 16), (0, 2, 4, 7)):
        bass_note(r0 + r, root + iv, vol, 1, cut=4)


def bass_b(bar, chord, i):
    r0 = bar * BAR
    root = N(CHORDS[chord]['bass']) + TR
    for r in range(0, 16, 2):
        iv = 0 if r % 4 == 0 else 12
        v = 28 if r % 4 == 0 else 46
        if r == 14 and i % 4 == 3:
            bass_note(r0 + 14, root + 12, 40, 1, cut=4)
            bass_note(r0 + 15, root + 7, 36, 1, cut=4)
            continue
        bass_note(r0 + r, root + iv, v, 2)


# ------------------------------------------------------------------ chip arps
GATE_A = [1.0, .55, .25, .85, .45, .25, .9, .45, .85, .45, .25, .85, .45, .25, .75, .4]
PUMP = [.3, .6, .85, 1.0] * 4
GATE_B = [1.0, .3, .65, .3, .9, .3, .55, .8, .3, .9, .3, .6, 1.0, .3, .7, .45]


# higher inversions for the second half of each bar in theme A'
ARP_UP = {'Am': ('C5', 4, 9), 'F': ('C5', 5, 9), 'C': ('C5', 4, 7), 'G': ('B4', 3, 8),
          'Dm': ('D5', 3, 7), 'E': ('B4', 5, 9)}


def arp(bar, chord, vol, shape=GATE_A, ins='chip', ch='ARP', octave=0, lift=False, resolve=None):
    base, x, y = CHORDS[chord]['arp']
    r0 = bar * BAR
    for r in range(BAR):
        v = vol * shape[r]
        if r == 8 and resolve:             # suspension resolves on beat 3
            base, x, y = ARP_UP[resolve] if lift else CHORDS[resolve]['arp']
        elif r == 8 and lift:
            base, x, y = ARP_UP[chord]
        if r == 0 or (r == 8 and shape is not PUMP):
            put(r0 + r, ch, N(base) + TR + 12 * octave, ins, v, 0, x * 16 + y)
        else:
            put(r0 + r, ch, vol=v, fx=0, par=x * 16 + y)


GATE_R = [0, 0, 1, 0, 0, .8, 0, 0, 0, 0, 1, 0, 0, .8, 0, .7]     # answers GATE_B's gaps


def answer_arp(bar, chord, vol):
    """right-hand arp in the higher inversion, sounding in the left arp's gaps"""
    r0 = bar * BAR
    for r in range(BAR):
        if chord == 'E' and bar_sus(bar) and r < 8:
            base, x, y = CHORDS['Esus']['arp']
        else:
            base, x, y = ARP_UP[chord]
        put(r0 + r, 'ARP2', N(base) + TR if r in (0, 8) else None, 'chip2' if r in (0, 8) else None,
            vol * GATE_R[r], 0, x * 16 + y)


def bar_sus(bar):
    return (bar - sections['A']) % 8 == 7


def stabs(bar, chord, vol, rows=(2, 6, 10, 14), ch='ARP2', ins='chip2', octave=1):
    base, x, y = CHORDS[chord]['arp']
    r0 = bar * BAR
    for r in rows:
        put(r0 + r, ch, N(base) + TR + 12 * octave, ins, vol, 0, x * 16 + y)
        put(r0 + r + 1, ch, vol=vol * 0.45, fx=0x0E, par=0xC4)


# ------------------------------------------------------------------ pads
def pad(bar, chord, vol, nbars=1, pump=True):
    key, root = CHORDS[chord]['pad']
    r0 = bar * BAR
    smp = mod.instruments[I[key] - 1][1]
    offset = (smp.loop_start + smp.loop_len // 2) >> 8
    for ch, pan in (('PAD', 36), ('PAD2', 220)):
        put(r0, ch, N(root) + TR, key, vol * (0.45 if pump else 1.0))
        if ch == 'PAD2':
            put(r0, ch, fx=0x09, par=offset)
        put(r0 + 1, ch, fx=0x08, par=pan)
        if pump:
            for r in range(1, nbars * BAR):
                put(r0 + r, ch, vol=vol * [0.45, 0.75, 0.95, 1.0][r % 4])
        elif ch == 'PAD2':      # it starts mid-loop: fade it in like the left side's attack
            for r, k in enumerate((0.45, 0.85, 1.0)):
                put(r0 + r, ch, vol=vol * k)


# ------------------------------------------------------------------ pluck sequences
def ladder(chord, count=8):
    c = CHORDS[chord]
    n, out = N(c['lad']), []
    while len(out) < count:
        if (n - 1) % 12 in c['pcs']:
            out.append(n)
        n += 1
    return out


SEQ_UP = [0, 1, 2, 3, 4, 3, 2, 1, 0, 1, 2, 3, 4, 5, 4, 2]
SEQ_HI = [0, 2, 4, 3, 5, 3, 4, 2, 0, 2, 4, 3, 6, 5, 4, 3]
SEQ_SPARSE = [3, None, None, 4, None, None, 5, None, 3, None, None, 4, None, 6, None, 4]


def seq(bar, chord, pattern, vol, octave=0, accent=(0, 6, 12)):
    r0 = bar * BAR
    lad = ladder(chord, 9)
    for r, idx in enumerate(pattern):
        if idx is None:
            continue
        n = lad[idx] + TR + 12 * octave
        ins = 'pluckhi' if n >= N('A5') else 'pluck'
        put(r0 + r, 'PLUCK', n, ins, vol * (1.25 if r in accent else 0.9))


# ------------------------------------------------------------------ melodies
def mel(bar, events, vol, ch='LEAD', lo='lead', hi='leadhi', split='D6', vib=0x72):
    r0 = bar * BAR
    for ev in events:
        r, name, ln = ev[:3]
        flags = ev[3] if len(ev) > 3 else ''
        n = N(name) + TR
        ins = hi if n >= N(split) else lo
        put(r0 + r, ch, n, ins, vol * (0.85 if ins == 'leadhi' else 1.0))
        if 's' in flags:
            put(r0 + r, ch, fx=0x03, par=0x1C)
        if ln >= 4:
            for k in range(r + 2, r + ln):
                put(r0 + k, ch, fx=0x04, par=vib)
        offs.append((r0 + r + ln, CH[ch]))


def harmony_of(events, pcs, gap=3):
    out = []
    for ev in events:
        r, name, ln = ev[:3]
        n = N(name) - gap
        while (n - 1) % 12 not in pcs:
            n -= 1
        out.append((r, n, ln))
    return out


def harm(bar, events, chord, vol, ch='HARM'):
    r0 = bar * BAR
    for r, n, ln in harmony_of(events, CHORDS[chord]['pcs']):
        put(r0 + r, ch, n + TR, 'tri', vol)
        if ln >= 4:
            for k in range(r + 2, r + ln):
                put(r0 + k, ch, fx=0x04, par=0x62)
        offs.append((r0 + r + ln, CH[ch]))


def run(bar, names, vol, ch='LEAD', lo='solo', hi='solohi'):
    """16th-note solo line: one name per row ('.' = keep previous)"""
    r0 = bar * BAR
    seq_ = names.split()
    assert len(seq_) == BAR, names
    for r, name in enumerate(seq_):
        if name == '.':
            if r >= 2 and seq_[r - 1] == '.':        # longer holds bloom into vibrato
                put(r0 + r, ch, fx=0x04, par=0x73)
            continue
        name, _, delay = name.partition('/')
        n = N(name) + TR
        v = vol if r % 4 == 0 else vol * (0.88 if r % 2 == 0 else 0.76)
        fx, par = (0x0E, 0xD0 + int(delay)) if delay else (0x08, (84, 128, 172, 128)[(r // 4) % 4])
        put(r0 + r, ch, n, hi if n >= N('D6') else lo, v, fx, par)


def E(text):
    """'0:E5:3 3:A5:3' -> event list"""
    return [(int(a), b, int(c), *d) for a, b, c, *d in (w.split(':') for w in text.split())]


def breath(row):
    """chords stop for the last 16th so the chorus downbeat lands harder"""
    for ch in ('ARP', 'ARP2', 'HARM', 'PAD', 'PAD2'):
        cells[(row, CH[ch])] = dict(note=KEYOFF, ins=0, vol=None, fx=0, par=0)


# ------------------------------------------------------------------ THE TUNE
THEME = [
    E('0:E5:3 3:A5:3 6:C6:2 8:B5:2 10:C6:2 12:A5:4'),
    E('0:F5:3 3:A5:3 6:C6:2 8:D6:2 10:C6:2 12:A5:4'),
    E('0:G5:3 3:C6:3 6:E6:2 8:D6:2 10:E6:2 12:C6:4'),
    E('0:D6:6 6:B5:2 8:D6:4 12:B5:2 14:G5:2'),
    E('0:E5:3 3:A5:3 6:C6:2 8:B5:2 10:C6:2 12:E6:4'),
    E('0:F5:3 3:A5:3 6:C6:2 8:F6:4:s 12:E6:2 14:D6:2'),
    E('0:D6:3 3:F6:3 6:E6:2 8:D6:2 10:C6:2 12:D6:2 14:F6:2'),
    E('0:E6:6 6:D6:2 8:B5:4 12:G#5:2 14:B5:2'),
]
THEME2 = [
    E('0:E5:3 3:A5:3 6:C6:2 8:B5:1 9:C6:1 10:D6:2 12:C6:2 14:A5:2'),
    E('0:F5:3 3:A5:3 6:C6:2 8:D6:2 10:C6:2 12:F6:4'),
    E('0:G5:3 3:C6:3 6:E6:2 8:D6:1 9:E6:1 10:G6:2 12:E6:4'),
    E('0:D6:6 6:B5:2 8:G5:2 10:A5:2 12:B5:2 14:D6:2'),
    E('0:E6:3 3:C6:3 6:A5:2 8:E6:2 10:C6:2 12:A6:4:s'),
    E('0:F6:3 3:C6:3 6:A5:2 8:F6:4 12:G6:2 14:A6:2'),
    E('0:F6:3 3:E6:3 6:D6:2 8:F6:2 10:E6:2 12:D6:2 14:C6:2'),
    E('0:B5:4 4:E6:4 8:G#6:8:s'),
]
PRE = [
    E('0:A5:3 3:D6:3 6:F6:2 8:D6:8'),
    E('0:B5:3 3:E6:3 6:G6:2 8:E6:8'),
    E('0:C6:3 3:F6:3 6:A6:2 8:F6:4 12:E6:4'),
    E('0:D6:4 4:G6:4 8:B5:2 10:D6:2 12:G6:4'),
]
CHORUS = [
    E('0:A5:2 2:C6:2 4:E6:6 10:D6:2 12:C6:2 14:D6:2'),
    E('0:D6:6 6:B5:2 8:G5:4 12:B5:2 14:D6:2'),
    E('0:G5:2 2:B5:2 4:D6:6 10:C6:2 12:B5:2 14:C6:2'),
    E('0:C6:6 6:A5:2 8:E5:4 12:A5:2 14:C6:2'),
    E('0:F6:4 4:E6:2 6:D6:4 10:A5:2 12:D6:2 14:F6:2'),
    E('0:G6:6 6:F6:2 8:D6:4 12:B5:2 14:D6:2'),
    E('0:E6:6 6:D6:2 8:G6:4 12:E6:2 14:D6:2'),
    E('0:B5:4 4:D6:2 6:E6:6:s 12:G#5:2 14:B5:2'),
]
CHORUS2 = CHORUS[:2] + [
    E('0:G5:2 2:B5:2 4:D6:6 10:E6:2 12:G6:4'),
    E('0:E6:6 6:C#6:2 8:A5:4 12:C#6:2 14:E6:2'),     # over A7: the lift into Dm
    E('0:F6:4 4:E6:2 6:D6:4 10:F6:2 12:A6:4'),
    E('0:G6:6 6:F6:2 8:D6:4 12:D6:2 14:G6:2'),
    E('0:G6:6 6:E6:2 8:C6:4 12:E6:2 14:G6:2'),
    E('0:G#6:8:s 8:E6:4 12:B5:4:s'),
]
BREAK = [
    E('0:A5:4 4:C6:4 8:E6:8'),
    E('0:D6:4 4:C6:4 8:B5:4 12:C6:4'),
    E('0:D6:12 12:B5:4'),
    E('0:G5:8 8:B5:4 12:D6:4'),
    E('0:C6:4 4:E6:4 8:F6:8'),
    E('0:E6:4 4:C6:4 8:A5:8'),
    E('0:B5:8 8:E6:8'),
    E('0:G#5:4 4:B5:4 8:E6:4 12:G#6:4:s'),
]
SOLO = [
    'A5 C6 E6 C6 A5 C6 E6 A6 G6 . E6 . D6 C6 D6 E6',
    'F5 A5 C6 A5 F5 A5 C6 F6 E6 . . C6 . . A5 B5',
    'G5 C6 E6 C6 G5 C6 E6 G6 F6 E6 D6 C6 B5 C6 D6 E6',
    'D6 . . B5 . . G5 . D6 E6 D6 B5 G5 A5 B5 D6',
    'E6 A5 C6 E6 A6 E6 C6 A5 B5 C6 D6 E6 F6 E6 D6 C6',
    'C6 A5 F5 A5 C6 F6 A6 F6 E6 . F6 E6 C6 F6/2 A6/4 .',   # triplet: F6, A6 delayed 2 and 4 ticks
    'D6 F6 A6 F6 D6 A5 F5 A5 D6 E6 F6 G6 A6 G6 F6 E6',
    'E6 B5 G#5 B5 E6 G#6 B6 G#6 E6 D6 B5 D6 E6 . . .',
]

PROG_A = ['Am', 'F', 'C', 'G', 'Am', 'F', 'Dm', 'E']
PROG_PRE = ['Dm', 'Em7', 'Fmaj7', 'G']
PROG_B = ['Fmaj7', 'G', 'Em7', 'Am', 'Dm7', 'G', 'C', 'E7']
PROG_B2 = ['Fmaj7', 'G', 'Em7', 'A7', 'Dm7', 'G', 'C', 'E7']     # secondary dominant in the answer
PROG_BREAK = ['Am', 'Am', 'G', 'G', 'F', 'F', 'E', 'E']

sections = {}
bar = 0

# ---- intro (8 bars)
sections['intro'] = bar
hit(0, 'FX', 'impact', 34)
hit(0, 'COUNTER', 'crash', 16)
for r, n in enumerate('A4 C5 E5 A5 C6 E6 A6 E7'.split()):
    put(r, 'FX2', N(n) + TR, 'blip', 22 - r, 0x08, 40 if r % 2 == 0 else 216)
for i, ch in enumerate(['Am', 'F', 'C', 'G', 'Am', 'F', 'C', 'E']):
    b = bar + i
    r0 = b * BAR
    if i < 7:
        seq(b, ch, SEQ_UP, 28 - min(i, 4) * 1.5)
    else:                                    # thin out before the drop
        seq(b, ch, SEQ_UP[:8] + [None] * 8, 20)
    pad(b, ch, 31 - min(i, 4) * 1.5 - (6 if i == 7 else 0), pump=i >= 4)
    if i >= 2:
        for r in range(0, 16, 2):
            hit(r0 + r, 'PERC', 'shaker', 14 if r % 4 == 2 else 7)
    if 2 <= i < 4:
        hit(r0, 'KICK', 'kick', 30 + 4 * (i - 2))
        hit(r0 + 8, 'KICK', 'kick', 24 + 4 * (i - 2))
        arp(b, ch, 8 + 3 * (i - 2), ins='chipd')
        for r in (2, 6, 10, 14):
            hit(r0 + r, 'HATS', 'chat', 10 + 2 * (i - 2))
    if i >= 4:
        arp(b, ch, 12)
        bass_a(b, ch, i)
        for r in range(16):             # hold the bass back until the theme
            c = cells.get((r0 + r, CH['BASS']))
            if c and c['vol'] is not None:
                c['vol'] = int(round(c['vol'] * 0.82))
        for r in (0, 4, 8, 12):
            hit(r0 + r, 'KICK', 'kick', 43)
        for r in range(0, 16, 2):
            hit(r0 + r, 'HATS', 'chat', 20 if r % 4 == 2 else 10)
        if i < 7:
            for r in (4, 12):
                hit(r0 + r, 'SNARE', 'clap', 18 + 3 * (i - 4))
for i, ev in enumerate(['0:E5:8 8:A5:8', '0:C6:8 8:A5:8', '0:G5:8 8:C6:8', '0:B5:8 8:G#5:6']):
    mel(bar + 4 + i, E(ev), 20 + 2 * i, ch='HARM', lo='tri', hi='tri', vib=0x62)
hit((bar + 3) * BAR + 12, 'PERC', 'tom', 26, 'D#4')   # D
hit((bar + 3) * BAR + 14, 'PERC', 'tom', 30, 'C4')
roll(bar + 7, 1, 12, 42)
clear(bar + 7, 'KICK', range(12, 16))
hit((bar + 6) * BAR, 'FX', 'riser', 17)
hit((bar + 7) * BAR, 'FX2', 'rev', 26)
breath((bar + 7) * BAR + 15)
bar += 8

# ---- theme A (16 bars)
sections['A'] = bar
hit(bar * BAR, 'FX', 'crash', 34)
for i in range(16):
    b = bar + i
    ch = PROG_A[i % 8]
    beat_a(b, i, busy=i >= 8)
    bass_a(b, ch, i)
    sus = i % 8 == 7            # last bar of each phrase: E arrives as Esus4 -> E
    arp(b, 'Esus' if sus else ch, 17, shape=GATE_A if i < 8 else GATE_B, lift=i >= 8 and not sus,
        resolve='E' if sus else None)
    if i == 15:
        walkup(b, ch)
    if i < 8:
        mel(b, THEME[i], 32)
    else:
        answer_arp(b, ch, 9)
        mel(b, THEME2[i - 8], 32)
        if sus:
            harm(b, THEME2[i - 8][:2], 'Esus', 17)
            harm(b, THEME2[i - 8][2:], ch, 17)
            seq(b, 'Esus', SEQ_SPARSE[:8] + [None] * 8, 10)
            seq(b, ch, [None] * 8 + SEQ_SPARSE[8:], 10)
        else:
            harm(b, THEME2[i - 8], ch, 17)
            seq(b, ch, SEQ_SPARSE, 10)
# blip answers at phrase ends: falling chord tones of that bar
for b in (bar + 3, bar + 7, bar + 11):
    pcs = CHORDS[PROG_A[(b - bar) % 8]]['pcs']
    tones = [n for n in range(N('E7'), N('C6'), -1) if (n - 1) % 12 in pcs][:4]
    for r, n, v in zip((12, 13, 14, 15), tones, (18, 15, 13, 11)):
        put(b * BAR + r, 'FX2', n + TR, 'blip', v)
fill(bar + 7, style=1)
hit((bar + 8) * BAR, 'FX', 'crash', 30)
fill(bar + 15, big=True)
pickup(bar + 3)
pickup(bar + 11, 1)
bar += 16

# ---- pre-chorus (4 bars)
sections['pre'] = bar
for i in range(4):
    b = bar + i
    r0 = b * BAR
    ch = PROG_PRE[i]
    for r in (0, 4, 8, 12):
        hit(r0 + r, 'KICK', 'kick', 43)
    for r in (4, 12):
        hit(r0 + r, 'SNARE', 'snare', 32)
    for r in range(0, 16, 2):
        hit(r0 + r, 'HATS', 'chat', 20 if r % 4 == 2 else 12)
    for r in range(0, 16, 2):
        bass_note(r0 + r, N(CHORDS[ch]['bass']) + TR + (12 if r % 4 else 0), 25 + i * 3, 2)
    arp(b, ch, 11 + 2 * i, shape=PUMP, octave=1 if i == 3 else 0)
    pad(b, ch, 12 + 2 * i)
    mel(b, PRE[i], 30)
    if i >= 2:
        harm(b, PRE[i], ch, 15)
for r in range(12, 16):
    put((bar + 3) * BAR + r, 'LEAD', fx=0x1B, par=0x93)     # R93: rising 32nd stutter
roll(bar + 2, 2, 14, 42)
clear(bar + 3, 'KICK', range(8, 16))
clear(bar + 3, 'BASS', range(12, 16))
put((bar + 3) * BAR + 12, 'BASS', KEYOFF)
hit((bar + 2) * BAR, 'FX', 'riser', 27)
hit((bar + 3) * BAR, 'FX2', 'rev', 30)
breath((bar + 3) * BAR + 15)
bar += 4


def chorus_bar(b, i, events, ch):
    beat_b(b, i)
    bass_b(b, ch, i)
    pad(b, ch, 26)
    arp(b, ch, 14, shape=PUMP)
    stabs(b, ch, 8)
    seq(b, ch, SEQ_HI, 11)
    mel(b, events, 34, vib=0x73)


# ---- chorus (16 bars)
sections['B'] = bar
hit(bar * BAR, 'FX', 'crash', 36)
hit(bar * BAR, 'PERC', 'clap', 30)
hit(bar * BAR, 'FX2', 'impact', 22)
for i in range(16):
    b = bar + i
    ch = (PROG_B + PROG_B2)[i]
    ev = (CHORUS + CHORUS2)[i]
    chorus_bar(b, i, ev, ch)
    if i >= 8:
        harm(b, ev, ch, 18)
hit((bar + 8) * BAR, 'FX', 'crash', 30)
fill(bar + 7, style=2)
fill(bar + 15, big=True)
pickup(bar + 3, 1)
pickup(bar + 11)
hit((bar + 15) * BAR, 'FX2', 'rev', 24)
bar += 16

# ---- breakdown (8 bars)
sections['break'] = bar
hit(bar * BAR, 'FX', 'impact', 44)
hit(bar * BAR, 'FX2', 'crash', 22)
for i in range(8):
    b = bar + i
    r0 = b * BAR
    ch = PROG_BREAK[i]
    if i % 2 == 0:
        pad(b, ch, 25, pump=False)
    seq(b, ch, SEQ_UP, 10 + i * 0.6)
    if i < 4:       # first half: the melody moves to the soft triangle, centred
        mel(b, BREAK[i], 23 + i, lo='tri', hi='tri', vib=0x73)
        for ev in BREAK[i]:
            if not cells[(r0 + ev[0], CH['LEAD'])]['fx']:
                put(r0 + ev[0], 'LEAD', fx=0x08, par=128)
    else:
        mel(b, BREAK[i], 22 + i, vib=0x73)
    if i >= 2:
        bass_note(r0, N(CHORDS[ch]['bass']) + TR, 28, 16, cut=None)
    if i >= 4:
        for r in (0, 8) if i < 6 else (0, 4, 8, 12):
            hit(r0 + r, 'KICK', 'kick', 40 + 2 * (i - 4))
        if i < 6:
            hit(r0 + 8, 'SNARE', 'clap', 26)
        for r in range(0, 16, 2):
            hit(r0 + r, 'PERC', 'shaker', 14 if r % 4 == 2 else 7)
    if i >= 6:
        arp(b, ch, 10 + 4 * (i - 6))
        for r in range(0, 16, 2):
            bass_note(r0 + r, N(CHORDS[ch]['bass']) + TR + (12 if r % 4 else 0), 26 + 4 * (i - 6), 2)
put(bar * BAR, 'COUNTER', N('C7') + TR, 'solohi', 18, 0x02, 0x08)
for r in range(1, 12):
    put(bar * BAR + r, 'COUNTER', vol=20 - r * 1.7, fx=0x02, par=0x08)
put(bar * BAR + 12, 'COUNTER', KEYOFF)
GATE_T = [1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1]
for i in range(4, 8):
    for r in range(16):
        for ch in ('PAD', 'PAD2'):
            v = (20 + 2.5 * (i - 4)) * GATE_T[r] * (1.0 if r % 4 == 0 else 0.85)
            put((bar + i) * BAR + r, ch, vol=v)
roll(bar + 6, 2, 10, 44)
clear(bar + 7, 'KICK', range(8, 16))
clear(bar + 7, 'BASS', range(12, 16))
put((bar + 7) * BAR + 12, 'BASS', KEYOFF)
hit((bar + 6) * BAR, 'FX', 'riser', 28)
hit((bar + 7) * BAR, 'FX2', 'rev', 32)
breath((bar + 7) * BAR + 15)
bar += 8

# ---- chorus reprise (8 bars) with counter-arpeggios
sections['B2'] = bar
hit(bar * BAR, 'FX', 'crash', 36)
hit(bar * BAR, 'FX2', 'impact', 22)
for i in range(8):
    b = bar + i
    ch = PROG_B2[i]
    ev = CHORUS2[i]
    chorus_bar(b, i, ev, ch)
    harm(b, ev, ch, 19)
    lad = ladder(ch, 8)
    for r in range(16):
        n = lad[[3, 4, 5, 4][r % 4] + (1 if r >= 8 else 0)] + TR
        v = (9 if r % 4 == 0 else 6) + (1 if i >= 4 else 0)
        put(b * BAR + r, 'COUNTER', n, 'solohi' if n >= N('D6') else 'solo', v,
            0x08, 40 if r % 2 == 0 else 215)
offs.append(((bar + 8) * BAR, CH['COUNTER']))
fill(bar + 3, style=1)
fill(bar + 7, big=True, style=2)
hit((bar + 7) * BAR, 'FX2', 'rev', 24)
bar += 8

# ---- solo (8 bars) -> loops back to theme A
sections['solo'] = bar
hit(bar * BAR, 'FX', 'crash', 34)
for i in range(8):
    b = bar + i
    ch = PROG_A[i]
    beat_c(b, i)
    bass_a(b, ch, i)
    arp(b, ch, 14)
    stabs(b, ch, 8, rows=(2, 10))
    pad(b, ch, 14)
    run(b, SOLO[i], 36)
    if i == 7:
        walkup(b, ch)
offs.append(((bar + 7) * BAR + 16, CH['LEAD']))
fill(bar + 3, style=2)
fill(bar + 7, big=True)
hit((bar + 7) * BAR, 'FX2', 'rev', 26)
breath((bar + 7) * BAR + 15)
bar += 8

TOTAL_BARS = bar
TOTAL_ROWS = bar * BAR
assert TOTAL_ROWS % 64 == 0, TOTAL_ROWS

# ------------------------------------------------------------------ resolve key-offs
for row, ch in offs:
    if row >= TOTAL_ROWS:
        continue
    c = cells.get((row, ch))
    if c is None or not c['note']:
        put(row, ch, KEYOFF)
# silence sustained parts wherever a section hands over without them
for first in sections.values():
    r = first * BAR
    for ch in ('ARP', 'ARP2', 'HARM', 'PAD', 'PAD2', 'COUNTER', 'BASS', 'LEAD'):
        c = cells.get((r, CH[ch]))
        if c is None or not c['note']:
            put(r, ch, KEYOFF)


# ------------------------------------------------------------------ echoes
def echo(src, dst, delay, scale, pan):
    """tracker-style delay: copy a channel `delay` rows later, quieter and panned"""
    s, d = CH[src], CH[dst]
    for (row, ch), c in sorted((k, v) for k, v in cells.items() if k[1] == s):
        nr = row + delay
        if nr >= TOTAL_ROWS:
            continue
        e = dict(c)
        if e['vol'] is not None:
            e['vol'] = max(1, int(round(e['vol'] * scale)))
        if e['note'] and e['note'] != KEYOFF:
            delayed = e['fx'] == 0x0E and e['par'] >> 4 == 0xD   # keep triplet note delays
            if e['fx'] != 0x03 and not delayed:
                e['fx'], e['par'] = 0x08, pan
        cells[(nr, d)] = e


echo('LEAD', 'ECHO', 3, 0.36, 232)          # dotted-8th lead delay, right
echo('PLUCK', 'PECHO', 3, 0.42, 226)        # same for the arpeggio plucks

# the WIDE channel: a second, fainter delay tap (left) in the intro and break ...
for name, src in (('intro', 'HARM'), ('break', 'LEAD')):
    lo = sections[name] * BAR
    hi = lo + 8 * BAR
    s_, d = CH[src], CH['WIDE']
    for (row, c_), c in sorted((k, v) for k, v in cells.items() if k[1] == s_):
        if not (lo <= row < hi or (row == hi and c['note'] == KEYOFF)) or row + 6 >= TOTAL_ROWS:
            continue
        e = dict(c)
        if e['vol'] is not None:
            e['vol'] = max(1, int(round(e['vol'] * 0.2)))
        if e['note'] and e['note'] != KEYOFF:
            e['fx'], e['par'] = 0x08, 28
        cells[(row + 6, d)] = e


# ... and, in the choruses, a quiet detuned double of the lead for width
def double(first, nbars, scale=0.38, detune=0x59, pan=40):
    lo, hi = first * BAR, (first + nbars) * BAR
    for r in range(lo, hi):
        cells.pop((r, CH['WIDE']), None)
    need_pan = False
    for r in range(lo, hi):
        c = cells.get((r, CH['LEAD']))
        if c and c['note']:
            e = dict(c)
            if e['note'] != KEYOFF:
                if e['vol'] is not None:
                    e['vol'] = max(1, int(round(e['vol'] * scale)))
                if e['fx'] != 0x03:
                    e['fx'], e['par'] = 0x0E, detune          # E59: +12 cents
                need_pan = True
            else:
                e['fx'], e['par'] = 0, 0
            cells[(r, CH['WIDE'])] = e
        elif need_pan:
            put(r, 'WIDE', fx=0x08, par=pan)
            need_pan = False
    c = cells.get((hi, CH['WIDE']))
    if c is None or not c['note']:
        put(hi, 'WIDE', KEYOFF)


double(sections['B'], 16)
double(sections['B2'], 8)

# backstop so the delay tap can never hang into theme A
r = sections['A'] * BAR + 10
c = cells.get((r, CH['WIDE']))
if c is None or not c['note']:
    put(r, 'WIDE', KEYOFF)

# ------------------------------------------------------------------ patterns / order
MASTER = 0.9
MIX = dict(KICK=1.1, SNARE=1.16, HATS=1.35, PERC=1.15, BASS=0.72, ARP=2.0, ARP2=1.5,
           LEAD=1.72, ECHO=1.68, HARM=1.2, PLUCK=1.15, PECHO=1.15, PAD=1.2, PAD2=1.2,
           FX=1.0, FX2=1.0, COUNTER=1.25, WIDE=1.6)
for (row, ch), c in cells.items():
    if c['vol'] is not None:
        name = next(k for k, v in CH.items() if v == ch)
        c['vol'] = max(0, min(64, int(round(c['vol'] * MIX[name] * MASTER))))


def encode(c):
    return (c['note'], c['ins'], 0 if c['vol'] is None else 0x10 + c['vol'], c['fx'], c['par'])


seen = {}
order = []
for p in range(TOTAL_ROWS // 64):
    block = {}
    for (row, ch), c in cells.items():
        if p * 64 <= row < (p + 1) * 64:
            block[(row - p * 64, ch)] = encode(c)
    key = tuple(sorted(block.items()))
    if key not in seen:
        seen[key] = mod.add_pattern(64, block)
    order.append(seen[key])
mod.order = order
mod.restart = sections['A'] * BAR // 64

INFO = dict(sections=sections, total_bars=TOTAL_BARS, order=order, restart=mod.restart,
            instruments=I, channels=CH, row_sec=ROW_SEC)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'tune_rebuild.xm'
    mod.write(out)
    print('bars', TOTAL_BARS, 'seconds', round(TOTAL_ROWS * ROW_SEC, 1), 'order', order,
          'restart', mod.restart, 'patterns', len(mod.patterns))
