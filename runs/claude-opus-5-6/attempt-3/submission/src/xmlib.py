"""Tiny XM writer (FastTracker II v1.04 format) - everything the tune needs, nothing more."""
import struct
import numpy as np

NOTE_NAMES = ['C-', 'C#', 'D-', 'D#', 'E-', 'F-', 'F#', 'G-', 'G#', 'A-', 'A#', 'B-']
KEYOFF = 97


class Sample:
    def __init__(self, data, name='', vol=64, pan=128, rel=0, fine=0,
                 loop=None, pingpong=False, bits=16):
        self.data = np.asarray(data, dtype=np.float64)   # -1..1
        self.name, self.vol, self.pan, self.rel, self.fine = name, vol, pan, rel, fine
        self.loop = loop            # (start, length) in frames or None
        self.pingpong = pingpong
        self.bits = bits

    def encode(self):
        if self.bits == 16:
            q = np.clip(np.round(self.data * 32767), -32768, 32767).astype(np.int64)
            d = np.diff(np.concatenate([[0], q]))
            raw = (d & 0xFFFF).astype('<u2').tobytes()
        else:
            q = np.clip(np.round(self.data * 127), -128, 127).astype(np.int64)
            d = np.diff(np.concatenate([[0], q]))
            raw = (d & 0xFF).astype(np.uint8).tobytes()
        return raw

    def header(self):
        bps = 2 if self.bits == 16 else 1
        n = len(self.data) * bps
        ls = ll = 0
        typ = 0
        if self.loop:
            ls, ll = self.loop[0] * bps, self.loop[1] * bps
            typ = 2 if self.pingpong else 1
        if self.bits == 16:
            typ |= 16
        return struct.pack('<IIIBbBBbB', n, ls, ll, self.vol, self.fine, typ,
                           self.pan, self.rel, 0) + self.name.encode('latin1')[:22].ljust(22, b'\0')


class Instrument:
    def __init__(self, name, samples=(), keymap=None, venv=None, vsus=None, vloop=None,
                 penv=None, psus=None, ploop=None, fadeout=0, vib=(0, 0, 0, 0)):
        self.name = name
        self.samples = list(samples)
        self.keymap = keymap or [0] * 96
        self.venv, self.vsus, self.vloop = venv, vsus, vloop
        self.penv, self.psus, self.ploop = penv, psus, ploop
        self.fadeout = fadeout
        self.vib = vib              # type, sweep, depth, rate

    def encode(self):
        nm = self.name.encode('latin1')[:22].ljust(22, b'\0')
        if not self.samples:
            return struct.pack('<I', 29) + nm + struct.pack('<BH', 0, 0)
        out = struct.pack('<I', 263) + nm + struct.pack('<BH', 0, len(self.samples))
        out += struct.pack('<I', 40)
        out += bytes(self.keymap)

        def env(pts):
            b = b''
            pts = list(pts or [])
            for i in range(12):
                x, y = pts[i] if i < len(pts) else (0, 0)
                b += struct.pack('<HH', x, y)
            return b
        out += env(self.venv) + env(self.penv)

        def flags(pts, sus, loop):
            f = 0
            if pts:
                f |= 1
                if sus is not None:
                    f |= 2
                if loop is not None:
                    f |= 4
            return f
        vl = self.vloop or (0, 0)
        pl = self.ploop or (0, 0)
        out += bytes([len(self.venv or []), len(self.penv or []),
                      self.vsus or 0, vl[0], vl[1], self.psus or 0, pl[0], pl[1],
                      flags(self.venv, self.vsus, self.vloop),
                      flags(self.penv, self.psus, self.ploop)])
        out += bytes(self.vib)
        out += struct.pack('<H', self.fadeout)
        out += b'\0' * 22
        assert len(out) == 263, len(out)
        for s in self.samples:
            out += s.header()
        for s in self.samples:
            out += s.encode()
        return out


class Pattern:
    def __init__(self, rows, channels):
        self.rows, self.channels = rows, channels
        # note, inst, volcol, effect, param   (0 = empty)
        self.d = np.zeros((rows, channels, 5), dtype=np.int32)

    def encode(self):
        b = bytearray()
        for r in range(self.rows):
            for c in range(self.channels):
                n, i, v, e, p = (int(x) for x in self.d[r, c])
                if n and i and v and e and p:
                    b += bytes([n, i, v, e, p])
                    continue
                m = 0x80
                t = []
                for k, x in enumerate((n, i, v, e, p)):
                    if x:
                        m |= 1 << k
                        t.append(x)
                b.append(m)
                b += bytes(t)
        return struct.pack('<IBHH', 9, 0, self.rows, len(b)) + bytes(b)


class Module:
    def __init__(self, name, channels, speed=6, bpm=125, tracker='FastTracker v2.00   '):
        self.name, self.channels, self.speed, self.bpm = name, channels, speed, bpm
        self.patterns, self.instruments, self.order = [], [], []
        self.restart = 0
        self.tracker = tracker

    def save(self, path):
        h = b'Extended Module: ' + self.name.encode('latin1')[:20].ljust(20, b'\0') + b'\x1a'
        h += self.tracker.encode('latin1')[:20].ljust(20, b'\0') + struct.pack('<H', 0x0104)
        h += struct.pack('<IHHHHHHHH', 276, len(self.order), self.restart, self.channels,
                         len(self.patterns), len(self.instruments), 1, self.speed, self.bpm)
        h += bytes(self.order).ljust(256, b'\0')
        with open(path, 'wb') as f:
            f.write(h)
            for p in self.patterns:
                f.write(p.encode())
            for i in self.instruments:
                f.write(i.encode())


def note(s):
    """'C-4' / 'C#4' / 'A4' / 'Bb4' -> XM note number"""
    s = s.strip()
    names = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    n = names[s[0].upper()]
    k = 1
    while k < len(s) - 0 and s[k] in '#b-':
        if s[k] == '#':
            n += 1
        elif s[k] == 'b':
            n -= 1
        k += 1
    return n + 12 * int(s[k:]) + 1
