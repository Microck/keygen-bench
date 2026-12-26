"""Score for the keygen tune 'Crimson Register' - 8 patterns x 64 rows, 160 BPM."""
import sys, os
sys.path.insert(0, '/workspace/work')
from compose import *

BPM = 160
SPEED = 6
ROWS = 64
NPAT = 8
NCH = 12

# per-channel mix trim (multiplied into every volume-column value)
GAIN.update({0: 0.90, 1: 1.09, 2: 1.13, 3: 0.80, 4: 0.67, 5: 0.72, 6: 0.78,
             7: 1.00, 8: 1.00, 9: 1.00})
import compose as _compose
MASTER = 0.78
_compose.MASTER = MASTER

# ---------------------------------------------------------------- melodies
A1 = [
    (0, 'D-5', 3, 56), (3, 'F-5', 1, 50), (4, 'E-5', 2, 54), (6, 'D-5', 2, 54),
    (8, 'A-4', 2, 52), (10, 'C-5', 2, 56), (12, 'D-5', 4, 58),
    (16, 'F-5', 2, 58), (18, 'D-5', 2, 54), (20, 'Bb-4', 2, 52), (22, 'D-5', 2, 54),
    (24, 'F-5', 2, 58), (26, 'G-5', 2, 58), (28, 'F-5', 4, 56),
    (32, 'C-5', 2, 54), (34, 'A-4', 2, 52), (36, 'C-5', 2, 54), (38, 'F-5', 2, 58),
    (40, 'E-5', 2, 56), (42, 'D-5', 2, 54), (44, 'C-5', 2, 54), (46, 'A-4', 2, 52),
    (48, 'E-5', 2, 56), (50, 'G-5', 2, 58), (52, 'E-5', 2, 56), (54, 'C-5', 2, 54),
    (56, 'D-5', 2, 54), (58, 'E-5', 2, 56), (60, 'D-5', 4, 58),
]
A2 = [
    (0, 'D-5', 2, 56), (2, 'F-5', 2, 58), (4, 'A-5', 2, 60), (6, 'F-5', 2, 56),
    (8, 'E-5', 2, 56), (10, 'D-5', 2, 54), (12, 'A-4', 2, 52), (14, 'C-5', 2, 54),
    (16, 'D-5', 2, 56), (18, 'F-5', 2, 58), (20, 'G-5', 2, 58), (22, 'F-5', 2, 56),
    (24, 'D-5', 2, 54), (26, 'Bb-4', 2, 52), (28, 'D-5', 4, 56),
    (32, 'F-5', 2, 58), (34, 'E-5', 2, 56), (36, 'D-5', 2, 54), (38, 'C-5', 2, 54),
    (40, 'A-4', 2, 52), (42, 'C-5', 2, 54), (44, 'F-5', 2, 58), (46, 'A-5', 2, 60),
    (48, 'G-5', 2, 58), (50, 'E-5', 2, 56), (52, 'C-5', 2, 54), (54, 'E-5', 2, 56),
    (56, 'G-5', 2, 58), (58, 'E-5', 2, 56), (60, 'D-5', 4, 58),
]
B1 = [
    (0, 'G-5', 2, 58), (2, 'D-5', 2, 54), (4, 'Bb-4', 2, 52), (6, 'D-5', 2, 54),
    (8, 'G-5', 2, 58), (10, 'A-5', 2, 60), (12, 'Bb-5', 2, 60), (14, 'A-5', 2, 58),
    (16, 'F-5', 2, 58), (18, 'D-5', 2, 54), (20, 'F-5', 2, 58), (22, 'Bb-5', 2, 60),
    (24, 'A-5', 2, 58), (26, 'G-5', 2, 56), (28, 'F-5', 4, 56),
    (32, 'E-5', 2, 56), (34, 'G-5', 2, 58), (36, 'E-5', 2, 56), (38, 'C-5', 2, 54),
    (40, 'D-5', 2, 54), (42, 'E-5', 2, 56), (44, 'G-5', 2, 58), (46, 'E-5', 2, 56),
    (48, 'A-5', 2, 60), (50, 'G-5', 2, 58), (52, 'E-5', 2, 56), (54, 'C#-5', 2, 54),
    (56, 'E-5', 2, 56), (58, 'G-5', 2, 58), (60, 'A-5', 4, 60),
]
B2 = [
    (0, 'G-5', 1, 58), (1, 'A-5', 1, 58), (2, 'Bb-5', 2, 60), (4, 'A-5', 2, 58), (6, 'G-5', 2, 56),
    (8, 'D-5', 2, 54), (10, 'G-5', 2, 58), (12, 'Bb-5', 2, 60), (14, 'A-5', 2, 58),
    (16, 'F-5', 2, 58), (18, 'G-5', 2, 58), (20, 'F-5', 2, 56), (22, 'D-5', 2, 54),
    (24, 'Bb-4', 2, 52), (26, 'D-5', 2, 54), (28, 'F-5', 4, 58),
    (32, 'E-5', 2, 56), (34, 'G-5', 2, 58), (36, 'C-6', 2, 60), (38, 'G-5', 2, 58),
    (40, 'E-5', 2, 56), (42, 'G-5', 2, 58), (44, 'E-5', 2, 56), (46, 'C-5', 2, 54),
    (48, 'A-4', 2, 52), (50, 'C#-5', 2, 54), (52, 'E-5', 2, 56), (54, 'A-5', 2, 60),
    (56, 'G-5', 2, 58), (58, 'E-5', 2, 56), (60, 'C#-5', 2, 54), (62, 'E-5', 2, 56),
]
BRK = [
    (0, 'A-4', 4, 50), (4, 'D-5', 4, 52), (8, 'F-5', 6, 56),
    (16, 'D-5', 4, 54), (20, 'F-5', 4, 56), (24, 'Bb-4', 6, 52),
    (32, 'A-4', 4, 52), (36, 'C-5', 4, 54), (40, 'F-5', 6, 58),
    (48, 'E-5', 4, 56), (52, 'C#-5', 4, 54), (56, 'A-4', 8, 52),
]
A3 = [
    (0, 'A-4', 2, 54), (2, 'D-5', 2, 56), (4, 'F-5', 2, 58), (6, 'E-5', 2, 56),
    (8, 'D-5', 2, 54), (10, 'A-4', 2, 52), (12, 'C-5', 2, 54), (14, 'D-5', 2, 56),
    (16, 'F-5', 2, 58), (18, 'D-5', 2, 54), (20, 'Bb-4', 2, 52), (22, 'D-5', 2, 54),
    (24, 'F-5', 2, 58), (26, 'G-5', 2, 58), (28, 'F-5', 2, 56), (30, 'D-5', 2, 54),
    (32, 'C-5', 2, 54), (34, 'F-5', 2, 58), (36, 'A-5', 2, 60), (38, 'F-5', 2, 58),
    (40, 'E-5', 2, 56), (42, 'C-5', 2, 54), (44, 'D-5', 2, 54), (46, 'E-5', 2, 56),
    (48, 'G-5', 2, 58), (50, 'E-5', 2, 56), (52, 'C-5', 2, 54), (54, 'E-5', 2, 56),
    (56, 'G-5', 2, 58), (58, 'A-5', 2, 60), (60, 'G-5', 4, 58),
]
A4 = [
    (0, 'D-5', 2, 56), (2, 'F-5', 2, 58), (4, 'A-5', 2, 60), (6, 'F-5', 2, 56),
    (8, 'E-5', 2, 56), (10, 'D-5', 2, 54), (12, 'A-4', 2, 52), (14, 'C-5', 2, 54),
    (16, 'D-5', 2, 56), (18, 'F-5', 2, 58), (20, 'G-5', 2, 58), (22, 'F-5', 2, 56),
    (24, 'D-5', 2, 54), (26, 'Bb-4', 2, 52), (28, 'D-5', 4, 56),
    (32, 'E-5', 2, 56), (34, 'G-5', 2, 58), (36, 'E-5', 2, 56), (38, 'G-5', 2, 58),
    (40, 'E-5', 2, 56), (42, 'D-5', 2, 54), (44, 'C-5', 2, 54), (46, 'E-5', 2, 56),
    (48, 'A-5', 2, 60), (50, 'G-5', 2, 58), (52, 'E-5', 2, 56), (54, 'C#-5', 2, 54),
    (56, 'E-5', 2, 56), (58, 'A-5', 2, 60), (60, 'A-5', 1, 58), (61, 'G-5', 1, 56),
    (62, 'E-5', 1, 54),
]
INTRO_RUN = [
    (56, 'G-4', 1, 50), (57, 'A-4', 1, 50), (58, 'Bb-4', 1, 52), (59, 'C-5', 1, 52),
    (60, 'D-5', 1, 54), (61, 'E-5', 1, 54), (62, 'F-5', 1, 56), (63, 'G-5', 1, 56),
]

