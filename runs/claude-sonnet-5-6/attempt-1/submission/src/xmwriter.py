"""Minimal FastTracker II XM writer (instruments with one sample each, packed patterns)."""
import struct
import numpy as np

NOTE_OFF = 97

def _fix(s, n):
    b = s.encode('latin-1', 'replace')[:n]
    return b + b'\0' * (n - len(b))

class Sample:
    def __init__(self, name, data, loop_start=0, loop_len=0, loop_type=0,
                 volume=64, panning=128, relnote=0, finetune=0, bits16=True):
        self.name = name
        self.data = np.clip(np.asarray(data, dtype=np.float64), -1.0, 1.0)
        self.loop_start = loop_start
        self.loop_len = loop_len
        self.loop_type = loop_type
        self.volume = volume
        self.panning = panning
        self.relnote = relnote
        self.finetune = finetune
        self.bits16 = bits16

    def pcm(self):
        if self.bits16:
            return np.round(self.data * 32767).astype(np.int16)
        return np.round(self.data * 127).astype(np.int8)

    def header(self):
        n = len(self.data)
        mul = 2 if self.bits16 else 1
        typ = self.loop_type | (0x10 if self.bits16 else 0)
        ls = self.loop_start * mul if self.loop_type else 0
        ll = self.loop_len * mul if self.loop_type else 0
        return struct.pack('<IIIBbBBbB', n * mul, ls, ll, self.volume, self.finetune,
                           typ, self.panning, self.relnote, 0) + _fix(self.name, 22)

    def body(self):
        x = self.pcm()
        d = np.empty_like(x)
        d[0] = x[0]
        d[1:] = x[1:] - x[:-1]          # wraps in two's complement, as XM expects
        return d.tobytes()

class Instrument:
    def __init__(self, name, sample=None):
        self.name = name
        self.sample = sample

    def pack(self):
        if self.sample is None:
            return struct.pack('<I', 29) + _fix(self.name, 22) + struct.pack('<BH', 0, 0)
        h = struct.pack('<I', 263) + _fix(self.name, 22) + struct.pack('<BH', 0, 1)
        h += struct.pack('<I', 40)
        h += bytes(96)                  # note -> sample map
        h += bytes(48) + bytes(48)      # envelopes (unused)
        h += bytes(14)                  # points / sustain / loop / types / vibrato
        h += struct.pack('<H', 0)       # fadeout
        h += bytes(263 - len(h))
        return h + self.sample.header() + self.sample.body()

class Pattern:
    def __init__(self, rows, channels):
        self.rows = rows
        self.channels = channels
        self.cells = {}                 # (row, ch) -> [note, ins, vol, eff, par]

    def cell(self, row, ch):
        key = (row, ch)
        if key not in self.cells:
            self.cells[key] = [0, 0, 0, 0, 0]
        return self.cells[key]

    def pack(self):
        out = bytearray()
        for r in range(self.rows):
            for c in range(self.channels):
                cell = self.cells.get((r, c), [0, 0, 0, 0, 0])
                mask = 0x80
                payload = bytearray()
                for i, v in enumerate(cell):
                    if v:
                        mask |= 1 << i
                        payload.append(v & 0xFF)
                out.append(mask)
                out += payload
        return struct.pack('<IBHH', 9, 0, self.rows, len(out)) + bytes(out)

class Module:
    def __init__(self, name, channels, bpm, speed, restart=0):
        self.name = name
        self.channels = channels
        self.bpm = bpm
        self.speed = speed
        self.restart = restart
        self.order = []
        self.patterns = []
        self.instruments = []

    def write(self, path):
        hdr = b'Extended Module: ' + _fix(self.name, 20) + b'\x1a' + _fix('FastTracker v2.00', 20)
        hdr += struct.pack('<H', 0x0104)
        hdr += struct.pack('<IHHHHHHHH', 276, len(self.order), self.restart, self.channels,
                           len(self.patterns), len(self.instruments), 1, self.speed, self.bpm)
        hdr += bytes(self.order) + bytes(256 - len(self.order))
        with open(path, 'wb') as f:
            f.write(hdr)
            for p in self.patterns:
                f.write(p.pack())
            for ins in self.instruments:
                f.write(ins.pack())
