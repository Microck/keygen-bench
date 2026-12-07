"""Independent structural validation of the written XM (no tracker involved)."""
import struct, sys
import numpy as np

def validate(path):
    b = open(path, 'rb').read()
    assert b[:17] == b'Extended Module: '
    name = b[17:37].rstrip(b'\0').decode('latin-1')
    assert b[37] == 0x1a
    ver = struct.unpack('<H', b[58:60])[0]
    hdrsize = struct.unpack('<I', b[60:64])[0]
    slen, restart, nch, npat, nins, flags, speed, bpm = struct.unpack('<HHHHHHHH', b[64:80])
    order = list(b[80:336])
    assert hdrsize == 276, hdrsize
    off = 336
    pats = []
    for p in range(npat):
        plen, ptype, rows, dsize = struct.unpack('<IBHH', b[off:off + 9])
        assert plen == 9 and ptype == 0
        data = b[off + 9:off + 9 + dsize]
        assert len(data) == rows * nch * 5, (len(data), rows, nch)
        cells = np.frombuffer(data, dtype=np.uint8).reshape(rows, nch, 5)
        pats.append(cells)
        off += 9 + dsize
    ins = []
    for i in range(nins):
        isz = struct.unpack('<I', b[off:off + 4])[0]
        iname = b[off + 4:off + 26].rstrip(b'\0').decode('latin-1')
        itype = b[off + 26]
        nsm = struct.unpack('<H', b[off + 27:off + 29])[0]
        shsz = struct.unpack('<I', b[off + 29:off + 33])[0]
        assert isz == 263 and shsz == 40 and nsm == 1, (isz, shsz, nsm)
        keymap = b[off + 33:off + 129]
        assert set(keymap) <= {0}
        vol_type = b[off + 233]
        pan_type = b[off + 234]
        fadeout = struct.unpack('<H', b[off + 239:off + 241])[0]
        sh = off + isz
        ln, ls, ll = struct.unpack('<III', b[sh:sh + 12])
        vol, ft, typ, pan, rel, res = struct.unpack('<bbBbbB', b[sh + 12:sh + 18])
        sname = b[sh + 18:sh + 40].rstrip(b'\0').decode('latin-1')
        data_off = sh + 40
        nbytes = ln * (2 if typ & 16 else 1)
        raw = np.frombuffer(b[data_off:data_off + nbytes], dtype=np.uint8 if not (typ & 16) else '<u2')
        dec = np.cumsum(raw.astype(np.int64))
        if typ & 16:
            dec = ((dec + 32768) & 0xFFFF) - 32768
        else:
            dec = ((dec + 128) & 0xFF) - 128
        ins.append(dict(name=iname, sname=sname, len=ln, loop=(ls, ll), vol=vol, ft=ft, typ=typ, pan=pan, rel=rel,
                        fadeout=fadeout, peak=float(np.abs(dec).max()) if ln else 0.0, vol_type=vol_type, pan_type=pan_type))
        off = data_off + nbytes
    assert off == len(b), (off, len(b))
    print('%s: "%s" v%04x  len %d restart %d ch %d pat %d ins %d flags %d speed %d bpm %d  file %d bytes' % (
        path, name, ver, slen, restart, nch, npat, nins, flags, speed, bpm, len(b)))
    used = set()
    for pi, cells in enumerate(pats):
        for r in range(cells.shape[0]):
            for c in range(cells.shape[1]):
                n, i, v, e, p = cells[r, c]
                assert n <= 97 and i <= nins and (v == 0 or 0x10 <= v <= 0x50), (pi, r, c, n, i, v)
                if i:
                    used.add(i)
    print('  patterns ok; instruments used:', len(used), 'of', nins)
    for k, d in enumerate(ins):
        print('  %2d %-10s len %6d loop %-10s vol %2d ft %4d typ %2d pan %3d rel %3d fade %4d env %d/%d peak %5.1f' % (
            k + 1, d['name'], d['len'], d['loop'], d['vol'], d['ft'], d['typ'], d['pan'], d['rel'], d['fadeout'], d['vol_type'], d['pan_type'], d['peak']))
    return pats, ins


if __name__ == '__main__':
    validate(sys.argv[1] if len(sys.argv) > 1 else '/workspace/submission/tune.xm')
