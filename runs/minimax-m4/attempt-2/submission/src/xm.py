"""Minimal, standard-conformant FastTracker II .XM writer (16-bit samples)."""
import struct
import numpy as np

NOTE_NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def note_num(name):
    """'C-4' / 'C#5' / 'Bb3' -> XM note number (C-0 == 1)."""
    if isinstance(name, (int, np.integer)):
        return int(name)
    s = name.strip().replace('-', '')
    pc = NOTE_NAMES[s[0].upper()]
    i = 1
    while i < len(s) and s[i] in '#b':
        pc += 1 if s[i] == '#' else -1
        i += 1
    octv = int(s[i:])
    n = 1 + 12 * octv + pc
    if not (1 <= n <= 96):
        raise ValueError('note out of range: %s (%d)' % (name, n))
    return n


def note_name(n):
    names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    n = int(n) - 1
    return '%s%d' % (names[n % 12], n // 12)


class Sample:
    def __init__(self, name, pcm, sr=44100, volume=64, panning=128,
                 loop=None, loop_type=0, pitch=49, finetune=0, relnote=None):
        """pcm: float array in -1..1 (mono).  loop=(start, length) in frames.
        pitch: XM note number at which the sample plays back at its native rate.
        loop_type: 0 none, 1 forward, 2 ping-pong."""
        self.name = name
        self.pcm = np.asarray(pcm, dtype=np.float64)
        self.sr = sr
        self.volume = volume
        self.panning = panning
        self.loop = loop
        self.loop_type = loop_type
        self.pitch = pitch
        self.finetune = finetune
        self.relnote = relnote

    def tuning(self):
        """(relative note, finetune) so that note `pitch` plays at native rate."""
        if self.relnote is not None:
            return self.relnote, self.finetune
        # native rate at note `pitch` (relative note is measured from C-4)
        semis = 12.0 * np.log2(self.sr / 8363.0) - (self.pitch - 49)
        rel = int(round(semis))
        ft = int(round((semis - rel) * 128.0))
        return rel, self.finetune + ft


class Instrument:
    def __init__(self, name, sample, vol_env=None, pan_env=None,
                 vol_sustain=None, vol_loop=None, fadeout=0,
                 vib_type=0, vib_sweep=0, vib_depth=0, vib_rate=0):
        self.name = name
        self.sample = sample
        self.vol_env = vol_env or []          # list of (x_ticks, y_0..64)
        self.pan_env = pan_env or []
        self.vol_sustain = vol_sustain        # index of sustain point
        self.vol_loop = vol_loop              # (start_idx, end_idx)
        self.fadeout = fadeout
        self.vib = (vib_type, vib_sweep, vib_depth, vib_rate)


class Pattern:
    def __init__(self, rows=64, channels=10):
        self.rows = rows
        self.channels = channels
        self.cells = [[(0, 0, None, 0, 0) for _ in range(channels)]
                      for _ in range(rows)]

    def set(self, ch, row, note=0, inst=0, vol=None, fx=0, fxp=0):
        if not (0 <= row < self.rows):
            raise ValueError('row %d out of range' % row)
        self.cells[row][ch] = (note, inst, vol, fx, fxp)

    def get(self, ch, row):
        return self.cells[row][ch]


def _pack_pattern(pat):
    data = bytearray()
    for row in pat.cells:
        for (note, inst, vol, fx, fxp) in row:
            flags = 0
            b = []
            if note:
                flags |= 1
                b.append(note & 0xFF)
            if inst:
                flags |= 2
                b.append(inst & 0xFF)
            if vol is not None:
                flags |= 4
                b.append(0x10 + max(0, min(64, int(vol))))
            if fx or fxp:
                flags |= 8
                b.append(fx & 0xFF)
                flags |= 16
                b.append(fxp & 0xFF)
            if flags == 0:
                data.append(0x80)
            else:
                data.append(0x80 | flags)
                data += bytes(b)
    return bytes(data)


def _pack_env(points):
    out = bytearray()
    for i in range(12):
        if i < len(points):
            x, y = points[i]
            out += struct.pack('<HH', int(x), int(y))
        else:
            out += b'\0\0\0\0'
    return bytes(out)


def write_xm(path, name, instruments, patterns, order, bpm=125, speed=6,
             restart=0, tracker='FastTracker II 2.14   ', engine_header=True):
    """engine_header: write speed/BPM in the order this FT2 build reads them
    (offset 76 = speed, 78 = BPM).  The song also sets both with Fxx on its
    first row, so either header convention plays at the intended tempo."""
    nch = patterns[0].channels
    npat = max(order) + 1
    assert len(patterns) == npat, (len(patterns), npat)
    for p in patterns:
        assert p.channels == nch
    out = bytearray()
    out += b'Extended Module: '
    out += name.encode('latin-1')[:20].ljust(20, b'\0')
    out += b'\x1a'
    out += tracker.encode('latin-1')[:20].ljust(20, b' ')
    t1, t2 = (speed, bpm) if engine_header else (bpm, speed)
    out += struct.pack('<HIHHHHHHHH', 0x0104, 276, len(order), restart, nch,
                       npat, len(instruments), 1, t1, t2)
    order_tab = bytearray(256)
    for i, p in enumerate(order):
        order_tab[i] = p
    out += bytes(order_tab)
    assert len(out) == 60 + 276, len(out)
    for p in patterns:
        data = _pack_pattern(p)
        out += struct.pack('<IBHH', 9, 0, p.rows, len(data))
        out += data
    for ins in instruments:
        s = ins.sample
        hdr = bytearray()
        hdr += ins.name.encode('latin-1')[:22].ljust(22, b'\0')
        hdr += b'\0'                                   # type
        hdr += struct.pack('<H', 1)                    # number of samples
        hdr += struct.pack('<I', 40)                   # sample header size
        hdr += bytes(96)                               # key map (all -> sample 0)
        hdr += _pack_env(ins.vol_env)
        hdr += _pack_env(ins.pan_env)
        vflags = 0
        if ins.vol_env:
            vflags |= 1
            if ins.vol_sustain is not None:
                vflags |= 2
            if ins.vol_loop is not None:
                vflags |= 4
        pflags = 1 if ins.pan_env else 0
        hdr += struct.pack('<14B',
                           len(ins.vol_env), len(ins.pan_env),
                           ins.vol_sustain or 0,
                           ins.vol_loop[0] if ins.vol_loop else 0,
                           ins.vol_loop[1] if ins.vol_loop else 0,
                           0, 0, 0,
                           vflags, pflags,
                           ins.vib[0], ins.vib[1], ins.vib[2], ins.vib[3])
        hdr += struct.pack('<H', ins.fadeout)
        hdr += bytes(22)                               # reserved / padding
        assert len(hdr) == 259, len(hdr)
        out += struct.pack('<I', 263)
        out += hdr
        # sample header
        pcm = s.pcm
        scale = 32767.0
        q = np.clip(np.round(pcm * scale), -32768, 32767).astype(np.int32)
        if s.loop:
            ls, ll = s.loop
            length = ls + ll
            q = q[:length]
        else:
            ls, ll = 0, 0
            length = len(q)
        delta = np.diff(q, prepend=0).astype('<i2')
        rel, ft = s.tuning()
        # FT2 stores 16-bit sample length / loop points in bytes (not frames)
        out += struct.pack('<III', length * 2, ls * 2, ll * 2)
        out += struct.pack('<BBBBBB', s.volume & 0xFF, ft & 0xFF,
                           (s.loop_type | 0x14) & 0xFF, s.panning & 0xFF,
                           rel, 0)
        out += s.name.encode('latin-1')[:22].ljust(22, b' ')
        out += delta.tobytes()
    with open(path, 'wb') as f:
        f.write(bytes(out))
    return len(out)
