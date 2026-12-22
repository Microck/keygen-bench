"""Minimal XM (FastTracker II Extended Module) writer / reader helpers."""
import struct
import numpy as np

class Sample:
    def __init__(self, name, data, volume=64, finetune=0, relnote=0, panning=128,
                 loop_start=0, loop_len=0, loop_type=0, bits16=True):
        self.name = name
        self.data = np.asarray(data, dtype=np.float64)
        self.volume = volume
        self.finetune = finetune
        self.relnote = relnote
        self.panning = panning
        self.loop_start = loop_start
        self.loop_len = loop_len
        self.loop_type = loop_type
        self.bits16 = bits16

    def pcm(self):
        if self.bits16:
            x = np.clip(np.round(self.data * 32767.0), -32768, 32767).astype(np.int32)
            d = np.diff(np.concatenate([[0], x]))
            d = ((d + 32768) % 65536) - 32768
            return d.astype('<i2').tobytes()
        x = np.clip(np.round(self.data * 127.0), -128, 127).astype(np.int32)
        d = np.diff(np.concatenate([[0], x]))
        d = ((d + 128) % 256) - 128
        return d.astype('<i1').tobytes()

class Instrument:
    def __init__(self, name, samples):
        self.name = name
        self.samples = samples

def _name(s, n):
    b = s.encode('latin-1', 'replace')[:n]
    return b + b'\0' * (n - len(b))

class Song:
    def __init__(self, name, channels, bpm=125, speed=6):
        self.name = name
        self.channels = channels
        self.bpm = bpm
        self.speed = speed
        self.patterns = []   # list of dict: rows, cells {(row, ch): [note, ins, vol, fx, par]}
        self.order = []
        self.restart = 0
        self.instruments = []

    def add_pattern(self, rows, cells):
        self.patterns.append({'rows': rows, 'cells': cells})
        return len(self.patterns) - 1

    def add_instrument(self, ins):
        self.instruments.append(ins)
        return len(self.instruments)   # 1-based

    def to_bytes(self):
        out = bytearray()
        out += b'Extended Module: '
        out += _name(self.name, 20)
        out += b'\x1a'
        out += _name('FastTracker v2.00', 20)
        out += struct.pack('<H', 0x0104)
        order = list(self.order)
        out += struct.pack('<IHHHHHHHH', 276, len(order), self.restart, self.channels,
                           len(self.patterns), len(self.instruments), 1, self.speed, self.bpm)
        table = order + [0] * (256 - len(order))
        out += bytes(table)
        for p in self.patterns:
            data = bytearray()
            for r in range(p['rows']):
                for c in range(self.channels):
                    cell = p['cells'].get((r, c))
                    if cell is None:
                        data.append(0x80)
                        continue
                    note, ins, vol, fx, par = cell
                    flags = 0x80
                    if note: flags |= 1
                    if ins: flags |= 2
                    if vol: flags |= 4
                    if fx: flags |= 8
                    if par: flags |= 16
                    if flags == 0x9F:
                        data += bytes([note, ins, vol, fx, par])
                    else:
                        data.append(flags)
                        for bit, val in ((1, note), (2, ins), (4, vol), (8, fx), (16, par)):
                            if flags & bit:
                                data.append(val)
            out += struct.pack('<IBHH', 9, 0, p['rows'], len(data))
            out += data
        for ins in self.instruments:
            n = len(ins.samples)
            if n == 0:
                out += struct.pack('<I', 29) + _name(ins.name, 22) + struct.pack('<BH', 0, 0)
                continue
            hdr = bytearray()
            hdr += struct.pack('<I', 263) + _name(ins.name, 22) + struct.pack('<BH', 0, n)
            hdr += struct.pack('<I', 40)
            hdr += bytes(96)            # all notes -> sample 0
            hdr += bytes(48) + bytes(48)  # envelope points
            hdr += bytes([0, 0])        # num points
            hdr += bytes([0, 0, 0, 0, 0, 0])  # sustain/loop
            hdr += bytes([0, 0])        # env types
            hdr += bytes([0, 0, 0, 0])  # auto-vibrato
            hdr += struct.pack('<H', 0)  # fadeout
            hdr += bytes(263 - len(hdr))
            out += hdr
            datas = []
            for s in ins.samples:
                raw = s.pcm()
                width = 2 if s.bits16 else 1
                flags = s.loop_type | (0x10 if s.bits16 else 0)
                out += struct.pack('<IIIBbBBbB', len(s.data) * width, s.loop_start * width,
                                   s.loop_len * width, s.volume, s.finetune, flags,
                                   s.panning, s.relnote, 0) + _name(s.name, 22)
                datas.append(raw)
            for raw in datas:
                out += raw
        return bytes(out)

    def save(self, path):
        with open(path, 'wb') as f:
            f.write(self.to_bytes())

NOTE_NAMES = ['C-', 'C#', 'D-', 'D#', 'E-', 'F-', 'F#', 'G-', 'G#', 'A-', 'A#', 'B-']

def note_num(s):
    """'C-4' -> 49, 'off' -> 97"""
    if s in ('off', '===', 'OFF'):
        return 97
    name = s[:2]
    if len(s) == 2:
        name = s[0] + '-'
        octave = int(s[1])
    else:
        octave = int(s[2])
    return NOTE_NAMES.index(name) + 12 * octave + 1
