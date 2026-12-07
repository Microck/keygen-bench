"""Minimal FastTracker II XM writer (v1.04) + tracker text parser."""
import struct
import numpy as np

SEMI = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def note_num(name):
    """'A-4' -> 58 (XM note numbering, C-0 = 1)."""
    s = name.strip().upper()
    if len(s) >= 3 and s[1] in '#B':
        pc = SEMI[s[0]] + (1 if s[1] == '#' else -1)
        octv = int(s[2:].replace('-', ''))
    else:
        pc = SEMI[s[0]]
        octv = int(s[1:].replace('-', ''))
    n = 1 + 12 * octv + pc
    assert 1 <= n <= 96, name
    return n


class Sample:
    def __init__(self, data, name='', rel=0, finetune=0, vol=64, pan=128,
                 loop=None, loop_type=1, bits=16):
        self.data = np.asarray(data, dtype=np.float64)
        self.bits = bits
        self.name = name
        self.rel = rel            # relative note (semitones from C-4)
        self.finetune = finetune  # -128..127
        self.vol = vol
        self.pan = pan
        self.loop = loop          # (start, length) in samples or None
        self.loop_type = loop_type  # 1 forward, 2 ping-pong


class Instrument:
    def __init__(self, name, sample, fadeout=0):
        self.name = name
        self.sample = sample
        self.fadeout = fadeout


class Pattern:
    def __init__(self, rows=64, channels=10):
        self.rows = rows
        self.channels = channels
        self.cells = [[(0, 0, 0, 0, 0)] * channels for _ in range(rows)]

    def set(self, row, ch, note=None, ins=None, vol=None, eff=None, param=None):
        if not (0 <= row < self.rows):
            return
        n, i, v, e, p = self.cells[row][ch]
        if note is not None:
            n = note
        if ins is not None:
            i = ins
        if vol is not None:
            v = 0x10 + max(0, min(64, int(vol)))
        if eff is not None:
            e = eff
            p = param if param is not None else 0
        self.cells[row][ch] = (n, i, v, e, p)

    def get(self, row, ch):
        return self.cells[row][ch]


def _delta_encode(ints):
    d = np.diff(np.concatenate([[0], ints])).astype(np.int64)
    return d


# Default envelope bytes exactly as this FT2 build writes them for a fresh
# instrument (envelopes are disabled: volume/panning type = 0).
DEF_VOLENV = bytes.fromhex('000030000400400008002c000e00080018001600200008003c00000046000000500000005a000000640000006e000000')
DEF_PANENV = bytes.fromhex('000020000a0028001e001800320020003c00200046002000500020005a002000640020006e0020007800200082002000')
DEF_TAIL14 = bytes.fromhex('0606020305020305000000000000')


def write_xm(path, name, bpm, speed, patterns, order, instruments,
             loop_start=0, tracker='FastTracker v2.00', ins_size=263, pad16=True):
    """Write a FastTracker II XM module.

    Layout note (verified against this build's own module_save):
      * per instrument: 263-byte instrument header, its 40-byte sample
        headers, then its sample data;
      * 16-bit sample length / loop fields are stored in BYTES.
    With pad16=True every 16-bit sample is followed by an equally long silent
    padding block, so a reader that interprets the length as a sample count
    (the classic XM convention) still finds valid data for the whole length.
    """
    nch = patterns[0].channels
    npat = len(patterns)
    hdr = bytearray()
    hdr += b'Extended Module: '
    hdr += name.encode('latin-1')[:20].ljust(20, b'\0')
    hdr += b'\x1a'
    hdr += tracker.encode('latin-1')[:20].ljust(20, b'\0')
    hdr += struct.pack('<H', 0x0104)
    hdr += struct.pack('<I', 276)
    hdr += struct.pack('<H', len(order))
    hdr += struct.pack('<H', loop_start)
    hdr += struct.pack('<H', nch)
    hdr += struct.pack('<H', npat)
    hdr += struct.pack('<H', len(instruments))
    hdr += struct.pack('<H', 1)          # linear frequency table
    hdr += struct.pack('<H', speed)
    hdr += struct.pack('<H', bpm)
    ot = bytearray(256)
    for i, p in enumerate(order):
        ot[i] = p
    hdr += bytes(ot)
    assert len(hdr) == 336, len(hdr)

    out = bytearray(hdr)
    for pat in patterns:
        data = bytearray()
        for row in pat.cells:
            for (n, i, v, e, p) in row:
                data += bytes((n & 0x7F, i & 0xFF, v & 0xFF, e & 0xFF, p & 0xFF))
        out += struct.pack('<IBHH', 9, 0, pat.rows, len(data))
        out += bytes(data)

    for ins in instruments:
        s = ins.sample
        length = len(s.data)
        if s.bits == 8:
            ints = np.clip(np.round(s.data * 127.0), -128, 127).astype(np.int64)
            raw = (_delta_encode(ints) & 0xFF).astype('u1').tobytes()
            typ = (s.loop_type & 3) if s.loop else 0
            ls, ll = s.loop if s.loop else (0, 0)
        else:
            ints = np.clip(np.round(s.data * 32767.0), -32768, 32767).astype(np.int64)
            raw = (_delta_encode(ints) & 0xFFFF).astype('<u2').tobytes()
            typ = ((s.loop_type & 3) if s.loop else 0) | 16
            ls, ll = s.loop if s.loop else (0, 0)

        ih = bytearray()
        ih += ins.name.encode('latin-1')[:22].ljust(22, b'\0')
        ih += b'\0'
        ih += struct.pack('<H', 1)
        ih += struct.pack('<I', 40)
        ih += bytes(96)                       # keymap: all -> sample 0
        ih += DEF_VOLENV + DEF_PANENV
        ih += DEF_TAIL14
        ih += struct.pack('<H', ins.fadeout)
        ih += struct.pack('<H', 0)
        assert len(ih) == 239, len(ih)
        out += struct.pack('<I', ins_size) + bytes(ih) + bytes(ins_size - 243)
        k = 1 if s.bits == 8 else 2
        out += struct.pack('<IIIbbbBbB', length * k, ls * k, ll * k, s.vol,
                           s.finetune, typ, s.pan, s.rel, 0)
        out += s.name.encode('latin-1')[:22].ljust(22, b'\0')
        out += raw

    with open(path, 'wb') as f:
        f.write(out)
    return len(out)


