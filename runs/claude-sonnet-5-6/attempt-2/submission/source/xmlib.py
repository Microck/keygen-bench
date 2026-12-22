"""Minimal XM (FastTracker II) writer: instruments with one sample each, patterns, order."""
import struct
import numpy as np

C4_RATE = 8363.0  # playback rate of XM note C-4 with relnote 0 / finetune 0


def note_num(name):
    """'C-4' -> 49, 'F#5' -> 67 ..."""
    pcs = {'C-': 0, 'C#': 1, 'D-': 2, 'D#': 3, 'E-': 4, 'F-': 5, 'F#': 6,
           'G-': 7, 'G#': 8, 'A-': 9, 'A#': 10, 'B-': 11}
    return int(name[2]) * 12 + pcs[name[:2]] + 1


def tuning_for(rate, base_note):
    """relnote/finetune so that pattern note `base_note` plays the sample at `rate` Hz."""
    semis = 12 * np.log2(rate / C4_RATE) + (49 - base_note)
    rel = int(np.floor(semis + 0.5))
    fine = int(round((semis - rel) * 128))
    if fine > 127:
        rel += 1
        fine -= 128
    if fine < -128:
        rel -= 1
        fine += 128
    assert -96 <= rel <= 95, rel
    return rel, fine


class Sample:
    def __init__(self, name, data, rate, base_note, volume=64, panning=128,
                 loop_start=None, loop_len=None, pingpong=False):
        data = np.asarray(data, dtype=np.float64)
        self.name = name
        self.pcm = np.clip(np.round(data * 32767.0), -32768, 32767).astype(np.int16)
        self.rate = rate
        self.base_note = base_note
        self.relnote, self.finetune = tuning_for(rate, base_note)
        self.volume = volume
        self.panning = panning
        self.loop_start = loop_start
        self.loop_len = loop_len
        self.pingpong = pingpong


class Module:
    def __init__(self, name, channels, bpm, speed):
        self.name = name
        self.channels = channels
        self.bpm = bpm
        self.speed = speed
        self.instruments = []   # list of (name, Sample)
        self.patterns = []      # list of (rows, dict[(row,ch)] -> (note,ins,vol,fx,param))
        self.order = []
        self.restart = 0

    def add_instrument(self, name, sample):
        self.instruments.append((name, sample))
        return len(self.instruments)

    def add_pattern(self, rows, cells):
        self.patterns.append((rows, cells))
        return len(self.patterns) - 1

    def to_bytes(self):
        out = bytearray()
        out += b'Extended Module: '
        out += self.name.encode('latin1')[:20].ljust(20, b' ')
        out += b'\x1a'
        out += b'FastTracker v2.00   '
        out += struct.pack('<H', 0x0104)
        order = list(self.order)
        out += struct.pack('<IHHHHHHHH', 276, len(order), self.restart, self.channels,
                           len(self.patterns), len(self.instruments), 1, self.speed, self.bpm)
        out += bytes(order).ljust(256, b'\x00')
        for rows, cells in self.patterns:
            data = bytearray()
            for r in range(rows):
                for c in range(self.channels):
                    cell = cells.get((r, c))
                    if cell is None:
                        data.append(0x80)
                        continue
                    note, ins, vol, fx, param = cell
                    mask = 0x80
                    body = bytearray()
                    if note:
                        mask |= 1
                        body.append(note)
                    if ins:
                        mask |= 2
                        body.append(ins)
                    if vol:
                        mask |= 4
                        body.append(vol)
                    if fx:
                        mask |= 8
                        body.append(fx)
                    if param:
                        mask |= 16
                        body.append(param)
                    data.append(mask)
                    data += body
            out += struct.pack('<IBHH', 9, 0, rows, len(data))
            out += data
        for iname, s in self.instruments:
            hdr = bytearray()
            hdr += iname.encode('latin1')[:22].ljust(22, b'\x00')
            hdr += struct.pack('<BH', 0, 1)
            hdr += struct.pack('<I', 40)
            hdr += bytes(96)                 # all notes -> sample 0
            hdr += bytes(48) + bytes(48)     # envelopes (disabled)
            hdr += bytes([0, 0, 0, 0, 0, 0, 0, 0, 0, 0])  # counts, points, types
            hdr += bytes([0, 0, 0, 0])       # auto-vibrato
            hdr += struct.pack('<H', 0)      # fadeout
            hdr += bytes(22)
            out += struct.pack('<I', len(hdr) + 4) + hdr
            pcm = s.pcm
            nbytes = len(pcm) * 2
            flags = 0x10
            ls = ll = 0
            if s.loop_start is not None:
                flags |= 2 if s.pingpong else 1
                ls, ll = s.loop_start * 2, s.loop_len * 2
                assert s.loop_start + s.loop_len <= len(pcm)
            out += struct.pack('<IIIBbBBbB', nbytes, ls, ll, s.volume, s.finetune, flags,
                               s.panning, s.relnote, 0)
            out += s.name.encode('latin1')[:22].ljust(22, b'\x00')
            delta = np.diff(pcm.astype(np.int32), prepend=0).astype(np.int16)
            out += delta.astype('<i2').tobytes()
        return bytes(out)

    def write(self, path):
        with open(path, 'wb') as f:
            f.write(self.to_bytes())
