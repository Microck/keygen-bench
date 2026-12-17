"""Keygen tune - final arrangement with FX and richer sections."""
import sys
sys.path.insert(0,'/workspace/work')
from build2 import build_instruments
from xmwrite import Pattern, write_xm
import numpy as np

BPM   = 140
SPEED = 6
RPB   = 24 // SPEED      # 4 rows per beat
BAR   = 4 * RPB          # 16 rows per bar
NCH   = 8
DRUM_NOTE = 77   # MIDI 77 -> XM byte 66 = the engine's reference note (rate 1.0)

CH_KICK, CH_SNARE, CH_HAT, CH_BASS = 0, 1, 2, 3
CH_LEAD, CH_PAD, CH_ARP,  CH_SUB    = 4, 5, 6, 7

I_KICK, I_SNARE, I_HAT, I_OHAT, I_CLAP = 1, 2, 3, 4, 5
I_BASS, I_SUB, I_PLUCK, I_LEAD, I_PAD  = 6, 7, 8, 9, 10
I_STAB, I_BELL, I_RISER, I_IMPACT      = 11, 12, 13, 14
I_WOOD, I_TOM, I_SINE, I_BRASS, I_SQUARE, I_DOWN = 15, 16, 17, 18, 19, 20

ROOTS  = [45, 41, 48, 43]          # A2 F2 C3 G2
CHORDS = [
    [57, 60, 64],   # Am
    [53, 57, 60],   # F
    [55, 60, 64],   # C
    [55, 59, 62],   # G
]

def s16(row): return row % BAR

# ---------------- drum patterns (16 sixteenths per bar) ----------------
KICK_PAT  = ["x..x..x...x..x...", "x..x..x...x..x...",
             "x..x..x...x..x...", "x..x..x.x.x.x.x.x"]
SNARE_PAT = ["....x.......x...", "....x.......x..x",
             "....x.......x...", "....x.......x.x."]
HAT_PAT   = ["x.x.x.x.x.x.x.x.", "x.x.x.x.x.x.x.x.",
             "x.x.x.x.x.x.x.x.", "x.x.x.x.x.x.x.xx"]
OHAT_PAT  = ["..............x.", "..............x.",
             "..............x.", "..............x."]
CLAP_PAT  = ["................", "................",
             "....x...........", "................"]

BASS_A = [(0,0),(3,0),(6,7),(8,0),(11,12),(14,7)]
BASS_B = [(0,0),(2,0),(3,7),(6,0),(8,12),(11,7),(14,0)]

MELODY_A = [
    (0,69,4),(4,72,4),(8,76,4),(12,72,4),
    (16,69,4),(20,65,4),(24,69,4),(28,72,4),
    (32,76,4),(36,79,4),(40,76,4),(44,72,4),
    (48,74,4),(52,71,4),(56,67,4),(60,69,8),
]
MELODY_B = [
    (0,81,4),(4,84,4),(8,88,4),(12,84,4),
    (16,81,4),(20,77,4),(24,81,4),(28,84,4),
    (32,88,4),(36,91,4),(40,88,4),(44,84,4),
    (48,86,4),(52,83,4),(56,79,4),(60,81,8),
]
# arp pattern: 16th-note arpeggio through the chord (up/down)
ARP_SEQ = [0,1,2,1, 0,1,2,1, 0,1,2,1, 0,1,2,1]

