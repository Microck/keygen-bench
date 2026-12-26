"""KEYGEN tune composer - builds tune.xm from scratch (samples + patterns)."""
import sys, os
sys.path.insert(0, '/workspace/work')
import numpy as np
import xmwrite as X
import sounds as S

# ---------------------------------------------------------------- instruments
# (name, data, loop?, volume, relnote, bits)
def mk_instruments():
    ins = []
    def add(name, data, loop, vol, relnote=0, bits=16):
        n = len(data)
        s = X.Sample(data, loop_start=0, loop_len=(n if loop else 0),
                     loop_type=(1 if loop else 0), volume=vol, relnote=relnote,
                     name=name, bits=bits)
        ins.append(X.Instrument(name, [s]))
    add('LEAD25', S.pulse(0.25), True, 46)
    add('ARP125', S.pulse(0.125), True, 30)
    add('BASS', S.basswave(), True, 52)
    add('PADTRI', S.triangle(), True, 22)
    add('KICK', S.kick(), False, 62)
    add('SNARE', S.snare(), False, 50)
    add('HAT', S.hat(), False, 30)
    add('CRASH', S.crash(), False, 34)
    add('OPENHAT', S.openhat(), False, 28)
    add('LEAD50', S.square(), True, 36)
    add('PLUCK', S.pluck_pulse(0.25), False, 40)
    add('RISER', S.riser(), False, 30)
    return ins

INS = mk_instruments()
(I_LEAD, I_ARP, I_BASS, I_PAD, I_KICK, I_SNARE, I_HAT, I_CRASH, I_OHAT,
 I_LEAD2, I_PLUCK, I_RISER) = range(1, 13)

# ---------------------------------------------------------------- helpers
def vc(vol):
    """volume-column byte for a volume 0..64 (FT2 encoding)."""
    return 0x10 + max(0, min(64, int(vol)))

MASTER = 0.84
GAIN = {0: 1.0, 1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 1.0, 6: 1.0, 7: 1.0}

class Pat:
    def __init__(self, rows=64, ch=10):
        self.p = X.Pattern(rows, ch)
        self.rows = rows
        self.ch = ch
        self.used = [set() for _ in range(ch)]
    def set(self, row, ch, note=0, instr=0, vol=None, fx=0, param=0):
        if row < 0 or row >= self.rows:
            return
        if vol is not None:
            vol = int(round(vol * GAIN.get(ch, 1.0) * MASTER))
        self.p.set(row, ch, note=note, instr=instr,
                   vol=(vc(vol) if vol is not None else 0), fx=fx, param=param)
        self.used[ch].add(row)
    def note(self, row, ch, note, instr, vol=None, fx=0, param=0):
        self.set(row, ch, note=note, instr=instr, vol=vol, fx=fx, param=param)
    def off(self, row, ch):
        if row < self.rows and row not in self.used[ch]:
            self.p.set(row, ch, note=97, instr=0, vol=0, fx=0, param=0)
            self.used[ch].add(row)
    def line(self, ch, events, instr, gate=True, vib=None, vib_minlen=4):
        """events: [(row, note, len_rows, vol)] - legato by default."""
        ev = sorted(events)
        starts = {e[0] for e in ev}
        for (r, n, ln, vol) in ev:
            self.note(r, ch, n, instr, vol)
            if vib is not None and ln >= vib_minlen:
                for rr in range(r + 1, min(r + ln, self.rows)):
                    if rr not in starts and rr not in self.used[ch]:
                        self.set(rr, ch, fx=4, param=vib)
        if gate:
            for (r, n, ln, vol) in ev:
                end = r + ln
                if end >= self.rows:
                    continue
                if end in starts:
                    continue
                # only cut if no other event is sounding over 'end'
                if any((e[0] <= end < e[0] + e[2]) for e in ev if e[0] != r):
                    continue
                self.off(end, ch)

# ---------------------------------------------------------------- chords
CHORDS = {
    'Dm': dict(root=27, arp=['D-4', 'F-4', 'A-4', 'D-5']),
    'Bb': dict(root=23, arp=['D-4', 'F-4', 'Bb-4', 'D-5']),
    'F':  dict(root=30, arp=['F-4', 'A-4', 'C-5', 'F-5']),
    'C':  dict(root=25, arp=['E-4', 'G-4', 'C-5', 'E-5']),
    'Gm': dict(root=32, arp=['D-4', 'G-4', 'Bb-4', 'D-5']),
    'A':  dict(root=34, arp=['C#-4', 'E-4', 'A-4', 'C#-5']),
    'Dm_low': dict(root=27, arp=['D-4', 'F-4', 'A-4', 'D-5']),
}

def n(name):
    return X.note(name)

