"""Minimal FastTracker II .XM writer (v0104) for composing by script."""
import struct
import numpy as np

# ---------------- notes ----------------
NOTE_NAMES = ['C-','C#','D-','D#','E-','F-','F#','G-','G#','A-','A#','B-']
_PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def note(name):
    """'C-4' -> 49 (FT2: C-4 == 49 == 8363 Hz at relative note 0)."""
    if isinstance(name, (int, np.integer)):
        return int(name)
    s = name.strip()
    letter = s[0].upper()
    pc = _PC[letter]
    i = 1
    if len(s) > 1 and s[1] == '#':
        pc += 1; i = 2
    elif len(s) > 1 and s[1] in 'bB':
        pc -= 1; i = 2
    if len(s) > i and s[i] == '-':
        i += 1
    octv = int(s[i:])
    return 12 * octv + pc + 1   # C-0 = 1

def midi(m):
    """MIDI note number (60 = C-4) -> XM note."""
    return m - 11

# ---------------- instruments ----------------
class Sample:
    def __init__(self, data, loop_start=0, loop_len=0, loop_type=0,
                 volume=64, panning=128, finetune=0, relnote=0, name='',
                 bits=16):
        """data: float array in [-1,1] (or int16/uint8 array)."""
        self.name = name
        self.loop_type = loop_type      # 0 none, 1 forward, 2 pingpong
        self.volume = volume
        self.panning = panning
        self.finetune = finetune
        self.relnote = relnote
        self.bits = bits
        if bits == 16:
            a = np.asarray(data, dtype=np.float64)
            if a.size and np.max(np.abs(a)) <= 1.5:
                a = a * 32767.0
            pcm = np.clip(np.round(a), -32768, 32767).astype('<i2')
            self.length = pcm.size * 2
            self.pcm = pcm
        else:
            a = np.asarray(data, dtype=np.float64)
            if a.size and np.max(np.abs(a)) <= 1.5:
                a = a * 127.0
            pcm = np.clip(np.round(a), -128, 127).astype(np.int8)
            self.length = pcm.size
            self.pcm = pcm
        self.loop_start = loop_start * (2 if bits == 16 else 1)
        self.loop_len = loop_len * (2 if bits == 16 else 1)

    def to_bytes(self):
        hdr = struct.pack('<III', self.length, self.loop_start, self.loop_len)
        typ = (self.loop_type & 3) | (0x10 if self.bits == 16 else 0)
        hdr += struct.pack('<BBBBBB', self.volume & 0x7f, self.finetune & 0xff,
                           typ, self.panning & 0xff, self.relnote & 0xff, 0)
        nm = self.name.encode('ascii', 'replace')[:22]
        hdr += nm + b'\x00' * (22 - len(nm))
        assert len(hdr) == 40
        if self.bits == 16:
            v = self.pcm.astype(np.int32)
            d = np.empty_like(v)
            d[0] = v[0]
            d[1:] = v[1:] - v[:-1]
            d = ((d + 32768) % 65536 - 32768).astype('<i2')
            data = d.tobytes()
        else:
            v = self.pcm.astype(np.int32)
            d = np.empty_like(v)
            d[0] = v[0]
            d[1:] = v[1:] - v[:-1]
            d = ((d + 128) % 256 - 128).astype(np.int8)
            data = d.tobytes()
        return hdr + data

class Instrument:
    def __init__(self, name='', samples=None):
        self.name = name
        self.samples = samples or []

    def to_bytes(self):
        nm = self.name.encode('ascii', 'replace')[:22]
        hdr = struct.pack('<I', 263) + nm + b'\x00' * (22 - len(nm))
        hdr += struct.pack('<BH', 0, len(self.samples))
        # This FT2 clone stores the real sample headers AFTER the 263-byte
        # instrument header (with a 40-byte placeholder at +29, like it writes
        # itself), so mirror that layout exactly.
        hdr += struct.pack('<I', 40) + b'\x00' * 36
        hdr += b'\x00' * (263 - len(hdr))
        body = b''
        for s in self.samples:
            body += s.to_bytes()
        return hdr + body

# ---------------- patterns ----------------
EMPTY = (0, 0, 0, 0, 0)

def cell(note=0, instr=0, vol=0, fx=0, param=0):
    return (int(note), int(instr), int(vol), int(fx), int(param))

class Pattern:
    def __init__(self, rows=64, channels=8):
        self.rows = rows
        self.channels = channels
        self.data = [[EMPTY] * channels for _ in range(rows)]

    def set(self, row, ch, note=0, instr=0, vol=0, fx=0, param=0):
        self.data[row][ch] = (int(note), int(instr), int(vol), int(fx), int(param))

    def pack(self):
        out = bytearray()
        for r in range(self.rows):
            for c in range(self.channels):
                n, i, v, f, p = self.data[r][c]
                flags = 0
                if n: flags |= 1
                if i: flags |= 2
                if v: flags |= 4
                if f: flags |= 8
                if p: flags |= 16
                out.append(0x80 | flags)
                if flags & 1: out.append(n & 0xff)
                if flags & 2: out.append(i & 0xff)
                if flags & 4: out.append(v & 0xff)
                if flags & 8: out.append(f & 0xff)
                if flags & 16: out.append(p & 0xff)
        return bytes(out)

    def to_bytes(self):
        pk = self.pack()
        return struct.pack('<IBHH', 9, 0, self.rows, len(pk)) + pk

# ---------------- module ----------------
class Module:
    def __init__(self, name='', channels=8, bpm=160, speed=6, linear=True):
        self.name = name
        self.channels = channels
        self.bpm = bpm
        self.speed = speed
        self.linear = linear
        self.panning = [128] * channels
        self.patterns = []
        self.instruments = []
        self.order = []
        self.restart = 0

    def new_pattern(self, rows=64):
        p = Pattern(rows, self.channels)
        self.patterns.append(p)
        return p

    def add_instrument(self, inst):
        self.instruments.append(inst)
        return len(self.instruments)  # 1-based number

    def to_bytes(self):
        out = bytearray()
        nm = self.name.encode('ascii', 'replace')[:20]
        out += b'Extended Module: ' + nm + b' ' * (20 - len(nm)) + b'\x1a'
        tr = b'FastTracker II clone'.ljust(20)
        out += tr + struct.pack('<H', 0x0104)
        out += struct.pack('<I', 276)
        out += struct.pack('<8H', len(self.order), self.restart, self.channels,
                           len(self.patterns), len(self.instruments),
                           1 if self.linear else 0, self.speed, self.bpm)
        # This clone stores the song order list in the 256 bytes at offset 80
        # (where stock XM keeps the channel panning table).
        ordl = list(self.order) + [0] * (256 - len(self.order))
        out += bytes(ordl[:256])
        for p in self.patterns:
            out += p.to_bytes()
        for i in self.instruments:
            out += i.to_bytes()
        return bytes(out)

    def save(self, path):
        with open(path, 'wb') as f:
            f.write(self.to_bytes())
