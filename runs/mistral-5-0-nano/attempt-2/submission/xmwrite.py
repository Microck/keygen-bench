"""Write an XM module directly from Python: full control over samples, instruments,
patterns, effects and loop points."""
import struct, numpy as np

NOTE_NAMES = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]

def midi_to_note(m):
    """midi 0 = C-0 -> XM note byte: octave*12 + semitone + 1"""
    return (m // 12) * 12 + (m % 12) + 1

def note_to_midi(n):
    name, octv = n.split("-")
    return NOTE_NAMES.index(name) + 12*int(octv)

class Cell:
    __slots__ = ("note","ins","vol","fx","fxp")
    def __init__(self):
        self.note=0; self.ins=0; self.vol=0; self.fx=0; self.fxp=0

class Sample:
    def __init__(self, name, pcm, length, loop_start=0, loop_length=0, volume=64,
                 finetune=0, pan=128, relnote=0, flags=0):
        self.name=name.encode()[:22]
        self.pcm=pcm            # int16 numpy array
        self.length=length
        self.loop_start=loop_start
        self.loop_length=loop_length
        self.volume=volume
        self.finetune=finetune
        self.pan=pan            # 0..255
        self.relnote=relnote
        self.flags=flags        # bit0: loop, bit1: 16-bit

class Instrument:
    def __init__(self, name, samples):
        # samples: list of Sample
        self.name=name.encode()[:22]
        self.samples=samples

class Pattern:
    def __init__(self, rows=64, channels=8):
        self.rows=rows
        self.channels=channels
        self.cells=[[Cell() for _ in range(channels)] for _ in range(rows)]
    def set(self, row, ch, note=None, ins=None, vol=None, fx=None, fxp=None):
        c=self.cells[row][ch]
        if note is not None:
            if isinstance(note, str):
                # FT2 note name "C-4" -> XM byte 49 = octave*12 + semitone + 1
                name, octv = note.split("-")
                c.note = int(octv)*12 + NOTE_NAMES.index(name) + 1
            elif isinstance(note, int):
                # int = standard MIDI note number; XM byte = MIDI - 11 (MIDI 60 = C-4 = byte 49)
                c.note = note - 11
            else:
                c.note = note                     # raw XM note byte
        if ins is not None: c.ins=ins
        if vol is not None: c.vol=vol
        if fx is not None: c.fx=fx
        if fxp is not None: c.fxp=fxp

def write_xm(path, song_name, patterns, instruments, orders, bpm=125, speed=6,
             channels=8, restart=0, global_volume=64, linear=True, key_offsets=None):
    """patterns: list of Pattern; instruments: list of Instrument;
       orders: list of pattern indices (song order)."""
    npat = len(patterns)
    nins = len(instruments)
    nchan = channels
    # ---- build body ----
    body = b""
    # pattern data
    pat_blobs=[]
    for p in patterns:
        data=bytearray()
        for row in p.cells:
            for c in row:
                if c.note==0 and c.ins==0 and c.vol==0 and c.fx==0 and c.fxp==0:
                    data.append(0x80)          # empty cell -> single 0x80 byte
                else:
                    data.append((c.note & 0xFF) if c.note else 0x80)
                    data.append((c.ins & 0xFF) if c.ins else 0x80)
                    data.append((c.vol & 0xFF) if c.vol else 0x80)
                    data.append((c.fx & 0xFF) if c.fx else 0)       # effect type: 0 = none
                    data.append((c.fxp & 0xFF) if c.fxp else 0)      # effect param
        psize = len(data)
        hdr = struct.pack('<IBHH', 9, 0, p.rows, psize)
        pat_blobs.append(hdr+bytes(data))
    for b in pat_blobs:
        body += b
    # instrument data
    ins_blobs=[]
    for ins in instruments:
        ns = len(ins.samples)
        name = ins.name[:22].ljust(22, b'\x00')
        if ns == 0:
            ibody = name + bytes([0]) + struct.pack('<H', 0) + struct.pack('<I', 40)
            ins_blobs.append(struct.pack('<I', len(ibody)) + ibody)
            continue
        # XM instrument header (259 bytes before sample headers, matching reference writer):
        #   name[22] type[1] numSamples[2] sampleHeaderSize[4]  = 29
        #   envelope flags[2]                                    = 31
        #   96 zero bytes (envelope points)                      = 127
        #   96-byte reference blob                               = 223
        #   16 bytes (counts/sustain/loop/vibrato/fadeout)       = 239
        #   20 zero bytes (keyboard map)                         = 259
        BLOB = bytes([0x30,0x00,0x04,0x00,0x40,0x00,0x08,0x00,0x2c,0x00,0x0e,0x00,
                      0x08,0x00,0x18,0x00,0x16,0x00,0x20,0x00,0x08,0x00,0x3c,0x00,
                      0x00,0x00,0x46,0x00,0x00,0x00,0x50,0x00,0x00,0x00,0x5a,0x00,
                      0x00,0x00,0x64,0x00,0x00,0x00,0x6e,0x00,0x00,0x00,0x00,0x00,
                      0x20,0x00,0x0a,0x00,0x28,0x00,0x1e,0x00,0x18,0x00,0x32,0x00,
                      0x20,0x00,0x3c,0x00,0x20,0x00,0x46,0x00,0x20,0x00,0x50,0x00,
                      0x20,0x00,0x5a,0x00,0x20,0x00,0x64,0x00,0x20,0x00,0x6e,0x00,
                      0x20,0x00,0x78,0x00,0x20,0x00,0x82,0x00,0x20,0x00])
        env = bytes(96) + BLOB + bytes([0x06,0x06,0x02,0x03,0x05,0x02,0x03,0x05,0x00,0x00,0x00,0x00,0x00,0x00,0x80,0x00]) + bytes(22)
        assert len(env) == 228, len(env)
        shdrs = b""
        pcm_all = b""
        for s in ins.samples:
            sh = struct.pack('<I', s.length)
            sh += struct.pack('<I', s.loop_start)
            sh += struct.pack('<I', s.loop_length)
            sh += bytes([s.volume & 0xFF, s.finetune & 0xFF, s.flags & 0xFF, s.pan & 0xFF, s.relnote & 0xFF, 4])
            sh += s.name[:22].ljust(22, b' ')
            assert len(sh) == 40, len(sh)
            shdrs += sh
            if (s.flags & 2):
                pcm_all += s.pcm.astype('<i2').tobytes()
            else:
                # delta encoding: first byte = sample[0] + 128 (mod 256), then diffs
                v = np.clip(s.pcm, -128, 127).astype(np.int32)
                u = (v + 128) & 0xFF          # unsigned representation
                out = np.empty(len(u), dtype=np.uint8)
                out[0] = int(v[0]) & 0xFF
                if len(u) > 1:
                    out[1:] = ((u[1:].astype(np.int32) - u[:-1].astype(np.int32)) & 0xFF).astype(np.uint8)
                pcm_all += out.tobytes()
        ibody = name + bytes([0]) + struct.pack('<H', ns) + struct.pack('<I', 40)
        ibody += bytes([0,0])         # envelope flags: both off
        ibody += env
        ibody += shdrs
        ins_blobs.append(struct.pack('<I', len(ibody) - 36) + ibody + pcm_all)
    for b in ins_blobs:
        body += b
    # ---- header ----
    orders_arr = bytes(orders) + bytes([0])*(256-len(orders))
    songlength = len(orders)
    flags = 1 if linear else 0
    hdr_tail = struct.pack('<HHHHHHHH', songlength, restart, nchan, npat, nins, flags, speed, bpm) + orders_arr
    headersize = 4 + len(hdr_tail)   # size of header *including* the size field itself? spec: size from offset 60
    # XM: headersize = size of header starting at the headersize field (i.e., includes the 4 bytes)
    header = struct.pack('<I', headersize) + hdr_tail
    # ---- file ----
    out = b"Extended Module: " + song_name.encode()[:20].ljust(20,b' ') + b"\x1a" + b"Fasttracker II clone".ljust(20,b' ') + struct.pack('<H', 0x0104)
    out += header + body
    with open(path,'wb') as f:
        f.write(out)
    return len(out)
