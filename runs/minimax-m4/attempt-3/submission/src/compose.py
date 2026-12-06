"""SKELETON KEY - an original keygen tune (A minor, 140 BPM, 12 channels).

Builds /workspace/submission/tune.xm from synthesised 8-bit samples and
tracker pattern data.
"""
import os
import sys
import numpy as np
from xm import Song, Sample, note_num, write_xm
import synth

BPM, SPEED, NCH = 140, 6, 12
KICK, SNARE, HAT, BASS, ARP, PAD, STAB, LEAD, HARM, ECHO, FX, BELL = range(12)
ROWS = 64
ROW = 2.5 / BPM * SPEED          # seconds per row


def n(name):
    return note_num(name)


# ------------------------------------------------------------------ samples
def build_instruments(song):
    A = song.add
    sr24 = synth.tr(24)          # 31544 Hz
    A('kick', Sample(synth.make_kick(), 'kick', *synth.relfine(sr24, 49), pan=128, bits=8))
    A('snare', Sample(synth.make_snare(), 'snare', *synth.relfine(sr24, 49), pan=128, bits=8))
    A('hatc', Sample(synth.make_hat(0.014, 0.07), 'hat closed', *synth.relfine(sr24, 49), pan=150, bits=8))
    A('hato', Sample(synth.make_hat(0.10, 0.40), 'hat open', *synth.relfine(sr24, 49), pan=150, bits=8))
    A('crash', Sample(synth.make_crash(), 'crash', *synth.relfine(sr24, 49), pan=120, bits=8))
    A('tom', Sample(synth.make_tom(), 'tom', *synth.relfine(sr24, 46), pan=110, bits=8))

    d, _ = synth.make_bass()
    A('bass', Sample(d, 'bass', *synth.relfine(22050, 25, 0.5), pan=128, bits=8))
    A('basshi', Sample(d, 'bass hi', *synth.relfine(22050, 37, 0.5), pan=128, bits=8))

    d = synth.make_arp()
    A('arp', Sample(d, 'chip arp', *synth.relfine(synth.tr(25), 61, -6.0), pan=58, bits=8))

    for nm, freqs in (('padmin', [220.0, 261.63, 329.63]), ('padmaj', [220.0, 277.18, 329.63])):
        d = synth.make_pad_oneshot(freqs)
        A(nm, Sample(d, nm, *synth.relfine(22050, 46, 0.0), pan=128, bits=8))

    d = synth.make_stab()
    A('stab', Sample(d, 'stab', *synth.relfine(22050, 49, 5.7), pan=198, bits=8))

    # The 'hi' variants (used from C-6 upwards, i.e. played up to ~3x faster)
    # are darker so that nothing in the sample folds back when the tracker
    # resamples them above the output rate.
    for nm, kw, kwhi, pan in (('lead', dict(), dict(fc_sus=2800.0, fc_atk=5200.0), 122),
                              ('leadecho', dict(fc_sus=2300.0, fc_atk=4200.0, sub=0.1),
                               dict(fc_sus=1900.0, fc_atk=3200.0, sub=0.1), 64)):
        for suffix, k, note in (('', kw, 61), ('hi', kwhi, 73)):
            d = synth.make_lead_oneshot(**k)
            A(nm + suffix, Sample(d, nm + suffix, *synth.relfine(synth.tr(25), note, -6.0), pan=pan, bits=8))
    for suffix, k, note in (('', dict(), 61), ('hi', dict(fc_sus=1700.0, fc_atk=3600.0), 73)):
        d = synth.make_lead2_oneshot(**k)
        A('lead2' + suffix, Sample(d, 'harmony' + suffix, *synth.relfine(synth.tr(25), note, -6.0), pan=186, bits=8))

    d = synth.make_bell()
    A('bell', Sample(d, 'bell', *synth.relfine(22050, 61, 0.0), pan=176, bits=8))

    d = synth.make_riser(64 * SPEED * 2.5 / BPM)
    A('riser', Sample(d, 'riser', *synth.relfine(synth.tr(12), 49), pan=128, bits=8))
    cr = synth.make_crash()
    cut = int(1.2 * sr24)                      # 1.2 s reverse swell (~11 rows)
    rv = synth.fade(cr[-cut:][::-1].copy(), int(0.05 * sr24), int(0.004 * sr24))
    A('revcrash', Sample(rv, 'reverse crash', *synth.relfine(sr24, 49), pan=128, bits=8))