# ---------------------------------------------------------------- text parser
DRUM = {'k': 'kick', 's': 'snare', 'h': 'hatc', 'o': 'hato', 'c': 'crash',
        't': 'tom', 'r': 'riser', 'R': 'revcrash', 'b': 'bell'}


class Song:
    """Holds instruments by name and patterns; parses tracker-like text."""

    def __init__(self, channels=10, rows=64):
        self.channels = channels
        self.rows = rows
        self.instruments = []
        self.ins_index = {}
        self.patterns = []

    def add(self, name, sample, fadeout=0):
        self.ins_index[name] = len(self.instruments) + 1
        self.instruments.append(Instrument(name, sample, fadeout))
        return self.ins_index[name]

    def ins(self, name):
        return self.ins_index[name]

    def new_pattern(self):
        p = Pattern(self.rows, self.channels)
        self.patterns.append(p)
        return len(self.patterns) - 1

    def put(self, pat, ch, text, vol=40, row0=0, ins=None, note=None, echo=None):
        """Write a tracker text line into pattern `pat`, channel `ch`.

        Tokens (whitespace separated, '|' ignored as bar separator):
          .    empty          -    tie (nothing written)
          =    key off        NOTE e.g. e5, c#5, a-4
          token modifiers after ':'  e.g.  e5:v32:4a5
             vNN  volume column      iNAME instrument
             arpXY  arpeggio (0xy)   vibSP vibrato (4xy)   tremSP (7xy)
             dlyN note delay (ED0N)  cutN note cut (EC0N)  offNN (9xx)
             panNN (8xx)             cNN set volume (Cxx)
        """
        p = self.patterns[pat]
        r = row0
        for tok in text.split():
            if tok == '|':
                continue
            if r >= p.rows:
                break
            parts = tok.split(':')
            head = parts[0]
            mods = parts[1:]
            if head == '=':
                p.set(r, ch, note=97)
                r += 1
                continue
            v = None
            eff = None
            param = 0
            insname = ins
            if head == '.' or head == '-':
                # empty row, but effects/volume may still be given
                for m in mods:
                    if m.startswith('vib'):
                        p.set(r, ch, eff=4, param=int(m[3], 16) * 16 + int(m[4], 16))
                    elif m.startswith('arp'):
                        p.set(r, ch, eff=0, param=int(m[3]) * 16 + int(m[4]))
                    elif m.startswith('trem'):
                        p.set(r, ch, eff=7, param=int(m[4], 16) * 16 + int(m[5], 16))
                    elif m.startswith('pan'):
                        p.set(r, ch, eff=8, param=int(m[3:], 16))
                    elif m[0] == 'v':
                        p.set(r, ch, vol=int(m[1:]))
                    elif m.startswith('c') and m[1:].isdigit():
                        p.set(r, ch, eff=0xC, param=int(m[1:]))
                    else:
                        raise ValueError('bad modifier ' + m)
                r += 1
                continue
            if head in DRUM:
                insname = DRUM[head]
                n = note if note is not None else 49
            else:
                n = note if note is not None else note_num(head)
            for m in mods:
                k = m[0]
                if m.startswith('vib'):
                    eff, param = 4, int(m[3], 16) * 16 + int(m[4], 16)
                elif m.startswith('trem'):
                    eff, param = 7, int(m[4], 16) * 16 + int(m[5], 16)
                elif m.startswith('arp'):
                    eff, param = 0, int(m[3]) * 16 + int(m[4])
                elif m.startswith('dly'):
                    eff, param = 0xE, 0xD0 + int(m[3:])
                elif m.startswith('cut'):
                    eff, param = 0xE, 0xC0 + int(m[3:])
                elif m.startswith('off'):
                    eff, param = 9, int(m[3:], 16)
                elif m.startswith('pan'):
                    eff, param = 8, int(m[3:], 16)
                elif k == 'v':
                    v = int(m[1:])
                elif k == 'i':
                    insname = m[1:]
                elif k == 'c':
                    eff, param = 0xC, int(m[1:])
                else:
                    raise ValueError('bad modifier ' + m)
            if v is None:
                v = vol
            p.set(r, ch, note=n, ins=self.ins(insname), vol=v, eff=eff, param=param)
            r += 1
        return r
