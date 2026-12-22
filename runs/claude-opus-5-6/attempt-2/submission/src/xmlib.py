"""Minimal but complete XM writer (envelopes, keymaps, 16-bit samples) + helpers."""
import os, struct, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
import numpy as np

def pstr(s, n):
    b = s.encode('latin-1', 'replace')[:n]
    return b + b' ' * 0 + b'\0' * (n - len(b))

class Sample:
    def __init__(s, data, name='', rate=44100, root=60, vol=64, pan=128, loop=None, bits=16, tune=0.0):
        """data float -1..1; root = midi note that the data sounds at when played at `rate`."""
        s.data = np.asarray(data, dtype=np.float64); s.name = name; s.vol = vol; s.pan = pan
        s.loop = loop; s.bits = bits
        # semitone offset such that pattern note (midi) == sounding midi pitch
        # playing C-4 (midi 60) with rel 0 => 8363 Hz.  want pattern midi m -> rate*2^((m-root)/12)
        off = 12 * np.log2(rate / 8363.0) + (60 - root) + tune
        q = int(round(off * 16))                    # FT2 resolves 1/16 semitone
        rel = int(np.floor(q / 16 + 0.5)); fine = (q - rel * 16) * 8
        if fine > 127: rel += 1; fine -= 128
        s.rel = rel; s.fine = fine

class Instrument:
    def __init__(s, name, samples=None, keymap=None, venv=None, vsus=None, vloop=None,
                 penv=None, psus=None, ploop=None, fade=0, vib=(0, 0, 0, 0)):
        s.name = name; s.samples = samples or []; s.keymap = keymap
        s.venv = venv; s.vsus = vsus; s.vloop = vloop
        s.penv = penv; s.psus = psus; s.ploop = ploop; s.fade = fade; s.vib = vib

    def pack(s):
        n = len(s.samples)
        if n == 0:
            return struct.pack('<I22sBH', 29, pstr(s.name, 22), 0, 0)
        out = struct.pack('<I22sBHI', 263, pstr(s.name, 22), 0, n, 40)
        km = [0] * 96
        if s.keymap:
            for i in range(96):
                km[i] = s.keymap(i + 12)  # xm note i (0=C-0) -> midi 12 = C0
        out += bytes(km)
        def env(points):
            pts = list(points or [])[:12]
            b = b''
            for x, y in pts: b += struct.pack('<HH', int(x), int(y))
            return b + b'\0' * (48 - len(b)), len(pts)
        ve, nv = env(s.venv); pe, npn = env(s.penv)
        out += ve + pe
        vt = (1 if nv else 0) | (2 if s.vsus is not None else 0) | (4 if s.vloop else 0)
        pt = (1 if npn else 0) | (2 if s.psus is not None else 0) | (4 if s.ploop else 0)
        vl = s.vloop or (0, 0); pl = s.ploop or (0, 0)
        out += bytes([nv, npn, s.vsus or 0, vl[0], vl[1], s.psus or 0, pl[0], pl[1], vt, pt])
        out += bytes(s.vib)  # type, sweep, depth, rate
        out += struct.pack('<H', s.fade) + b'\0' * 22
        assert len(out) == 263, len(out)
        datas = b''
        for sm in s.samples:
            if sm.bits == 16:
                q = np.clip(np.round(sm.data * 32767), -32768, 32767).astype(np.int64)
                d = np.diff(np.concatenate([[0], q])) & 0xFFFF
                raw = d.astype('<u2').tobytes(); bps = 2
            else:
                q = np.clip(np.round(sm.data * 127), -128, 127).astype(np.int64)
                d = np.diff(np.concatenate([[0], q])) & 0xFF
                raw = d.astype(np.uint8).tobytes(); bps = 1
            ls, ll, lt = 0, 0, 0
            if sm.loop:
                ls, ll = sm.loop[0], sm.loop[1]; lt = sm.loop[2] if len(sm.loop) > 2 else 1
            out += struct.pack('<IIIBbBBbB22s', len(raw), ls * bps, ll * bps, sm.vol, sm.fine,
                               lt | (16 if sm.bits == 16 else 0), sm.pan, sm.rel, 0, pstr(sm.name, 22))
            datas += raw
        return out + datas

class Module:
    def __init__(s, name, channels, speed=6, bpm=125):
        s.name = name; s.ch = channels; s.speed = speed; s.bpm = bpm
        s.patterns = []; s.order = []; s.restart = 0; s.instruments = []

    def pack(s):
        out = b'Extended Module: ' + pstr(s.name, 20) + b'\x1a' + b'FastTracker v2.00   ' + struct.pack('<H', 0x0104)
        out += struct.pack('<IHHHHHHHH', 276, len(s.order), s.restart, s.ch, len(s.patterns), len(s.instruments), 1, s.speed, s.bpm)
        out += bytes(s.order) + b'\0' * (256 - len(s.order))
        for p in s.patterns:   # p: list of rows; row: list of cells (n,i,v,e,p)
            d = bytearray()
            for row in p:
                for c in row:
                    n, i, v, e, x = c
                    if n and i and v and e and x:
                        d += bytes([n, i, v, e, x])
                    else:
                        m = 0x80 | (1 if n else 0) | (2 if i else 0) | (4 if v else 0) | (8 if e else 0) | (16 if x else 0)
                        d.append(m)
                        for t in (n, i, v, e, x):
                            if t: d.append(t)
            out += struct.pack('<IBHH', 9, 0, len(p), len(d)) + bytes(d)
        for i in s.instruments: out += i.pack()
        return out

def ft2(calls, check=True):
    path = os.path.join(HERE, '_batch.json')
    json.dump([{'name': n, 'arguments': a} for n, a in calls], open(path, 'w'))
    r = subprocess.run(['ft2', 'batch', path], capture_output=True, text=True)
    if check and r.returncode: raise RuntimeError(r.stdout + r.stderr)
    return r.stdout

def render(xm, wav, **kw):
    a = dict(path=wav, rate=44100, bits=32); a.update(kw)
    return ft2([('module_load', {'path': xm}), ('module_render', a)])

def readwav(path):
    b = memoryview(open(path, 'rb').read())
    pos = 12; fmt = None
    while pos < len(b) - 8:
        cid = bytes(b[pos:pos+4]); sz = struct.unpack('<I', b[pos+4:pos+8])[0]
        if cid == b'fmt ': fmt = struct.unpack('<HHIIHH', b[pos+8:pos+24])
        if cid == b'data':
            raw = b[pos+8:pos+8+sz]; break
        pos += 8 + sz + (sz & 1)
    f, ch, rate, _, _, bits = fmt
    if bits == 32: x = np.frombuffer(raw, '<f4') if f == 3 else np.frombuffer(raw, '<i4') / 2**31
    elif bits == 16: x = np.frombuffer(raw, '<i2') / 32768.0
    else:
        u = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        x = ((u[:,0] | (u[:,1] << 8) | (u[:,2] << 16)) << 8 >> 8) / 2**23
    return x.reshape(-1, ch), rate