# ------------------------------------------------------------------ harmony
CH = {
    'Am': dict(bass='a1', arp=['a3', 'c4', 'e4', 'a4', 'c5', 'e5', 'a4', 'e4'],
               arpB=['a3', 'e4', 'a4', 'c5', 'e5', 'c5', 'a4', 'e4'],
               pad=('padmin', 'a3'), stab=('a4', 3, 7), pcs=(9, 0, 4)),
    'F': dict(bass='f2', arp=['f3', 'a3', 'c4', 'f4', 'a4', 'c5', 'f4', 'c4'],
              arpB=['f3', 'c4', 'f4', 'a4', 'c5', 'a4', 'f4', 'c4'],
              pad=('padmaj', 'f3'), stab=('f4', 4, 7), pcs=(5, 9, 0)),
    'C': dict(bass='c2', arp=['c3', 'e3', 'g3', 'c4', 'e4', 'g4', 'c4', 'g3'],
              arpB=['c3', 'g3', 'c4', 'e4', 'g4', 'e4', 'c4', 'g3'],
              pad=('padmaj', 'c4'), stab=('g4', 5, 9), pcs=(0, 4, 7)),
    'G': dict(bass='g1', arp=['g3', 'b3', 'd4', 'g4', 'b4', 'd5', 'g4', 'd4'],
              arpB=['g3', 'd4', 'g4', 'b4', 'd5', 'b4', 'g4', 'd4'],
              pad=('padmaj', 'g3'), stab=('g4', 4, 7), pcs=(7, 11, 2)),
    'E': dict(bass='e2', arp=['e3', 'g#3', 'b3', 'e4', 'g#4', 'b4', 'e4', 'b3'],
              arpB=['e3', 'b3', 'e4', 'g#4', 'b4', 'g#4', 'e4', 'b3'],
              pad=('padmaj', 'e3'), stab=('e4', 4, 7), pcs=(4, 8, 11)),
    'Dm': dict(bass='d2', arp=['d3', 'f3', 'a3', 'd4', 'f4', 'a4', 'd4', 'a3'],
               arpB=['d3', 'a3', 'd4', 'f4', 'a4', 'f4', 'd4', 'a3'],
               pad=('padmin', 'd4'), stab=('d4', 3, 7), pcs=(2, 5, 9)),
}
SCALE_MIN = [9, 11, 0, 2, 4, 5, 7]
SCALE_E = [4, 6, 8, 9, 11, 1, 2]      # E major: thirds below E/D/B/G# are C#/B/G#/E


def third_below(note, chord):
    sc = SCALE_E if chord == 'E' else SCALE_MIN
    notes = [x for x in range(1, 97) if (x - 1) % 12 in sc]
    if note in notes:
        i = notes.index(note)
    else:
        i = int(np.argmin([abs(x - note) for x in notes]))
    return notes[max(0, i - 2)]


def chord_below(note, chord):
    pcs = CH[chord]['pcs']
    cands = [x for x in range(note - 9, note - 2) if (x - 1) % 12 in pcs]
    if not cands:
        return note - 12
    def pri(x):
        d = note - x
        return {3: 0, 4: 0, 5: 1, 7: 1, 8: 2, 9: 2, 6: 3}.get(d, 4)
    return sorted(cands, key=lambda x: (pri(x), -x))[0]


