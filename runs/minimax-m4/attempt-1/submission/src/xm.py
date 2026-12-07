"""Minimal but faithful XM 1.04 writer (FastTracker II module format)."""
import struct
import numpy as np

NOTE_NAMES = ['C-', 'C#', 'D-', 'D#', 'E-', 'F-', 'F#', 'G-', 'G#', 'A-', 'A#', 'B-']
NOTE_INDEX = {n: i for i, n in enumerate(NOTE_NAMES)}


def n2num(name):
    """'C-4' -> 49 (XM note number, 1 = C-0).  '---' -> 0 (empty), '===' -> 97 (key off)."""
    if isinstance(name, int):
        return name
    if name in ('---', '', None):
        return 0
    if name == '===':
        return 97
    if name[1] == '#':
        pitch, rest = name[:2], name[2:]
    else:
        pitch, rest = name[0] + '-', name[1:]
    if rest.startswith('-'):
        rest = rest[1:]
    return int(rest) * 12 + NOTE_INDEX[pitch] + 1


def num2name(num):
    if num == 0:
        return '---'
    if num == 97:
        return '==='
    num -= 1
    return '%s%d' % (NOTE_NAMES[num % 12], num // 12)


class Sample:
    def __init__(self, data=None, name='', volume=64, finetune=0, panning=128,
                 relative_note=0, loop_start=0, loop_length=0, loop_type=0, bits16=True):
        self.data = np.zeros(0, dtype=np.float64) if data is None else np.asarray(data, dtype=np.float64)
        self.name = name
        self.volume = volume
        self.finetune = finetune
        self.panning = panning
        self.relative_note = relative_note
        self.loop_start = loop_start      # in samples (frames)
        self.loop_length = loop_length    # in samples (frames)
        self.loop_type = loop_type        # 0 none, 1 forward, 2 pingpong
        self.bits16 = bits16

    def encode(self):
        if self.bits16:
            q = np.clip(np.round(self.data * 32767.0), -32768, 32767).astype(np.int16)
            d = np.diff(q, prepend=np.int16(0)).astype(np.int16)
            raw = d.astype('<i2').tobytes()
            bytes_per = 2
        else:
            q = np.clip(np.round(self.data * 127.0), -128, 127).astype(np.int8)
            d = np.diff(q, prepend=np.int8(0)).astype(np.int8)
            raw = d.astype(np.int8).tobytes()
            bytes_per = 1
        typ = self.loop_type & 3
        if self.bits16:
            typ |= 16
        hdr = struct.pack('<IIIBbBBbB22s',
                          len(raw), self.loop_start * bytes_per, self.loop_length * bytes_per,
                          self.volume, self.finetune, typ, self.panning,
                          self.relative_note, 0, self.name.encode('latin-1', 'replace')[:22].ljust(22, b'\0'))
        assert len(hdr) == 40
        return hdr + raw


class Instrument:
    def __init__(self, name='', samples=None, keymap=None, vol_env=None, pan_env=None,
                 vol_type=0, pan_type=0, vol_sustain=0, vol_loop=(0, 0),
                 pan_sustain=0, pan_loop=(0, 0),
                 vib_type=0, vib_sweep=0, vib_depth=0, vib_rate=0, fadeout=0):
        self.name = name
        self.samples = samples or []
        # keymap: list of 96 sample indices (0-based)
        self.keymap = keymap
        self.vol_env = vol_env or []      # list of (x, y)
        self.pan_env = pan_env or []
        self.vol_type = vol_type
        self.pan_type = pan_type
        self.vol_sustain = vol_sustain
        self.vol_loop = vol_loop
        self.pan_sustain = pan_sustain
        self.pan_loop = pan_loop
        self.vib_type = vib_type
        self.vib_sweep = vib_sweep
        self.vib_depth = vib_depth
        self.vib_rate = vib_rate
        self.fadeout = fadeout

    def encode(self):
        name = self.name.encode('latin-1', 'replace')[:22].ljust(22, b'\0')
        ns = len(self.samples)
        if ns == 0:
            return struct.pack('<I22sBH', 29, name, 0, 0)
        head = struct.pack('<I22sBHI', 263, name, 0, ns, 40)
        if self.keymap is None:
            km = bytes(96)
        else:
            km = bytes(int(v) & 0xFF for v in self.keymap)
            assert len(km) == 96
        ve = np.zeros((12, 2), dtype='<u2')
        for i, (x, y) in enumerate(self.vol_env[:12]):
            ve[i] = (x, y)
        pe = np.zeros((12, 2), dtype='<u2')
        for i, (x, y) in enumerate(self.pan_env[:12]):
            pe[i] = (x, y)
        rest = struct.pack('<BBBBBBBBBBBBBBH22s',
                           len(self.vol_env[:12]), len(self.pan_env[:12]),
                           self.vol_sustain, self.vol_loop[0], self.vol_loop[1],
                           self.pan_sustain, self.pan_loop[0], self.pan_loop[1],
                           self.vol_type, self.pan_type,
                           self.vib_type, self.vib_sweep, self.vib_depth, self.vib_rate,
                           self.fadeout, b'\0' * 22)
        out = head + km + ve.tobytes() + pe.tobytes() + rest
        assert len(out) == 263, len(out)
        # XM stores all sample headers first, then all sample data
        enc = [s.encode() for s in self.samples]
        for e in enc:
            out += e[:40]
        for e in enc:
            out += e[40:]
        return out


class Pattern:
    def __init__(self, rows=64, channels=8):
        self.rows = rows
        self.channels = channels
        # cells[row][ch] = [note, inst, vol, eff, param]
        self.cells = [[[0, 0, 0, 0, 0] for _ in range(channels)] for _ in range(rows)]

    def set(self, row, ch, note=0, inst=0, vol=0, eff=0, param=0):
        c = self.cells[row][ch]
        c[0] = n2num(note)
        c[1] = inst
        c[2] = vol
        c[3] = eff
        c[4] = param

    def get(self, row, ch):
        return self.cells[row][ch]

    def encode(self):
        data = bytearray()
        for row in self.cells:
            for c in row:
                if c[0] == 0 and c[1] == 0 and c[2] == 0 and c[3] == 0 and c[4] == 0:
                    data.append(0x80)
                else:
                    data.append(0xFF)
                    data += bytes([c[0] & 0xFF, c[1] & 0xFF, c[2] & 0xFF, c[3] & 0xFF, c[4] & 0xFF])
        hdr = struct.pack('<IBHH', 9, 0, self.rows, len(data))
        return hdr + bytes(data)


class Module:
    def __init__(self, name='untitled', channels=8, bpm=125, speed=6, tracker='FastTracker II 2.14'):
        self.name = name
        self.tracker = tracker
        self.channels = channels
        self.bpm = bpm
        self.speed = speed
        self.restart = 0
        self.linear = True
        self.patterns = []
        self.instruments = []
        self.order = []

    def new_pattern(self, rows=64):
        p = Pattern(rows, self.channels)
        self.patterns.append(p)
        return len(self.patterns) - 1

    def encode(self):
        assert len(self.patterns) <= 256 and len(self.instruments) <= 128
        assert len(self.order) <= 256
        hdr = b'Extended Module: '
        hdr += self.name.encode('latin-1', 'replace')[:20].ljust(20, b'\0')
        hdr += b'\x1a'
        hdr += self.tracker.encode('latin-1', 'replace')[:20].ljust(20, b'\0')
        hdr += struct.pack('<HIHHHHHHHH', 0x0104, 276, len(self.order), self.restart,
                           self.channels, len(self.patterns), len(self.instruments),
                           1 if self.linear else 0, self.speed, self.bpm)
        order = bytes(self.order) + bytes(256 - len(self.order))
        out = bytearray(hdr + order)
        assert len(out) == 336
        for p in self.patterns:
            out += p.encode()
        for i in self.instruments:
            out += i.encode()
        return bytes(out)

    def save(self, path):
        with open(path, 'wb') as f:
            f.write(self.encode())