# ---------------------------------------------------------------- parts
def drums(pat, bars, style='full', kick_vol=58, snare_vol=46, hat_vol=20,
          fill_last=False, crash_row=None, oh=False):
    """bars: list of bar indices (0..3) to fill."""
    for bi, b in enumerate(bars):
        r0 = b * 16
        if style == 'full':
            for k in (0, 4, 8, 12):
                pat.note(r0 + k, 0, n('C-4'), I_KICK, kick_vol)
            for s in (4, 12):
                pat.note(r0 + s, 1, n('C-4'), I_SNARE, snare_vol)
            for h in range(16):
                v = hat_vol + (6 if h % 4 == 2 else 0)
                pat.note(r0 + h, 2, n('C-4'), I_HAT, v)
        elif style == 'full2':
            for k in (0, 4, 8, 12):
                pat.note(r0 + k, 0, n('C-4'), I_KICK, kick_vol)
            pat.note(r0 + 14, 0, n('C-4'), I_KICK, max(20, kick_vol - 16))
            for s in (4, 12):
                pat.note(r0 + s, 1, n('C-4'), I_SNARE, snare_vol)
            for h in range(16):
                v = hat_vol + (8 if h % 4 == 2 else 0)
                pat.note(r0 + h, 2, n('C-4'), I_HAT, v)
        elif style == 'half':
            for k in (0, 8):
                pat.note(r0 + k, 0, n('C-4'), I_KICK, kick_vol - 8)
            for h in (2, 6, 10, 14):
                pat.note(r0 + h, 2, n('C-4'), I_HAT, hat_vol)
        elif style == 'soft':
            for h in (0, 2, 4, 6, 8, 10, 12, 14):
                pat.note(r0 + h, 2, n('C-4'), I_HAT, hat_vol - 6)
    if fill_last:
        r0 = bars[-1] * 16
        for i, r in enumerate([13, 14, 15]):
            pat.note(r0 + r, 1, n('C-4'), I_SNARE, 26 + i * 8)
    if crash_row is not None:
        pat.note(crash_row, 7, n('C-4'), I_CRASH, 34)
    if oh:
        for b in bars:
            pat.note(b * 16 + 14, 2, n('C-4'), I_OHAT, 28)

def bass_bar(pat, bar, chord, style='8th', vol=50):
    r0 = bar * 16
    R = CHORDS[chord]['root']
    if style == '8th':
        seq = [(0, R, 2), (2, R, 2), (4, R + 12, 2), (6, R, 2),
               (8, R, 2), (10, R + 12, 2), (12, R, 2), (14, R + 7, 2)]
    elif style == 'drive':
        seq = [(0, R, 1), (1, R, 1), (2, R + 12, 1), (3, R, 1),
               (4, R, 1), (5, R, 1), (6, R + 12, 1), (7, R, 1),
               (8, R, 1), (9, R, 1), (10, R + 12, 1), (11, R, 1),
               (12, R, 1), (13, R + 12, 1), (14, R + 7, 1), (15, R + 12, 1)]
    elif style == 'push':
        seq = [(0, R, 2), (2, R, 2), (4, R + 12, 2), (6, R, 2),
               (8, R, 2), (10, R + 12, 2), (11, R, 1), (12, R, 2),
               (14, R + 7, 2), (15, R + 12, 1)]
    elif style == 'hold':
        seq = [(0, R, 6), (6, R, 2), (8, R + 12, 4), (12, R, 4)]
    for (r, note, ln) in seq:
        pat.note(r0 + r, 3, note, I_BASS, vol)

def arp_bar(pat, bar, chord, vol=28, mode='up', octave=0, ch=5, instr=None,
            step=1, accent=True):
    r0 = bar * 16
    tones = [n(x) + octave for x in CHORDS[chord]['arp']]
    instr = instr or I_ARP
    k = 0
    for i in range(0, 16, step):
        if mode == 'up':
            nn = tones[k % 4]
        elif mode == 'down':
            nn = tones[3 - (k % 4)]
        elif mode == 'updown':
            cyc = [0, 1, 2, 3, 2, 1]
            nn = tones[cyc[k % 6]]
        elif mode == 'pedal':
            nn = tones[0] if k % 2 == 0 else tones[2]
        v = vol + (4 if (accent and i % 4 == 0) else 0)
        pat.note(r0 + i, ch, nn, instr, v)
        k += 1

def pad_bar(pat, bar, notes, vol=20, ch=7, instr=None, length=16):
    r0 = bar * 16
    instr = instr or I_PAD
    for i, nn in enumerate(notes):
        pat.note(r0, ch, n(nn), instr, vol)
        break
    # (single voice per channel: only first note used)

def lead(pat, events, vol_scale=1.0, ch=4, instr=None, gate=True, vib=None):
    instr = instr or I_LEAD
    ev = [(r, n(nm), ln, max(4, int(round(v * vol_scale)))) for (r, nm, ln, v) in events]
    pat.line(ch, ev, instr, gate=gate, vib=vib)

def counter(pat, events, ch=6, instr=None, vol_scale=1.0):
    instr = instr or I_LEAD2
    ev = [(r, n(nm), ln, max(4, int(round(v * vol_scale)))) for (r, nm, ln, v) in events]
    pat.line(ch, ev, instr, gate=True)


def chip_arp(pat, row, length, note_num, param, ch=6, instr=None, vol=14):
    """Classic chip arpeggio: a held note with the 0xy arpeggio effect on every row."""
    instr = instr or I_ARP
    pat.note(row, ch, note_num, instr, vol, fx=0, param=param)
    for r in range(row + 1, min(row + length, pat.rows)):
        pat.set(r, ch, fx=0, param=param)