# ------------------------------------------------------------------ helpers
def parse_bars(text):
    """'a . . . | b . . .' -> list of bars, each a list of tokens."""
    toks = [t for t in text.split() if t != '|']
    assert len(toks) % 16 == 0, (len(toks), text)
    return [toks[i:i + 16] for i in range(0, len(toks), 16)]


class Composer:
    def __init__(self, song):
        self.s = song
        self.lead_notes = {}     # pat -> list of (row, note, len)
        self.bell_notes = {}

    def drums(self, pat, kicks, snares, hats, vol=(50, 42, 22), sn_vol=None, kick_vol=None):
        s = self.s
        P = s.patterns[pat]
        for nm, lst in (('kick', kicks), ('snare', snares), ('hat', hats)):
            assert len(lst) == 4 and all(len(x) == 16 for x in lst), (nm, lst)
        for b in range(4):
            for i in range(16):
                r = b * 16 + i
                k = kicks[b][i]
                if k == 'k':
                    P.set(r, KICK, note=49, ins=s.ins('kick'), vol=kick_vol or vol[0])
                elif k == 't':
                    P.set(r, KICK, note=46, ins=s.ins('tom'), vol=40)
                sn = snares[b][i]
                if sn == 's':
                    v = sn_vol[b][i] if sn_vol else vol[1]
                    P.set(r, SNARE, note=49, ins=s.ins('snare'), vol=v)
                elif sn == 't':
                    P.set(r, SNARE, note=41, ins=s.ins('tom'), vol=40)
                elif sn == 'T':
                    P.set(r, SNARE, note=36, ins=s.ins('tom'), vol=42)
                h = hats[b][i]
                if h == 'h':
                    v = 22 if i % 4 == 0 else (19 if i % 2 == 0 else 12)
                    if vol[2] != 22:
                        v = int(v * vol[2] / 22)
                    P.set(r, HAT, note=49, ins=s.ins('hatc'), vol=v)
                elif h == 'o':
                    P.set(r, HAT, note=49, ins=s.ins('hato'), vol=21)

    def bass(self, pat, chords, pattern, vol=40, bar0=0):
        s = self.s
        P = s.patterns[pat]
        assert len(pattern) == 16, pattern
        for b, ch in enumerate(chords):
            root = n(CH[ch]['bass'])
            for i in range(16):
                c = pattern[i]
                if c == '.':
                    continue
                note = root if c == 'R' else root + 12
                ins = 'bass' if note < 37 else 'basshi'
                v = vol if i % 4 == 0 else vol - 3
                P.set((bar0 + b) * 16 + i, BASS, note=note, ins=s.ins(ins), vol=v)

    def arp(self, pat, chords, shape='A', vol=20, eighths=False, ramp=None, bar0=0):
        s = self.s
        P = s.patterns[pat]
        key = 'arp' if shape == 'A' else 'arpB'
        for b, ch in enumerate(chords):
            lst = CH[ch][key]
            for i in range(16):
                if eighths and i % 2:
                    continue
                r = (bar0 + b) * 16 + i
                v = vol + (3 if i % 4 == 0 else (0 if i % 2 == 0 else -4))
                if ramp:
                    v = int(round(v * ramp(r)))
                P.set(r, ARP, note=n(lst[i % 8]), ins=s.ins('arp'), vol=max(1, min(64, v)))

    def pad(self, pat, chords, vol=24, ramp=None, bar0=0):
        s = self.s
        P = s.patterns[pat]
        for b, ch in enumerate(chords):
            nm, note = CH[ch]['pad']
            v = vol if not ramp else int(round(vol * ramp(b * 16)))
            P.set((bar0 + b) * 16, PAD, note=n(note), ins=s.ins(nm), vol=v)

    def stab(self, pat, chords, steps, vol=20, bar0=0):
        s = self.s
        P = s.patterns[pat]
        for b, ch in enumerate(chords):
            nm, x, y = CH[ch]['stab']
            for st in steps:
                r = (bar0 + b) * 16 + st
                P.set(r, STAB, note=n(nm), ins=s.ins('stab'), vol=vol, eff=0, param=x * 16 + y)
                P.set(r + 1, STAB, eff=0, param=x * 16 + y)

    def lead(self, pat, text, vol=38, ch=LEAD, inst='lead', vib=True, octave=0, record=None):
        """Write a melody; returns list of (row, note, length)."""
        s = self.s
        P = s.patterns[pat]
        bars = parse_bars(text)
        out = []
        for b, toks in enumerate(bars):
            for i, t in enumerate(toks):
                r = b * 16 + i
                if t in ('.', '-', '='):
                    continue
                note = n(t) + octave
                if ch == LEAD:
                    ins = inst + ('hi' if note >= 73 else '')
                else:
                    ins = inst
                P.set(r, ch, note=note, ins=s.ins(ins), vol=vol)
                # length: until next token that is not '-' or '.'
                ln = 1
                j = i + 1
                while j < 16 and toks[j] in ('.', '-'):
                    ln += 1
                    j += 1
                out.append((r, note, ln))
                if vib and ln >= 4:
                    for rr in range(r + 2, r + ln):
                        if rr < ROWS:
                            P.set(rr, ch, eff=4, param=0x51 if rr < r + 4 else 0x52)
        if record is not None:
            record[pat] = out
        return out

    def harmony(self, pat, notes, chords, mode='third', vol=24):
        s = self.s
        P = s.patterns[pat]
        for (r, note, ln) in notes:
            ch = chords[r // 16]
            hn = third_below(note, ch) if mode == 'third' else chord_below(note, ch)
            ins = 'lead2' + ('hi' if hn >= 73 else '')
            P.set(r, HARM, note=hn, ins=s.ins(ins), vol=vol)
        return [(r, hn, ln) for (r, note, ln) in notes for hn in [0]]

    def echo(self, pat, notes, inst='leadecho', vol=15, delay=3, minlen=2):
        s = self.s
        P = s.patterns[pat]
        used = set()
        for (r, note, ln) in notes:
            if ln < minlen:
                continue
            tr = r + delay
            if tr >= ROWS or tr in used:
                continue
            if P.get(tr, ECHO)[0] != 0:
                continue
            # do not let an echo be chopped off at the pattern end
            base = 1.7 if inst.startswith('lead') else 1.1
            dur = base * 2.0 ** (-(note - 61) / 12.0) / ROW
            if tr + dur > ROWS - 0.2:
                continue
            used.add(tr)
            if inst == 'leadecho':
                ins = inst + ('hi' if note >= 73 else '')
            else:
                ins = inst
            P.set(tr, ECHO, note=note, ins=s.ins(ins), vol=vol)

    def bell_double(self, pat, notes, vol=17, maxnote=70):
        s = self.s
        P = s.patterns[pat]
        for (r, note, ln) in notes:
            if note <= maxnote:
                P.set(r, BELL, note=note + 12, ins=s.ins('bell'), vol=vol)

    def fx(self, pat, row, name, vol=24, ch=FX, note=49):
        self.s.patterns[pat].set(row, ch, note=note, ins=self.s.ins(name), vol=vol)


def bars(lst):
    return [x.replace(' | ', '') for x in lst]


def R(text):
    return parse_bars(text)


# ------------------------------------------------------------------ the song
def build():
    song = Song(channels=NCH, rows=ROWS)
    build_instruments(song)
    C = Composer(song)
    order = []

    def new():
        p = song.new_pattern()
        order.append(p)
        return p

    def rep(t, n=4):
        return [t] * n

    # ---- melodies (16 steps per bar)
    A = bars([
        "e5 . . e5 . d5 c5 . . a4 . . c5 . d5 .",
        "f5 . . f5 . e5 c5 . . a4 . . . . . .",
        "g5 . . g5 . e5 d5 . . c5 . . e5 . g5 .",
        "d5 . . d5 . b4 g4 . . b4 . . d5 . . .",
        "e5 . . e5 . d5 c5 . . a4 . . c5 . e5 .",
        "a5 . . a5 . g5 f5 . . e5 . . c5 . . .",
        "g5 . . g5 . e5 d5 . . c5 . . e5 . g5 .",
        "b5 . . a5 . g5 d5 . . g5 . . b5 . d6 ."])
    B = bars([
        "a5 . . . . . g5 . f5 . . . c5 . . .",
        "b5 . . . . . a5 . g5 . . . d5 . . .",
        "c6 . . . . . b5 . a5 . . . e5 . . .",
        "g5 . . . . . e5 . g5 . . . c6 . . .",
        "a5 . . . . . g5 . f5 . . . a5 . . .",
        "b5 . . . . . c6 . d6 . . . b5 . . .",
        "e6 . . . . . d6 . b5 . . . g#5 . . .",
        "b5 . . . . . . . e6 . . . . . . ."])
    B2 = B[:7] + ["b5 . . . e6 . . . g#6 . . . . . . ."]
    K = bars([
        "a5 . . . . . f5 . . . d5 . . . . .",
        "e5 . . . . . c5 . . . a4 . . . . .",
        "f5 . . . . . a5 . . . c6 . . . . .",
        "b5 . . . . . g#5 . . . e5 . . . . .",
        "d6 . . . . . a5 . . . f5 . . . . .",
        "c6 . . . . . a5 . . . e5 . . . . .",
        "f5 . . . . . a5 . . . c6 . . . d6 .",
        "e6 . . . . . . . b5 . . . g#5 . . ."])
    V = bars([
        "e5 . . e5 . d5 c5 . . a4 . . c5 . e5 .",
        "a5 . . a5 . g5 f5 . . e5 . . c5 . . .",
        "f5 . . . . . e5 . d5 . . . a4 . . .",
        "e5 . . . g#5 . . . b5 . . . e6 . . ."])
    O = bars([
        "d5 . . . f5 . . . a5 . . . d6 . . .",
        "c6 . . . a5 . . . f5 . . . a5 . . .",
        "b5 . . . d6 . . . g6 . . . . . . .",
        "e5 . . . . . . . . . . . . . . ."])
    BELLPAT = {'Am': "e6 . c6 . a5 . c6 . e6 . c6 . a5 . c6 .",
            'F': "f6 . c6 . a5 . c6 . f6 . c6 . a5 . c6 .",
            'C': "g6 . e6 . c6 . e6 . g6 . e6 . c6 . e6 .",
            'G': "g6 . d6 . b5 . d6 . g6 . d6 . b5 . d6 .",
            'Dm': "f6 . d6 . a5 . d6 . f6 . d6 . a5 . d6 .",
            'E': "e6 . b5 . g#5 . b5 . e6 . b5 . g#5 . b5 ."}

    # ---- drum grooves
    kv = ["k.....k.k.......", "k.....k.k.....k.", "k.....k.k.......", "k.....k.k.....k."]
    sv = ["....s.......s..."] * 4
    hv = ["h.hhh.hhh.hhh.hh"] * 4
    k2 = ["k..k..k.k..k..k.", "k..k..k.k..k..k.", "k..k..k.k..k..k.", "k..k..k.k.k.k.k."]
    h2 = ["hhhhhhhhhhhhhhhh"] * 4
    kc = ["k...k...k...k..."] * 4
    hc = ["hhohhhohhhohhhoh"] * 4          # 16th hats with open hat on the off-beat

    def ramp(r, r0, r1, v0, v1):
        return v0 + (v1 - v0) * (r - r0) / float(r1 - r0)

    # ================= P0: intro A (arp + pad + bell states the theme)
    p = new()
    ch = ['Am', 'F', 'C', 'G']
    C.arp(p, ch, 'A', 20, ramp=lambda r: ramp(r, 0, 63, 0.45, 1.0))
    C.pad(p, ch, 24, ramp=lambda r: ramp(r, 0, 63, 0.45, 1.0))
    C.drums(p, rep("................"), rep("................"), rep("................"))
    C.fx(p, 0, 'kick', 44, ch=KICK)
    C.fx(p, 0, 'crash', 26, ch=FX)
    bn = C.lead(p, " | ".join(A[0:4]), vol=20, ch=BELL, inst='bell', vib=False)
    C.echo(p, bn, inst='bell', vol=10)

    # ================= P1: intro B (build)
    p = new()
    C.drums(p, ["k...k...k...k...", "k...k...k...k...", "k...k...k...k...", "k...k...k......."],
            ["................", "................", "................", "s...s...s.s.ssss"],
            ["h.h.h.h.h.h.h.h.", "h.h.h.h.h.h.h.h.", "h.h.h.h.h.h.h.h.", "h.h.h.h........."],
            sn_vol=[[0] * 16, [0] * 16, [0] * 16, [int(ramp(i, 0, 15, 16, 42)) for i in range(16)]])
    C.bass(p, ch[:2], "R...R...R...R...", 34)
    C.bass(p, ch[2:], "R.R.R.R.R.R.R.R.", 38, bar0=2)
    C.arp(p, ch, 'A', 21, ramp=lambda r: ramp(r, 0, 63, 0.9, 1.15))
    C.pad(p, ch, 24)
    bn = C.lead(p, " | ".join(A[4:8]), vol=22, ch=BELL, inst='bell', vib=False)
    C.echo(p, bn, inst='bell', vol=11)
    for r in range(58, 64):                      # fade the bell before the verse downbeat
        song.patterns[p].set(r, BELL, vol=int(round(22 * (63 - r) / 5.0)))
    C.fx(p, 32, 'riser', 24)
    C.fx(p, 52, 'revcrash', 22, ch=HAT)

    # ================= P2-P5: verse 1
    vch = ['Am', 'F', 'C', 'G'] * 4
    for k in range(4):
        p = new()
        C.drums(p, kv, sv, hv)
        C.bass(p, vch[k * 4:(k + 1) * 4], "R.O.R.O.R.O.R.O.", 40)
        C.arp(p, vch[k * 4:(k + 1) * 4], 'A', 20)
        C.pad(p, vch[k * 4:(k + 1) * 4], 22)
        C.stab(p, vch[k * 4:(k + 1) * 4], (3, 6, 11, 14), 19)
        if k % 2 == 0:
            C.fx(p, 0, 'crash', 26)
        if k == 3:                               # pickup fill into the chorus
            for i, v in ((13, 26), (14, 30), (15, 34)):
                song.patterns[p].set(48 + i, SNARE, note=49, ins=song.ins('snare'), vol=v)
        if k < 2:
            ln = C.lead(p, " | ".join(A[k * 4:(k + 1) * 4]), 38)
        else:
            ln = C.lead(p, " | ".join(A[4:8]), 38)
        if k == 3:
            C.harmony(p, ln, vch[12:16], 'chord', 23)
        C.echo(p, ln, vol=15)

    # ================= P6-P9: chorus 1
    cch = ['F', 'G', 'Am', 'C', 'F', 'G', 'E', 'E']
    for k in range(4):
        p = new()
        chs = cch[(k % 2) * 4:(k % 2) * 4 + 4]
        last = (k == 3)
        C.drums(p, kc, ["....s.......s...", "....s.......s...", "....s.......s...", "....s...s.s.ssss" if last else "....s.......s..."],
                hc, vol=(52, 46, 22))
        C.bass(p, chs, "..RR..O...RR..O.", 46)
        C.arp(p, chs, 'B', 19)
        C.pad(p, chs, 31)
        C.stab(p, chs, (2, 6, 10, 14), 26)
        if k % 2 == 0:
            C.fx(p, 0, 'crash', 30)
        ln = C.lead(p, " | ".join((B2 if last else B)[(k % 2) * 4:(k % 2) * 4 + 4]), 44)
        C.harmony(p, ln, chs, 'third', 28)
        C.echo(p, ln, vol=15)

    # ================= P10-P11: break
    bch = ['Dm', 'Am', 'F', 'E', 'Dm', 'Am', 'F', 'E']
    for k in range(2):
        p = new()
        chs = bch[k * 4:(k + 1) * 4]
        if k == 0:
            C.drums(p, rep("................"), rep("................"), rep("h...h...h...h..."), vol=(50, 42, 14))
            C.fx(p, 0, 'kick', 46, ch=KICK)
            C.fx(p, 0, 'crash', 26)
            C.bass(p, chs, "R.......R.......", 36)
            C.arp(p, chs, 'A', 17, eighths=True)
            C.pad(p, chs, 27)
        else:
            C.drums(p, ["................", "................", "k...k...k...k...", "k...k...k.k.k.k."],
                    ["................", "................", "s.s.s.s.s.s.s.s.", "ssssssssssssssss"],
                    ["h...h...h...h...", "h...h...h...h...", "h.h.h.h.h.h.h.h.", "................"],
                    sn_vol=[[0] * 16, [0] * 16, [int(ramp(i, 0, 15, 12, 26)) for i in range(16)],
                            [int(ramp(i, 0, 15, 24, 44)) for i in range(16)]])
            C.bass(p, chs[:2], "R.......R.......", 36)
            C.bass(p, chs[2:], "R.R.R.R.R.R.R.R.", 38, bar0=2)
            C.arp(p, chs[:2], 'A', 18, eighths=True)
            C.arp(p, chs[2:], 'A', 21, bar0=2)
            C.pad(p, chs, 27)
            C.fx(p, 32, 'riser', 24)
            C.fx(p, 52, 'revcrash', 22, ch=HAT)
        ln = C.lead(p, " | ".join(K[k * 4:(k + 1) * 4]), 33)
        C.echo(p, ln, vol=14)

    # ================= P12-P15: verse 2
    v2 = ['Am', 'F', 'C', 'G', 'Am', 'F', 'C', 'G', 'Am', 'F', 'C', 'G', 'Am', 'F', 'Dm', 'E']
    for k in range(4):
        p = new()
        chs = v2[k * 4:(k + 1) * 4]
        last = (k == 3)
        C.drums(p, k2, ["....s.......s...", "....s.......s...", "....s.......s...", "....s...s.s.ssss" if last else "....s.......s.ss"], h2)
        C.bass(p, chs, "R.RO.RO.R.RO.RO.", 40)
        C.arp(p, chs, 'A', 20)
        C.pad(p, chs, 22)
        C.stab(p, chs, (3, 6, 11, 14), 19)
        if k % 2 == 0:
            C.fx(p, 0, 'crash', 26)
        if k < 2:
            ln = C.lead(p, " | ".join(A[k * 4:(k + 1) * 4]), 38)
        elif k == 2:
            ln = C.lead(p, " | ".join(A[4:8]), 38)
        else:
            ln = C.lead(p, " | ".join(V), 38)
            C.fx(p, 32, 'riser', 22)
        C.harmony(p, ln, chs, 'chord', 23)
        C.echo(p, ln, vol=14)
        if k >= 2:
            C.lead(p, " | ".join(BELLPAT[c] for c in chs), vol=12, ch=BELL, inst='bell', vib=False)

    # ================= P16-P19: chorus 2 (bell doubles the hook)
    for k in range(4):
        p = new()
        chs = cch[(k % 2) * 4:(k % 2) * 4 + 4]
        last = (k == 3)
        C.drums(p, kc, ["....s.......s...", "....s.......s...", "....s.......s...", "....s...s.s.ssss" if last else "....s.......s..."],
                hc, vol=(52, 46, 22))
        C.bass(p, chs, "..RR..O...RR..O.", 46)
        C.arp(p, chs, 'B', 19)
        C.pad(p, chs, 31)
        C.stab(p, chs, (2, 6, 10, 14), 26)
        if k % 2 == 0:
            C.fx(p, 0, 'crash', 30)
        ln = C.lead(p, " | ".join(B[(k % 2) * 4:(k % 2) * 4 + 4]), 44)
        C.harmony(p, ln, chs, 'third', 28)
        C.echo(p, ln, vol=14)
        C.bell_double(p, ln, 18)
        if last:                                   # tom fill into the outro
            for st, nt, v in ((8, 46, 40), (10, 41, 42), (13, 41, 40), (14, 39, 42), (15, 36, 44)):
                song.patterns[p].set(48 + st, SNARE, note=nt, ins=song.ins('tom'), vol=v)

    # ================= P20: outro / turnaround into the loop
    p = new()
    chs = ['Dm', 'F', 'G', 'E']
    C.drums(p, ["k...k...k...k...", "k...k...k...k...", "k...k...k...k...", "k...k...k......."],
            ["....s.......s...", "....s.......s...", "s.s.s.s.s.s.s.s.", "ssssssss........"],
            ["..o...o...o...o.", "..o...o...o...o.", "..o...o...o...o.", "................"],
            sn_vol=[[0] * 16, [0] * 16, [int(ramp(i, 0, 15, 20, 30)) for i in range(16)],
                    [int(ramp(i, 0, 7, 32, 46)) + 0 * i for i in range(16)]])
    C.bass(p, chs[:3], "R.R.R.R.R.R.R.R.", 40)
    C.bass(p, chs[3:], "R.R.R.R.........", 40, bar0=3)
    C.arp(p, chs[:3], 'B', 20, ramp=lambda r: ramp(r, 0, 47, 0.9, 1.2))
    C.arp(p, chs[3:], 'B', 24, bar0=3)
    P = song.patterns[p]
    for r in range(56, 64):                      # the arp stops half a bar early
        P.cells[r][ARP] = (0, 0, 0, 0, 0)
    C.pad(p, chs, 26)
    for r in range(52, 64):                      # fade the last chord out before the loop
        P.set(r, PAD, vol=int(round(26 * max(0.0, (60 - r) / 8.0))))
    C.fx(p, 0, 'crash', 28)
    ln = C.lead(p, " | ".join(O), 38)
    C.harmony(p, ln, chs, 'third', 23)
    C.echo(p, ln, vol=14)
    C.fx(p, 32, 'riser', 24)
    C.fx(p, 52, 'revcrash', 22, ch=HAT)

    return song, order


# Final mix: per-channel gain applied to every volume-column value.
MIX = {KICK: 0.49, SNARE: 0.66, HAT: 1.25, BASS: 0.37, ARP: 0.70, PAD: 0.58,
       STAB: 1.15, LEAD: 1.10, HARM: 0.55, ECHO: 0.62, FX: 0.64, BELL: 0.70}


def apply_mix(song):
    for p in song.patterns:
        for r in range(p.rows):
            for c in range(p.channels):
                n, i, v, e, par = p.cells[r][c]
                if v >= 0x10:
                    vol = min(64, int(round((v - 0x10) * MIX[c])))
                    p.cells[r][c] = (n, i, 0x10 + vol, e, par)


def main(out='/workspace/submission/tune.xm'):
    song, order = build()
    apply_mix(song)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    size = write_xm(out, 'SKELETON KEY', BPM, SPEED, song.patterns, order, song.instruments,
                    loop_start=0, tracker='FastTracker v2.00', pad16=False)
    print('wrote', out, size, 'bytes;', len(song.patterns), 'patterns,', len(song.instruments), 'instruments')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/workspace/submission/tune.xm')