def make_bar(bar_index, section, fill=False, intro=False, fx=None, breakdown=False, outro=False, final=False):
    pat = Pattern(rows=BAR, channels=NCH)
    b = bar_index
    for row in range(BAR):
        s = s16(row)
        # ---------------- drums ----------------
        if intro:
            if s in (0, 8):
                pat.set(row, CH_KICK, note=DRUM_NOTE, ins=I_KICK)
            if s % 2 == 0:
                pat.set(row, CH_HAT, note=DRUM_NOTE, ins=I_HAT)
        elif outro:
            # sparse turnaround: kick on 1 and 3, hat on 8ths
            if s in (0, 8):
                pat.set(row, CH_KICK, note=DRUM_NOTE, ins=I_KICK)
            if s % 2 == 0 and not final:
                pat.set(row, CH_HAT, note=DRUM_NOTE, ins=I_HAT)
        elif breakdown:
            # breakdown: no drums at all - pad/bell/arp only
            pass
        else:
            if KICK_PAT[b][s] == 'x':
                pat.set(row, CH_KICK, note=DRUM_NOTE, ins=I_KICK)
            if SNARE_PAT[b][s] == 'x':
                pat.set(row, CH_SNARE, note=DRUM_NOTE, ins=I_SNARE)
            if HAT_PAT[b][s] == 'x':
                pat.set(row, CH_HAT, note=DRUM_NOTE, ins=I_HAT)
            if OHAT_PAT[b][s] == 'x':
                pat.set(row, CH_HAT, note=DRUM_NOTE, ins=I_OHAT)
            if CLAP_PAT[b][s] == 'x':
                pat.set(row, CH_SNARE, note=DRUM_NOTE, ins=I_CLAP)
        # ---------------- bass ----------------
        if breakdown or outro:
            if outro and s == 0:
                pat.set(row, CH_BASS, note=ROOTS[b], ins=I_BASS)
                if not final:
                    pat.set(row, CH_SUB, note=ROOTS[b] - 12, ins=I_SUB)
        elif not intro:
            line = BASS_A if (b % 2 == 0) else BASS_B
            for (ss, off) in line:
                if ss == s:
                    pat.set(row, CH_BASS, note=ROOTS[b] + off, ins=I_BASS)
            if s == 0 and not breakdown:
                pat.set(row, CH_SUB, note=ROOTS[b] - 12, ins=I_SUB)
        else:
            if s == 0:
                pat.set(row, CH_SUB, note=ROOTS[b], ins=I_SUB)
        # ---------------- pad ----------------
        if s == 0 and section >= 1 and not breakdown:
            for n in CHORDS[b]:
                pat.set(row, CH_PAD, note=n, ins=I_PAD)
        if s == BAR-1 and section >= 1:
            pat.cells[row][CH_PAD].fx = 0xE
            pat.cells[row][CH_PAD].fxp = 0xC5   # note cut (effect-only cell, no note)
        # ---------------- arp ----------------
        if section >= 1:
            chord = CHORDS[b]
            if breakdown:
                if s % 4 == 0:
                    idx = ARP_SEQ[s] % 3
                    pat.set(row, CH_ARP, note=chord[idx] + 12, ins=I_PLUCK)
            else:
                idx = ARP_SEQ[s] % 3
                oct_up = 12 if (section >= 3) else 0
                pat.set(row, CH_ARP, note=chord[idx] + 12 + oct_up, ins=I_PLUCK)
        # ---------------- lead ----------------
        if section >= 2:
            mel = MELODY_A if section == 2 else MELODY_B
            for (ro, note, ln) in mel:
                if ro // BAR == b and ro % BAR == row:
                    pat.set(row, CH_LEAD, note=note, ins=I_LEAD, fx=0xE, fxp=0xC5)
        # ---------------- section FX ----------------
        if fx == 'riser' and s == 0:
            pat.set(row, CH_LEAD, note=DRUM_NOTE, ins=I_RISER)
        if fx == 'impact' and s == 0:
            pat.set(row, CH_LEAD, note=DRUM_NOTE, ins=I_IMPACT)
        if fx == 'down' and s == 2:
            pat.set(row, CH_LEAD, note=DRUM_NOTE, ins=I_DOWN)
        if fx == 'bell' and s == 0:
            for n in CHORDS[b]:
                pat.set(row, CH_ARP, note=n + 24, ins=I_BELL, fx=0xE, fxp=0xC6)
    if fill:
        for k, row in enumerate(range(BAR-4, BAR)):
            pat.set(row, CH_SNARE, note=DRUM_NOTE, ins=(I_SNARE if k % 2 == 0 else I_TOM))
    return pat

def build_all():
    pats = []; orders = []
    def add(pat):
        pats.append(pat); orders.append(len(pats)-1)
    # ---- intro: 4 bars that build up ----
    add(make_bar(0, 0, intro=True))                 # kick + hats only
    add(make_bar(1, 0, intro=True))                 # + sub bass
    add(make_bar(2, 1))                             # + pad + arp + full drums
    add(make_bar(3, 1, fx='riser'))                 # + riser into the drop
    # ---- main A: 4 bars with lead (impact on the drop) ----
    for b in range(4):
        add(make_bar(b, 2, fx=('impact' if b==0 else None)))
    # ---- main A repeat with fill + impact on the last bar ----
    for b in range(4):
        add(make_bar(b, 2, fill=(b==3), fx=('impact' if b==3 else None)))
    # ---- breakdown: 2 bars, pad+arp+bell, drums stripped ----
    add(make_bar(0, 1, fx='bell', breakdown=True))
    add(make_bar(1, 1, fx='bell', breakdown=True))
    # ---- main B: 4 bars, lead octave up + arp octave up (impact on the drop) ----
    for b in range(4):
        add(make_bar(b, 3, fx=('impact' if b==0 else None)))
    # ---- main B repeat with fill + impact on the last bar ----
    for b in range(4):
        add(make_bar(b, 3, fill=(b==3), fx=('impact' if b==3 else None)))
    # ---- outro: 2 bars, groove with lead, downlifter at the end ----
    add(make_bar(2, 2))                       # C bar
    add(make_bar(3, 0, fx='down', outro=True)) # G bar, sparse -> loops back to Am
    # ---- final turnaround bar: sparse, ends near silence for a clean loop ----
    add(make_bar(3, 0, fx='down', outro=True, final=True))
    return pats, orders

if __name__ == "__main__":
    pats, orders = build_all()
    print("patterns:", len(pats), "orders:", len(orders))
    ins = build_instruments()
    write_xm('/workspace/work/tune_draft.xm', "Keygen Tune", pats, ins, orders,
             bpm=BPM, speed=SPEED, channels=NCH)
    total_rows = len(orders) * BAR
    print("total rows:", total_rows, "duration:", round(total_rows * SPEED * 2.5 / BPM, 2), "s")
