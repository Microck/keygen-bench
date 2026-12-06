"""Independent XM reader used to verify what was written."""
import struct
import numpy as np


def read(path):
    d = open(path, 'rb').read()
    h = struct.unpack('<17s20sB20sHIHHHHHHHH', d[:80])
    ver, hsize, songlen, restart, nch, npat, nins, flags, t1, t2 = h[4:]
    order = list(d[80:336])
    o = 60 + hsize
    pats = []
    for _ in range(npat):
        plen, ptype, rows, psize = struct.unpack('<IBHH', d[o:o + 9])
        o += 9
        end = o + psize
        cells = []
        p = o
        for r in range(rows):
            row = []
            for c in range(nch):
                b = d[p]; p += 1
                note = inst = vol = fx = fxp = None
                if b & 0x80:
                    if b & 1: note = d[p]; p += 1
                    if b & 2: inst = d[p]; p += 1
                    if b & 4: vol = d[p]; p += 1
                    if b & 8: fx = d[p]; p += 1
                    if b & 16: fxp = d[p]; p += 1
                row.append((note, inst, vol, fx, fxp))
            cells.append(row)
        assert p == end, (p, end)
        pats.append(cells)
        o = end
    insts = []
    for _ in range(nins):
        isize = struct.unpack('<I', d[o:o + 4])[0]
        hdr = d[o:o + isize]
        name = hdr[4:26].rstrip(b'\0').decode('latin-1')
        ns = struct.unpack('<H', hdr[27:29])[0]
        shsize = struct.unpack('<I', hdr[29:33])[0]
        env = [struct.unpack('<HH', hdr[129 + i * 4:133 + i * 4]) for i in range(12)]
        rest = hdr[225:243]
        smps = []
        o += isize
        for _ in range(ns):
            ln, ls, ll = struct.unpack('<III', d[o:o + 12])
            vol, ft, typ, pan, rel, res = struct.unpack('<BBBBBB', d[o + 12:o + 18])
            sname = d[o + 18:o + 40].rstrip(b' ').decode('latin-1')
            o += shsize
            is16 = typ & 0x10
            n = ln // 2 if is16 else ln
            if is16:
                v = np.frombuffer(d[o:o + ln], dtype='<i2').astype(np.int32)
            else:
                v = np.frombuffer(d[o:o + ln], dtype=np.int8).astype(np.int32)
            v = ((np.cumsum(v) + 32768) % 65536 - 32768).astype(np.int16)
            o += ln
            smps.append(dict(len=n, loop=(ls // 2 if is16 else ls, ll // 2 if is16 else ll), vol=vol,
                             finetune=ft - 256 if ft > 127 else ft, type=typ, pan=pan,
                             rel=rel - 256 if rel > 127 else rel, name=sname, data=v))
        insts.append(dict(name=name, env=env, rest=rest, smps=smps))
    assert o == len(d), (o, len(d))
    return dict(ver=ver, hsize=hsize, songlen=songlen, restart=restart, nch=nch, npat=npat,
                nins=nins, flags=flags, t1=t1, t2=t2, order=order[:songlen], pats=pats, insts=insts,
                size=len(d))
