"""Compose and export SERIAL DREAMS as a FastTracker II module (XM)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from xm import Module, Pattern, Sample, Instrument, n2num, num2name
import synth, synth2
from score import *

BPM, SPEED, ROWS, NCH = 100, 4, 64, 16   # FT2 tick = 2.5/BPM s -> 150 musical BPM at speed 4
NATIVE_FT = -27

(C_KICK, C_SNARE, C_HAT, C_OHAT, C_BASS, C_LEAD, C_HARM, C_ARPL, C_ARPR,
 C_PAD1, C_PAD2, C_PAD3, C_BELL, C_PERC, C_FX, C_SUB) = range(16)
(I_KICK, I_SNARE, I_CHAT, I_OHAT, I_CRASH, I_TOM, I_BASS, I_LEAD, I_LEADHI, I_HARM,
 I_PLUCK, I_PLUCK2, I_PADL, I_PADC, I_PADR, I_BELL, I_CHIP, I_RISER, I_REVCRASH, I_CLAP, I_SUBDROP) = range(1, 22)

NOTE_PC = {n: i for i, n in enumerate(['C-', 'C#', 'D-', 'D#', 'E-', 'F-', 'F#', 'G-', 'G#', 'A-', 'A#', 'B-'])}

# Per-instrument mix gain. FT2's volume-column "set volume" replaces the sample volume,
# so the gain is applied to every note's volume column value (and mirrored in the sample volume).
GAIN = {I_KICK: 0.50, I_SNARE: 0.63, I_CHAT: 1.25, I_OHAT: 0.90, I_CRASH: 0.64, I_TOM: 0.57,
        I_BASS: 0.46, I_LEAD: 0.73, I_LEADHI: 0.73, I_HARM: 0.52, I_PLUCK: 0.75, I_PLUCK2: 0.81,
        I_PADL: 0.60, I_PADC: 0.60, I_PADR: 0.60, I_BELL: 0.64, I_CHIP: 0.64, I_RISER: 0.70,
        I_REVCRASH: 0.69, I_CLAP: 0.50, I_SUBDROP: 0.73}


def vbyte(v):
    """Volume column byte for a 0..64 volume; None -> no volume command."""
    return 0 if v is None else 0x10 + max(0, min(64, int(v)))


def parse_bars(bars):
    out = []
    for bi, b in enumerate(bars):
        tot = 0
        for tk in b.split():
            if ':' in tk:
                nm, ln = tk.split(':')
            else:
                nm, ln = tk, '1'
            ln = int(ln)
            out.append((None if nm == '-' else nm, ln))
            tot += ln
        assert tot == 16, 'bar %d sums to %d: %s' % (bi, tot, b)
    return out


def transpose(bars, semis):
    out = []
    for b in bars:
        toks = []
        for tk in b.split():
            if ':' in tk:
                nm, ln = tk.split(':')
            else:
                nm, ln = tk, '1'
            if nm == '-':
                toks.append('-:%s' % ln)
            else:
                toks.append('%s:%s' % (num2name(n2num(nm) + semis), ln))
        out.append(' '.join(toks))
    return out


class Arr:
    def __init__(self):
        self.p = Pattern(ROWS, NCH)

    def note(self, ch, row, note, inst, vol=None, eff=0, param=0):
        if 0 <= row < ROWS:
            if vol is not None:
                vol = min(64, int(round(vol * GAIN.get(inst, 1.0))))
            self.p.set(row, ch, note, inst, vbyte(vol), eff, param)

    def line(self, ch, bars, inst_fn, vol=64, release=2, start=0, hold_last=False):
        """Write a melody (list of bar strings) with key-offs before rests."""
        seq = parse_bars(bars)
        r = start
        for i, (nm, ln) in enumerate(seq):
            if nm is not None:
                n = n2num(nm)
                v = vol if (r % 16 == 0 or ln >= 4) else vol - 5
                self.note(ch, r, n, inst_fn(n), v)
                nxt = seq[i + 1][0] if i + 1 < len(seq) else None
                if hold_last and i == len(seq) - 1:
                    nxt = nm
                if nxt is None and release:
                    ko = r + max(1, ln - release)
                    if ko < ROWS:
                        self.note(ch, ko, '===', inst_fn(n))
            r += ln
        assert r == start + 16 * len(bars), r


# ------------------------------------------------------------------ harmony
def chord_pcs(name):
    root, _, _, iv = CHORDS[name]
    pc = NOTE_PC[root[:2]]
    return set((pc + i) % 12 for i in iv)


def harmony_note(n, pcs):
    for iv in (3, 4, 5, 6, 7):
        if (n - iv - 1) % 12 in pcs:
            return n - iv
    return n - 12


def lead_inst(n):
    return I_LEADHI if n >= 72 else I_LEAD


def harm_inst(n):
    return I_LEADHI if n >= 72 else I_HARM


def lead_with_harmony(a, bars, chords, vol=64, harm_vol=50, hold_last=False, echo_vol=0, echo_delay=3):
    seq = parse_bars(bars)
    r = 0
    for i, (nm, ln) in enumerate(seq):
        if nm is not None:
            n = n2num(nm)
            a.note(C_LEAD, r, n, lead_inst(n), vol if (r % 16 == 0 or ln >= 4) else vol - 5)
            if echo_vol and r + echo_delay <= 62:
                a.note(C_BELL, r + echo_delay, n, I_BELL, echo_vol)
            h = harmony_note(n, chord_pcs(chords[r // 16]))
            a.note(C_HARM, r, h, harm_inst(h), harm_vol)
            nxt = seq[i + 1][0] if i + 1 < len(seq) else None
            if hold_last and i == len(seq) - 1:
                nxt = nm
            if nxt is None:
                ko = r + max(1, ln - 2)
                if ko < ROWS:
                    a.note(C_LEAD, ko, '===', lead_inst(n))
                    a.note(C_HARM, ko, '===', harm_inst(h))
        r += ln
    assert r == 64, r


# ------------------------------------------------------------------ rhythm section
def drums_verse(a, bar, fill=False, open_off=(2, 10), lim=None):
    r0 = bar * 16
    lim = (8 if fill else 16) if lim is None else lim
    for r, v in ((0, 64), (6, 56), (8, 64), (14, 52)):
        if r < lim:
            a.note(C_KICK, r0 + r, 'C-4', I_KICK, v)
    for r in (4, 12):
        if r < lim:
            a.note(C_SNARE, r0 + r, 'C-4', I_SNARE, 58)
    for i in range(16):
        if i >= lim:
            break
        if i in open_off:
            a.note(C_OHAT, r0 + i, 'C-5', I_OHAT, 38)
        else:
            a.note(C_HAT, r0 + i, 'C-5', I_CHAT, (40, 24, 32, 24)[i % 4])


def drums_chorus(a, bar, fill=False, lim=None):
    r0 = bar * 16
    lim = (8 if fill else 16) if lim is None else lim
    for r, v in ((0, 64), (4, 60), (8, 64), (12, 60), (14, 50)):
        if r < lim:
            a.note(C_KICK, r0 + r, 'C-4', I_KICK, v)
    for r in (4, 12):
        if r < lim:
            a.note(C_SNARE, r0 + r, 'C-4', I_SNARE, 60)
            a.note(C_PERC, r0 + r, 'C-4', I_CLAP, 46)
    for i in range(16):
        if i >= lim:
            break
        if i in (2, 6, 10, 14):
            a.note(C_OHAT, r0 + i, 'C-5', I_OHAT, 42)
        else:
            a.note(C_HAT, r0 + i, 'C-5', I_CHAT, (38, 24, 30, 24)[i % 4])


def drums_solo(a, bar, fill=False, lim=None):
    r0 = bar * 16
    lim = (8 if fill else 16) if lim is None else lim
    for r, v in ((0, 62), (8, 60), (10, 50)):
        if r < lim:
            a.note(C_KICK, r0 + r, 'C-4', I_KICK, v)
    for r in (4, 12):
        if r < lim:
            a.note(C_SNARE, r0 + r, 'C-4', I_SNARE, 54)
    for i in range(0, 16, 2):
        if i < lim:
            a.note(C_HAT, r0 + i, 'C-5', I_CHAT, 30 if i % 4 == 0 else 22)
    if lim >= 16:
        a.note(C_HAT, r0 + 15, 'C-5', I_CHAT, 18)


def drums_bridge(a, bar):
    r0 = bar * 16
    a.note(C_KICK, r0 + 0, 'C-4', I_KICK, 54)
    a.note(C_KICK, r0 + 10, 'C-4', I_KICK, 44)
    a.note(C_SNARE, r0 + 8, 'C-4', I_SNARE, 48)
    for i in range(0, 16, 2):
        a.note(C_HAT, r0 + i, 'C-5', I_CHAT, 26 if i % 4 == 0 else 18)


def drums_build(a, bar):
    """bar 2 and 3 of the build pattern (0-based)."""
    r0 = bar * 16
    if bar == 2:
        for r in (0, 4, 8, 12):
            a.note(C_KICK, r0 + r, 'C-4', I_KICK, 60)
        for i in range(0, 16, 2):
            a.note(C_SNARE, r0 + i, 'C-4', I_SNARE, 26 + i * 1.2)
    else:
        for r in (0, 4, 8):
            a.note(C_KICK, r0 + r, 'C-4', I_KICK, 62)
        for i in range(0, 12):
            a.note(C_SNARE, r0 + i, 'C-4', I_SNARE, 38 + i * 2.0)
        for r, nm, v, pn in ((12, 'A-3', 58, 0x30), (13, 'F-3', 60, 0x80), (14, 'D-3', 62, 0xD0)):
            a.note(C_PERC, r0 + r, nm, I_TOM, v, 8, pn)


def do_fill(a, bar, kind, last=False):
    assert bar == 3
    if kind == 'snare':
        for r, v in ((58, 40), (60, 46), (61, 50), (62, 58)):
            a.note(C_SNARE, r, 'C-4', I_SNARE, v)
    else:
        a.note(C_PERC, 56, 'A-3', I_TOM, 56, 8, 0x30)
        a.note(C_PERC, 58, 'F-3', I_TOM, 56, 8, 0x80)
        a.note(C_PERC, 60, 'D-3', I_TOM, 58, 8, 0xD0)
        a.note(C_SNARE, 61, 'C-4', I_SNARE, 46)
        a.note(C_SNARE, 62, 'C-4', I_SNARE, 58)
    if last:
        a.p.set(63, C_SNARE, 0, 0, 0, 0xA, 0x0F)
        a.p.set(63, C_PERC, 0, 0, 0, 0xA, 0x0F)
    else:
        a.note(C_KICK, 63, 'C-4', I_KICK, 60)


def bass_bar(a, bar, chord, pattern, stop=16, duck=()):
    """duck: bar rows where the kick lands; the bass is pulled back there (tracker 'sidechain')."""
    root = n2num(CHORDS[chord][0])
    for item in pattern:
        r, off, v = item[0], item[1], item[2]
        ln = item[3] if len(item) > 3 else 1
        if r >= stop:
            continue
        if r in duck:
            v = v * 0.74
        a.note(C_BASS, bar * 16 + r, root + off, I_BASS, v)
        if ln >= 3:
            a.note(C_BASS, bar * 16 + r + ln - 1, '===', I_BASS)


def pad_bar(a, bar, chord, vol=40, keyoff=10):
    for ch, inst, nm in zip((C_PAD1, C_PAD2, C_PAD3), (I_PADL, I_PADC, I_PADR), CHORDS[chord][1]):
        a.note(ch, bar * 16, nm, inst, vol)
        a.note(ch, bar * 16 + keyoff, '===', inst)


ARP_PAT = [0, 1, 2, 3, 4, 3, 2, 1]          # rolling up/down
ARP_PAT2 = [0, 2, 3, 2, 4, 2, 3, 2]         # root/fifth pedal for the choruses


def arp_bar(a, bar, chord, vol=34, echo=20, step=1, rows=16, echo_delay=3, pat=ARP_PAT):
    _, _, aroot, iv = CHORDS[chord]
    root = n2num(aroot)
    tones = [root + iv[0], root + iv[1], root + iv[2],
             root + (iv[3] if len(iv) > 3 else 12),
             root + (iv[4] if len(iv) > 4 else iv[1] + 12)]
    acc = (1.0, 0.82, 0.9, 0.82)
    for i in range(0, rows, step):
        n = tones[pat[(i // step) % 8]]
        r = bar * 16 + i
        a.note(C_ARPL, r, n, I_PLUCK, vol * acc[i % 4])
        er = r + echo_delay
        if echo and er < ROWS and er <= 62:
            a.note(C_ARPR, er, n, I_PLUCK2, echo)


# ------------------------------------------------------------------ sections
def sec_introA(a, chords):
    for b, ch in enumerate(chords):
        arp_bar(a, b, ch, vol=32, echo=19)
        pad_bar(a, b, ch, vol=46)
        for i in range(0, 16, 2):
            a.note(C_HAT, b * 16 + i, 'C-5', I_CHAT, 36 if i % 4 == 0 else 26)
        if b >= 2:
            a.note(C_KICK, b * 16 + 0, 'C-4', I_KICK, 46)
            a.note(C_KICK, b * 16 + 8, 'C-4', I_KICK, 38)
    a.line(C_BELL, INTRO_BELL_A, lambda n: I_BELL, vol=62, release=0)


def sec_introB(a, chords):
    for b, ch in enumerate(chords):
        drums_verse(a, b, fill=(b == 3))
        bass_bar(a, b, ch, BASS_INTRO)
        arp_bar(a, b, ch, vol=32, echo=19)
        pad_bar(a, b, ch, vol=40)
    do_fill(a, 3, 'snare')
    a.line(C_BELL, INTRO_BELL_B, lambda n: I_BELL, vol=52, release=0)
    for i, nm in enumerate(('A-4', 'B-4', 'C-5', 'D-5')):
        a.note(C_LEAD, 60 + i, nm, I_LEAD, 56)


def sec_theme(a, chords, bars, harmony, crash, fillkind, lvl=0, brk=False, echo_vol=0):
    for b, ch in enumerate(chords):
        last = (b == 3)
        if last and brk:
            # full stop before the chorus: only the lead's last note rings on
            drums_verse(a, b, open_off=(2, 6, 10, 14) if lvl else (2, 10), lim=13)
            bass_bar(a, b, ch, BASS_VERSE, stop=13, duck=(0, 6, 8, 14))
            a.note(C_BASS, b * 16 + 13, '===', I_BASS)
            arp_bar(a, b, ch, vol=34 + 4 * lvl, echo=20 + 3 * lvl, rows=13)
            pad_bar(a, b, ch, vol=40 + 2 * lvl, keyoff=8)
        else:
            drums_verse(a, b, fill=last, open_off=(2, 6, 10, 14) if lvl else (2, 10))
            bass_bar(a, b, ch, BASS_VERSE, duck=(0, 6, 8, 14))
            arp_bar(a, b, ch, vol=34 + 4 * lvl, echo=20 + 3 * lvl)
            pad_bar(a, b, ch, vol=40 + 2 * lvl)
    if not brk:
        do_fill(a, 3, fillkind)
    if harmony:
        lead_with_harmony(a, bars, chords, vol=64, harm_vol=50, hold_last=brk, echo_vol=echo_vol)
    else:
        a.line(C_LEAD, bars, lead_inst, vol=64, hold_last=brk)
    if crash:
        a.note(C_FX, 0, 'C-5', I_CRASH, 58)
    if lvl:
        a.note(C_FX, 32, 'C-5', I_CRASH, 34)


def sec_chorus(a, chords, bars, crash, fillkind, lvl=0):
    for b, ch in enumerate(chords):
        drums_chorus(a, b, fill=(b == 3))
        bass_bar(a, b, ch, BASS_CHORUS, duck=(0, 4, 8, 12, 14))
        arp_bar(a, b, ch, vol=38 + 2 * lvl, echo=23 + 2 * lvl, pat=ARP_PAT2)
        pad_bar(a, b, ch, vol=46 + 2 * lvl)
    do_fill(a, 3, fillkind)
    lead_with_harmony(a, bars, chords, vol=64, harm_vol=54, echo_vol=24)
    if crash:
        a.note(C_FX, 0, 'C-5', I_CRASH, 58)
    if lvl:
        a.note(C_FX, 32, 'C-5', I_CRASH, 34)


def sec_solo(a, chords, bars, crash):
    for b, ch in enumerate(chords):
        drums_solo(a, b, fill=(b == 3))
        bass_bar(a, b, ch, BASS_SOLO, duck=(0, 8, 10))
        arp_bar(a, b, ch, vol=24, echo=14)
        pad_bar(a, b, ch, vol=38)
    do_fill(a, 3, 'snare')
    a.line(C_LEAD, bars, lambda n: I_CHIP, vol=64, release=0)
    if crash:
        a.note(C_FX, 0, 'C-5', I_CRASH, 56)


def sec_bridge(a, chords, bars):
    for b, ch in enumerate(chords):
        drums_bridge(a, b)
        bass_bar(a, b, ch, BASS_BRIDGE)
        arp_bar(a, b, ch, vol=28, echo=16, step=2)
        pad_bar(a, b, ch, vol=48)
    a.note(C_SNARE, 60, 'C-4', I_SNARE, 34)
    a.note(C_SNARE, 62, 'C-4', I_SNARE, 42)
    a.line(C_BELL, bars, lambda n: I_BELL, vol=62, release=0)


def sec_build(a, chords, bars):
    for b, ch in enumerate(chords):
        if b < 2:
            drums_bridge(a, b)
            arp_bar(a, b, ch, vol=28, echo=16, step=2)
        else:
            drums_build(a, b)
            arp_bar(a, b, ch, vol=34, echo=20)
        bass_bar(a, b, ch, BASS_BRIDGE if b < 2 else BASS_BUILD)
        pad_bar(a, b, ch, vol=46)
    a.line(C_BELL, bars[:2], lambda n: I_BELL, vol=58, release=0)
    a.line(C_LEAD, bars[2:], lead_inst, vol=62, start=32)
    a.note(C_FX, 40, 'C-5', I_RISER, 48)
    a.note(C_OHAT, 45, 'C-5', I_REVCRASH, 46)


def sec_outro(a, chords, bars):
    for b, ch in enumerate(chords):
        drums_verse(a, b, fill=(b == 3))
        if b == 3:
            # last bar: wind everything down so the loop seam is silent
            for i in range(0, 16):
                if i < 14:
                    a.note(C_HAT, b * 16 + i, 'C-5', I_CHAT, (40, 24, 32, 24)[i % 4])
                elif i == 14:
                    a.note(C_HAT, b * 16 + i, 'C-5', I_CHAT, 20)
            arp_bar(a, b, ch, vol=30, echo=18, rows=13)
            bass_bar(a, b, ch, BASS_OUTRO, stop=13, duck=(0, 6, 8))
            a.note(C_BASS, b * 16 + 13, '===', I_BASS)
            pad_bar(a, b, ch, vol=40, keyoff=8)
        else:
            arp_bar(a, b, ch, vol=30, echo=18)
            bass_bar(a, b, ch, BASS_OUTRO, duck=(0, 6, 8, 14))
            pad_bar(a, b, ch, vol=40)
    do_fill(a, 3, 'tom', last=True)
    a.line(C_BELL, bars, lambda n: I_BELL, vol=58, release=0)
    a.note(C_FX, 0, 'C-5', I_CRASH, 42)
    a.note(C_OHAT, 45, 'C-5', I_REVCRASH, 38)


# ------------------------------------------------------------------ instruments
def S(data, name, vol, pan, native_note):
    return Sample(data, name, volume=min(64, int(round(vol))), panning=pan,
                  relative_note=78 - native_note, finetune=NATIVE_FT)


def env(points, sustain=None, fade=0):
    t = 1 | (2 if sustain is not None else 0)
    return dict(vol_env=points, vol_type=t, vol_sustain=sustain or 0, fadeout=fade)


def build_instruments():
    I = []
    I.append(Instrument('kick', [S(synth.kick(), 'kick', 52, 128, 49)]))
    I.append(Instrument('snare', [S(synth.snare(), 'snare', 60, 128, 49)]))
    I.append(Instrument('closed hat', [S(synth.hat(), 'chat', 58, 168, 61)]))
    I.append(Instrument('open hat', [S(synth.open_hat(), 'ohat', 54, 88, 61)]))
    I.append(Instrument('crash', [S(synth.crash(), 'crash', 48, 108, 61)]))
    I.append(Instrument('tom', [S(synth.tom(), 'tom', 52, 128, 49)]))
    I.append(Instrument('bass', [S(synth.bass(), 'bass', 42, 128, 37)],
                        **env([(0, 64), (1, 64), (3, 52), (8, 40), (16, 30), (40, 24), (100, 20)], sustain=6, fade=4095)))
    I.append(Instrument('lead', [S(synth2.lead(), 'lead', 48, 128, 61)],
                        **env([(0, 48), (2, 64), (8, 58), (24, 52), (100, 46)], sustain=3, fade=4095)))
    I.append(Instrument('lead hi', [S(synth2.lead(dur=2.0, f0=1046.5023), 'leadhi', 46, 128, 73)],
                        **env([(0, 48), (2, 64), (8, 58), (24, 52), (100, 46)], sustain=3, fade=4095)))
    I.append(Instrument('harmony', [S(synth2.harm(), 'harm', 30, 178, 61)],
                        **env([(0, 40), (2, 64), (8, 58), (24, 52), (100, 46)], sustain=3, fade=4095)))
    I.append(Instrument('pluck', [S(synth.pluck(), 'pluck', 42, 34, 61)],
                        **env([(0, 64), (2, 50), (4, 36), (8, 18), (14, 0)])))
    I.append(Instrument('pluck echo', [S(synth.pluck(duty=0.18), 'pluck2', 36, 222, 61)],
                        **env([(0, 64), (2, 50), (4, 36), (8, 18), (14, 0)])))
    for nm, pan, seed, det in (('pad L', 36, 1, (-5, -2, 0, 3)), ('pad C', 128, 2, (-3, 0, 2, 5)), ('pad R', 220, 3, (-4, -1, 2, 4))):
        I.append(Instrument(nm, [S(synth.pad(dur=3.2, seed=seed, detune=det), nm, 30, pan, 49)],
                            **env([(0, 0), (6, 50), (20, 64)], sustain=2, fade=1400)))
    I.append(Instrument('bell', [S(synth.bell(), 'bell', 44, 78, 61)],
                        **env([(0, 64), (4, 58), (16, 42), (40, 22), (90, 0)])))
    I.append(Instrument('chip solo', [S(synth2.chip(), 'chip', 34, 128, 61)],
                        **env([(0, 64), (2, 60), (6, 52), (24, 44), (100, 38)], sustain=3, fade=4095)))
    I.append(Instrument('riser', [S(synth.riser(), 'riser', 44, 128, 61)]))
    I.append(Instrument('reverse crash', [S(synth.revcrash(), 'revcrash', 40, 128, 61)]))
    I.append(Instrument('clap', [S(synth.clap(), 'clap', 42, 128, 49)]))
    I.append(Instrument('sub drop', [S(synth.subdrop(), 'subdrop', 60, 128, 49)]))
    return I


def compose(solo=None):
    m = Module('SERIAL DREAMS', channels=NCH, bpm=BPM, speed=SPEED)
    m.instruments = build_instruments()
    order = []
    for name, chords, kind in FORM:
        a = Arr()
        if kind == 'introA':
            sec_introA(a, chords)
        elif kind == 'introB':
            sec_introB(a, chords)
        elif kind == 'themeA':
            sec_theme(a, chords, THEME_A[0:4], False, True, 'tom', lvl=0)
        elif kind == 'themeA2':
            sec_theme(a, chords, THEME_A[4:8], True, False, 'snare', lvl=0, brk=True)
        elif kind == 'themeB':
            sec_theme(a, chords, transpose(THEME_A[0:4], 2), True, True, 'tom', lvl=1, echo_vol=22)
            a.note(C_SUB, 0, 'C-4', I_SUBDROP, 60)
        elif kind == 'themeB2':
            sec_theme(a, chords, transpose(THEME_A[4:8], 2), True, False, 'snare', lvl=1, echo_vol=22)
        elif kind == 'chorus':
            sec_chorus(a, chords, CHORUS[0:4], True, 'tom', lvl=0)
        elif kind == 'chorus2':
            sec_chorus(a, chords, CHORUS[4:8], False, 'snare', lvl=0)
        elif kind == 'chorusB':
            sec_chorus(a, chords, transpose(CHORUS[0:4], 2), True, 'tom', lvl=1)
        elif kind == 'chorusB2':
            sec_chorus(a, chords, transpose(CHORUS[4:8], 2), False, 'snare', lvl=1)
        elif kind == 'solo':
            first = name == 'soloA'
            sec_solo(a, chords, SOLO[0:4] if first else SOLO[4:8], first)
        elif kind == 'bridge':
            sec_bridge(a, chords, BRIDGE[0:4])
        elif kind == 'build':
            sec_build(a, chords, BRIDGE[4:8])
        elif kind == 'outro':
            sec_outro(a, chords, OUTRO_BELL)
        if solo is not None:
            for r in range(ROWS):
                for c in range(NCH):
                    if c not in solo:
                        a.p.cells[r][c] = [0, 0, 0, 0, 0]
        m.patterns.append(a.p)
        order.append(len(m.patterns) - 1)
    m.order = order
    m.restart = 0
    return m


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/workspace/submission/tune.xm'
    solo = None
    if os.environ.get('SOLO'):
        solo = set(int(x) for x in os.environ['SOLO'].split(','))
    m = compose(solo)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    m.save(out)
    print('wrote', out, os.path.getsize(out), 'bytes;', len(m.patterns), 'patterns,', len(m.instruments), 'instruments')
