"""Minimal, complete XM writer (FastTracker II v1.04 layout)."""
import struct
import numpy as np

NOTE_OFF = 97

class Sample:
    def __init__(self, name, data, loop=None, vol=64, pan=128, rel=0, fine=0, pingpong=False):
        self.name = name; self.data = np.asarray(data)  # float -1..1
        self.loop = loop            # (start, length) in frames or None
        self.vol = vol; self.pan = pan; self.rel = rel; self.fine = fine; self.pingpong = pingpong

class Instrument:
    def __init__(self, name, samples=None, keymap=None, venv=None, vsus=None, vloop=None,
                 penv=None, psus=None, ploop=None, fadeout=0, vib=(0, 0, 0, 0)):
        self.name = name; self.samples = samples or []
        self.keymap = keymap or [0]*96
        self.venv = venv; self.vsus = vsus; self.vloop = vloop
        self.penv = penv; self.psus = psus; self.ploop = ploop
        self.fadeout = fadeout; self.vib = vib   # type, sweep, depth, rate

class Pattern:
    def __init__(self, rows, channels):
        self.rows = rows; self.ch = channels
        self.d = np.zeros((rows, channels, 5), dtype=np.uint8)

def _env_bytes(env):
    b = b''
    pts = list(env or [])
    for i in range(12):
        x, y = pts[i] if i < len(pts) else (0, 0)
        b += struct.pack('<HH', int(x), int(y))
    return b

def _enc(sample):
    x = np.clip(np.round(sample.data*32767.0), -32768, 32767).astype(np.int32)
    d = np.diff(np.concatenate([[0], x]))
    return (d & 0xFFFF).astype('<u2').tobytes()

def write_xm(path, name, patterns, order, instruments, channels, speed, bpm, restart=0,
             tracker='FastTracker v2.00   '):
    o = b'Extended Module: ' + name.encode('latin1')[:20].ljust(20, b'\0') + b'\x1a'
    o += tracker.encode('latin1')[:20].ljust(20)
    o += struct.pack('<H', 0x0104)
    o += struct.pack('<IHHHHHHHH', 276, len(order), restart, channels, len(patterns),
                     len(instruments), 1, speed, bpm)
    o += bytes(order).ljust(256, b'\0')
    for p in patterns:
        out = bytearray()
        for r in range(p.rows):
            for c in range(channels):
                n, i, v, e, q = (int(z) for z in p.d[r, c])
                mask = (1 if n else 0) | (2 if i else 0) | (4 if v else 0) | (8 if e else 0) | (16 if q else 0)
                if mask == 31:
                    out += bytes((n, i, v, e, q))
                else:
                    out.append(0x80 | mask)
                    for bit, val in ((1, n), (2, i), (4, v), (8, e), (16, q)):
                        if mask & bit: out.append(val)
        assert len(out) < 65536, 'pattern too large'
        o += struct.pack('<IBHH', 9, 0, p.rows, len(out)) + bytes(out)
    for ins in instruments:
        ns = len(ins.samples)
        if ns == 0:
            o += struct.pack('<I', 29) + ins.name.encode('latin1')[:22].ljust(22, b'\0') + struct.pack('<BH', 0, 0)
            continue
        h = struct.pack('<I', 263) + ins.name.encode('latin1')[:22].ljust(22, b'\0') + struct.pack('<BH', 0, ns)
        h += struct.pack('<I', 40) + bytes(ins.keymap)
        h += _env_bytes(ins.venv) + _env_bytes(ins.penv)
        vt = (1 if ins.venv else 0) | (2 if ins.vsus is not None else 0) | (4 if ins.vloop else 0)
        pt = (1 if ins.penv else 0) | (2 if ins.psus is not None else 0) | (4 if ins.ploop else 0)
        vl = ins.vloop or (0, 0); pl = ins.ploop or (0, 0)
        h += struct.pack('<8B', len(ins.venv or []), len(ins.penv or []), ins.vsus or 0, vl[0], vl[1],
                         ins.psus or 0, pl[0], pl[1])
        h += struct.pack('<BB', vt, pt) + struct.pack('<4B', *ins.vib)
        h += struct.pack('<H', ins.fadeout) + b'\0'*22
        assert len(h) == 263
        o += h
        datas = []
        for s in ins.samples:
            n = len(s.data)
            typ = 16
            ls = ll = 0
            if s.loop:
                ls, ll = s.loop
                assert ls+ll <= n, s.name
                typ |= 2 if s.pingpong else 1
                n = ls+ll                 # drop anything after the loop
            d = Sample(s.name, s.data[:n])
            o += struct.pack('<IIIBbBBbB', n*2, ls*2, ll*2, int(s.vol), int(s.fine), typ, int(s.pan), int(s.rel), 0)
            o += s.name.encode('latin1')[:22].ljust(22, b'\0')
            datas.append(_enc(d))
        o += b''.join(datas)
    with open(path, 'wb') as f:
        f.write(o)
    return len(o)

def tune_for(rate, base_note_midi=60):
    """relative note + finetune so that XM note C-4 (key 49) sounds a sample recorded at `rate`
    whose pitch is base_note_midi, i.e. key k plays midi k+11 correctly."""
    semis = 12*np.log2(rate/8363.0) + (60 - base_note_midi)
    rel = int(np.round(semis)); fine = int(np.round((semis-rel)*128))
    fine = max(-128, min(127, fine))
    return rel, fine
