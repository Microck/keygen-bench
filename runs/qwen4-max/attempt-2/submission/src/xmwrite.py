"""Minimal XM (FastTracker II) module writer -- layout matches ft2-clone output."""
import numpy as np, struct

def _pad(b, n, fill=b' '):
    b = b.encode() if isinstance(b, str) else b
    return (b + fill*n)[:n]

class Sample:
    def __init__(self, name, data, volume=64, panning=128, finetune=0, relnote=0,
                 loop_start=0, loop_length=0, loop_type=0, bits=8):
        self.name = name
        self.data = np.asarray(data, dtype=np.int16)
        self.volume = volume          # 0..64
        self.panning = panning        # 0..255
        self.finetune = finetune      # -128..127 (1/128 semitone)
        self.relnote = relnote        # -96..95
        self.loop_start = loop_start
        self.loop_length = loop_length
        self.loop_type = loop_type    # 0 none, 1 forward, 2 pingpong
        self.bits = bits

class Instrument:
    def __init__(self, name, samples):
        self.name = name
        self.samples = samples

class Pattern:
    def __init__(self, rows=64, channels=4):
        self.rows = rows
        self.channels = channels
        self.cells = {}   # (row,ch) -> (note, inst, volbyte, effect, param)
    def set(self, row, ch, note=0, inst=0, vol=0, eff=0, param=0):
        if note==0 and inst==0 and vol==0 and eff==0 and param==0:
            self.cells.pop((row,ch), None)
        else:
            self.cells[(row,ch)] = (note, inst, vol, eff, param)
    def pack(self):
        out = bytearray()
        for r in range(self.rows):
            for c in range(self.channels):
                cell = self.cells.get((r,c))
                if cell is None:
                    out.append(0x80); continue
                note, inst, vol, eff, param = cell
                mask = 0x80
                if note: mask |= 1
                if inst: mask |= 2
                if vol: mask |= 4
                if eff or param: mask |= 8
                if param: mask |= 16
                out.append(mask)
                if note: out.append(note)
                if inst: out.append(inst)
                if vol: out.append(vol)
                if eff or param: out.append(eff)
                if param: out.append(param)
        return bytes(out)

class Module:
    def __init__(self, name, channels, instruments, patterns, orders, speed=6, bpm=125, restart=0):
        self.name = name; self.channels = channels
        self.instruments = instruments; self.patterns = patterns
        self.orders = orders; self.speed = speed; self.bpm = bpm; self.restart = restart
    def save(self, path):
        out = bytearray()
        out += b'Extended Module: '
        out += _pad(self.name, 20)
        out += b'\x1a'
        out += _pad('Fasttracker II clone', 20)
        out += struct.pack('<HI', 0x0104, 276)
        out += struct.pack('<8H', len(self.orders), self.restart, self.channels,
                           len(self.patterns), len(self.instruments), 1, self.speed, self.bpm)
        out += _pad(bytes(self.orders), 256, b'\0')
        for p in self.patterns:
            data = p.pack()
            out += struct.pack('<IBHH', 9, 0, p.rows, len(data))
            out += data
        for ins in self.instruments:
            ns = len(ins.samples)
            body = bytearray()
            body += struct.pack('<I', 40)
            body += bytes(96)                       # note->sample map (all sample 0)
            # default (disabled) envelopes, copied from ft2-clone defaults
            ve = [(0,48),(4,64),(8,44),(14,8),(24,22),(32,8)] + [(60+10*i,0) for i in range(6)]
            pe = [(0,32),(10,40),(30,24)] + [(50+10*i,32) for i in range(9)]
            body += struct.pack('<24H', *[v for pt in ve[:12] for v in pt])
            body += struct.pack('<24H', *[v for pt in pe[:12] for v in pt])
            body += struct.pack('<14B', 6,6,2,3,5,2,3,5,0,0,0,0,0,0)
            body += struct.pack('<H', 128)          # fadeout
            body += bytes(22)                       # reserved
            assert len(body) == 234, len(body)
            isz = 29 + len(body)
            out += struct.pack('<I', isz)
            out += _pad(ins.name, 22, b'\0')
            out += struct.pack('<BH', 0, ns)
            out += body
            for s in ins.samples:
                typ = s.loop_type | (0x10 if s.bits == 16 else 0)
                out += struct.pack('<III', len(s.data), s.loop_start, s.loop_length)
                out += struct.pack('<6B', s.volume, s.finetune & 255, typ, s.panning,
                                   s.relnote & 255, 0)
                out += _pad(s.name, 22, b'\0')
            for s in ins.samples:
                if s.bits == 16:
                    d = s.data.astype(np.int32)
                    delta = np.diff(np.concatenate(([0], d))).astype(np.int16)
                    out += delta.tobytes()
                else:
                    d = np.clip(np.rint(s.data.astype(np.float64) / 256.0), -128, 127).astype(np.int32)
                    delta = np.diff(np.concatenate(([0], d))).astype(np.int8)
                    out += delta.tobytes()
        open(path, 'wb').write(bytes(out))
        return len(out)

def volbyte(v):
    """volume column byte for volume 0..64"""
    return 0x10 + max(0, min(64, int(v)))