VIB = 0x72
STAB = {'Dm': 'F-4', 'Bb': 'D-5', 'F': 'A-4', 'C': 'E-5', 'Gm': 'Bb-4', 'A': 'C#-5'}
PCS = {'Dm': {2, 5, 9}, 'Bb': {10, 2, 5}, 'F': {5, 9, 0}, 'C': {0, 4, 7},
       'Gm': {7, 10, 2}, 'A': {9, 1, 4}}

def echo_line2(pat, events, chord_bars, ch=11, instr=None, vol_scale=0.11, delay=6):
    echo_line(pat, events, chord_bars, ch=ch, instr=instr, vol_scale=vol_scale, delay=delay)

def echo_line(pat, events, chord_bars, ch=10, instr=None, vol_scale=0.24, delay=3):
    """Dotted-8th delay echo of the lead on its own channel (chord-tone safe)."""
    instr = instr or I_LEAD
    for (r, nm, ln, v) in events:
        er = r + delay
        if er >= pat.rows:
            continue
        nv = n(nm)
        chord = chord_bars[er // 16]
        if (nv - 1) % 12 not in PCS[chord]:
            continue
        pat.note(er, ch, nv, instr, max(6, int(round(v * vol_scale))))

def pad_bar(pat, bar, chord, octave=12, vol=18, ch=9, length=16):
    root = CHORDS[chord]['root'] + octave
    pat.note(bar * 16, ch, root, I_PAD, vol)
    if length < 16:
        pat.off(bar * 16 + length, ch)

def stab_bar(pat, bar, chord, vol=22, ch=8, rows=(2, 6, 10, 14)):
    for r in rows:
        pat.note(bar * 16 + r, ch, n(STAB[chord]), I_PLUCK, vol)

def riser_at(pat, row, vol=26, ch=7):
    pat.note(row, ch, n('C-4'), I_RISER, vol)

# ---------------------------------------------------------------- score
def make_score():
    pats = [Pat(ROWS, NCH) for _ in range(NPAT)]

    # ---------------- P0 : intro (Dm Dm Bb C) ----------------
    P = pats[0]
    ch0 = ['Dm', 'Dm', 'Bb', 'C']
    for b, c in enumerate(ch0):
        arp_bar(P, b, c, vol=24, mode='up', ch=5)
        if b >= 1:
            arp_bar(P, b, c, vol=14, mode='up', octave=12, ch=6, step=2)
    pad_bar(P, 0, 'Dm', octave=24, vol=16)
    P.off(32, 9)
    for h in range(0, 16, 2):
        P.note(h, 2, n('C-4'), I_HAT, 12)
        P.note(16 + h, 2, n('C-4'), I_HAT, 14)
    for b in (2, 3):
        for h in range(16):
            P.note(b * 16 + h, 2, n('C-4'), I_HAT, 16 + (6 if h % 4 == 2 else 0))
    for k in (0, 4, 8, 12):
        P.note(32 + k, 0, n('C-4'), I_KICK, 44)
        P.note(48 + k, 0, n('C-4'), I_KICK, 56)
    P.note(48 + 4, 1, n('C-4'), I_SNARE, 40)
    P.note(48 + 12, 1, n('C-4'), I_SNARE, 40)
    for i, r in enumerate([13, 14, 15]):
        P.note(48 + r, 1, n('C-4'), I_SNARE, 26 + i * 8)
    bass_bar(P, 2, 'Bb', '8th', vol=44)
    bass_bar(P, 3, 'C', '8th', vol=46)
    lead(P, INTRO_RUN, vol_scale=1.0)
    riser_at(P, 57, vol=30)
    P.note(0, 7, n('C-4'), I_CRASH, 22)

    # ---------------- P1 : A1 (Dm Bb F C) ----------------
    P = pats[1]
    chA = ['Dm', 'Bb', 'F', 'C']
    drums(P, [0, 1, 2, 3], style='full', kick_vol=56, snare_vol=58, hat_vol=26, crash_row=0)
    for b, c in enumerate(chA):
        bass_bar(P, b, c, '8th', vol=50)
        arp_bar(P, b, c, vol=31, mode='up', ch=5)
        arp_bar(P, b, c, vol=15, mode='up', octave=12, ch=6, step=2)
        pad_bar(P, b, c, octave=12, vol=12)
        stab_bar(P, b, c, vol=24)
    lead(P, A1, vol_scale=1.0, vib=VIB)
    echo_line(P, A1, chA)
    echo_line2(P, A1, chA)

    # ---------------- P2 : A2 ----------------
    P = pats[2]
    drums(P, [0, 1, 2, 3], style='full2', kick_vol=56, snare_vol=58, hat_vol=26, fill_last=True)
    for b, c in enumerate(chA):
        bass_bar(P, b, c, '8th', vol=50)
        arp_bar(P, b, c, vol=31, mode='up', ch=5)
        arp_bar(P, b, c, vol=15, mode='updown', octave=12, ch=6, step=2)
        pad_bar(P, b, c, octave=12, vol=12)
        stab_bar(P, b, c, vol=24, rows=(3, 7, 11, 15))
    lead(P, A2, vol_scale=1.0, vib=VIB)
    echo_line(P, A2, chA)
    echo_line2(P, A2, chA)

    # ---------------- P3 : B1 (Gm Bb C A) ----------------
    P = pats[3]
    chB = ['Gm', 'Bb', 'C', 'A']
    drums(P, [0, 1, 2, 3], style='full2', kick_vol=56, snare_vol=58, hat_vol=26, crash_row=0, oh=True)
    for b, c in enumerate(chB):
        bass_bar(P, b, c, 'drive', vol=50)
        arp_bar(P, b, c, vol=29, mode='up', ch=5)
        arp_bar(P, b, c, vol=15, mode='up', octave=12, ch=6, step=2)
        pad_bar(P, b, c, octave=12, vol=12)
        stab_bar(P, b, c, vol=24)
    lead(P, B1, vol_scale=1.0, vib=VIB)
    echo_line(P, B1, chB)
    echo_line2(P, B1, chB)

    # ---------------- P4 : B2 ----------------
    P = pats[4]
    drums(P, [0, 1, 2, 3], style='full2', kick_vol=56, snare_vol=58, hat_vol=26, fill_last=True, oh=True)
    for b, c in enumerate(chB):
        bass_bar(P, b, c, 'push', vol=50)
        arp_bar(P, b, c, vol=29, mode='updown', ch=5)
        arp_bar(P, b, c, vol=15, mode='down', octave=12, ch=6, step=2)
        pad_bar(P, b, c, octave=12, vol=12)
        stab_bar(P, b, c, vol=24, rows=(3, 7, 11, 15))
    lead(P, B2, vol_scale=1.0, vib=VIB)
    echo_line(P, B2, chB)
    echo_line2(P, B2, chB)
    riser_at(P, 57, vol=28)

    # ---------------- P5 : breakdown (Dm Bb F A) ----------------
    P = pats[5]
    chBr = ['Dm', 'Bb', 'F', 'A']
    for b, c in enumerate(chBr):
        arp_bar(P, b, c, vol=24, mode='up', ch=5)
        if b >= 2:
            arp_bar(P, b, c, vol=12, mode='up', octave=12, ch=6, step=2)
        for h in range(0, 16, 2):
            P.note(b * 16 + h, 2, n('C-4'), I_HAT, 12 + (4 if h % 4 == 2 else 0))
        pad_bar(P, b, c, octave=24, vol=18, length=14)
    # shimmering chip-arpeggio chords for the first half of the breakdown
    chip_arp(P, 0, 16, n('D-4'), 0x37, ch=6, vol=13)
    chip_arp(P, 16, 16, n('Bb-3'), 0x47, ch=6, vol=13)
    bass_bar(P, 2, 'F', 'hold', vol=40)
    bass_bar(P, 3, 'A', 'hold', vol=40)
    for k in (0, 8):
        P.note(48 + k, 0, n('C-4'), I_KICK, 48)
    for i, r in enumerate([8, 10, 12, 13, 14, 15]):
        P.note(48 + r, 1, n('C-4'), I_SNARE, 22 + i * 5)
    lead(P, BRK, vol_scale=1.0, vib=0x73)
    riser_at(P, 57, vol=30)

    # ---------------- P6 : A3 ----------------
    P = pats[6]
    drums(P, [0, 1, 2, 3], style='full', kick_vol=56, snare_vol=58, hat_vol=26, crash_row=0)
    for b, c in enumerate(chA):
        bass_bar(P, b, c, '8th', vol=50)
        arp_bar(P, b, c, vol=29, mode='up', ch=5)
        arp_bar(P, b, c, vol=14, mode='up', octave=12, ch=6, step=1)
        pad_bar(P, b, c, octave=12, vol=12)
        stab_bar(P, b, c, vol=24)
    lead(P, A3, vol_scale=1.0, vib=VIB)
    echo_line(P, A3, chA)
    echo_line2(P, A3, chA)

    # ---------------- P7 : A4 ----------------
    P = pats[7]
    chords7 = ['Dm', 'Bb', 'C', 'A']
    drums(P, [0, 1, 2, 3], style='full2', kick_vol=56, snare_vol=58, hat_vol=26, fill_last=True, oh=True)
    for b, c in enumerate(chords7):
        bass_bar(P, b, c, 'drive', vol=50)
        arp_bar(P, b, c, vol=29, mode='updown', ch=5)
        arp_bar(P, b, c, vol=14, mode='up', octave=12, ch=6, step=2)
        pad_bar(P, b, c, octave=12, vol=12)
        stab_bar(P, b, c, vol=24, rows=(3, 7, 11, 15))
    lead(P, A4, vol_scale=1.0, vib=VIB)
    echo_line(P, A4, chords7)
    echo_line2(P, A4, chords7)
    riser_at(P, 57, vol=28)
    # clean choke on the very last row so the loop seam is click-free
    for c in (1, 3, 4, 5, 6, 8, 9, 10, 11):
        P.p.set(63, c, note=97 if c not in (1,) else 0, instr=0, vol=0, fx=0, param=0)
    P.p.set(63, 1, note=0, instr=0, vol=0, fx=0, param=0)
    return pats


def fix_boundaries(pats):
    for i, pat in enumerate(pats):
        nxt = pats[(i + 1) % len(pats)]
        for ch in range(NCH):
            last = None
            for r in range(pat.rows):
                nn = pat.p.data[r][ch][0]
                if nn and nn != 97:
                    last = r
            if last is None:
                continue
            nxt0 = nxt.p.data[0][ch][0]
            if nxt0 == 0:
                if not any(pat.p.data[r][ch][0] == 97 for r in range(last + 1, pat.rows)):
                    if 0 not in nxt.used[ch]:
                        nxt.off(0, ch)


def build(solo=None, out='/workspace/submission/tune.xm', verbose=True):
    pats = make_score()
    if solo is not None:
        for p in pats:
            for r in range(p.rows):
                for c in range(NCH):
                    if c != solo:
                        p.p.data[r][c] = (0, 0, 0, 0, 0)
    fix_boundaries(pats)
    m = X.Module('Crimson Register', channels=NCH, bpm=BPM, speed=SPEED, linear=True)
    m.patterns = [p.p for p in pats]
    m.instruments = INS
    m.order = list(range(NPAT))
    m.restart = 0
    m.save(out)
    if verbose:
        print('saved', out, os.path.getsize(out), 'bytes')
    return out


if __name__ == '__main__':
    build()
