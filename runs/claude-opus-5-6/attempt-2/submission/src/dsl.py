"""Tiny tracker DSL: absolute-row timeline -> 64-row patterns."""
import re
import numpy as np
NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def midi(s):
    m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', s)
    return 12 * (int(m[3]) + 1) + NAMES[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]]
OFF = 97

class Song:
    def __init__(s, nch, rows):
        s.nch = nch; s.rows = rows; s.c = {}
        s.log = []      # (row, dur, midi, channel, tag) for harmony checks
    def cell(s, r, ch):
        return s.c.setdefault((r, ch), [0, 0, 0, 0, 0])
    def put(s, r, ch, note=None, inst=None, vol=None, fx=None, par=None):
        if not (0 <= r < s.rows): return
        c = s.cell(r, ch)
        if note is not None: c[0] = OFF if note == OFF else note - 11      # midi -> xm (C-4=49=midi 60)
        if inst is not None: c[1] = inst
        if vol is not None: c[2] = 0x10 + max(0, min(64, int(round(vol))))
        if fx is not None: c[3] = fx; c[4] = par or 0
    def off(s, r, ch):
        if 0 <= r < s.rows and (r, ch) not in s.c: s.put(r, ch, OFF)
        elif 0 <= r < s.rows and s.c[(r, ch)][0] == 0: s.c[(r, ch)][0] = OFF
    def line(s, ch, start, text, inst, vol=48, tr=0, vib=True, vdepth=3, vspeed=7, check=None, tag='', gate=None, accent=None, ring=False):
        r = start; last = False; prev = 0
        for tok in text.replace('|', ' ').split():
            m = re.fullmatch(r'(\{[^}]+\})?([~/^_]?)(-|[A-G][#b]?-?\d):(\d+)([!?\\=]*)', tok)
            assert m, tok
            grace, pre, nm, d, post = m[1], m[2], m[3], int(m[4]), m[5]
            if nm == '-':
                if last: s.off(r, ch)
                last = False; r += d; continue
            n = midi(nm) + tr
            v = vol * (1.0 + (0.17 if '!' in post else 0) - (0.2 if '?' in post else 0) + (0.05 if d >= 4 else 0) - (0.14 if d == 1 else 0) + (0.04 if (r - start) % 16 == 0 else 0))
            if accent and (r - start) % 4 == 0: v += accent
            if grace and r - 1 >= 0:
                s.c.pop((r - 1, ch), None)
                s.put(r - 1, ch, midi(grace[1:-1]) + tr, inst, v * 0.8, 0xE, 0xD4)
            if pre == '~' and last:
                iv = abs(n - prev); two = iv > 2 and d >= 3
                sp = int(np.ceil((1.6 if two else 3.2) * iv)) + 1
                s.put(r, ch, n, None, None, 0x3, sp)
                if two: s.put(r + 1, ch, None, None, None, 0x3, sp)
            elif pre == '_' and last:       # hammer-on / pull-off: pitch jumps on the first tick, envelope keeps running
                s.put(r, ch, n, None, None, 0x3, min(255, abs(n - prev) * 16 + 4))
            elif pre == '/':
                s.put(r, ch, n - 2, inst, v); s.put(r + 1, ch, n, None, None, 0x3, 0x09)
            elif pre == '^' and d >= 3:      # quick scoop: a semitone below, gliding up inside the first row
                s.put(r, ch, n - 1, inst, v, 0x1, 0x03); s.put(r + 1, ch, n, None, None, 0x3, 0x03)
            else: s.put(r, ch, n, inst, v)
            s.log.append((r, d, n, ch, tag))
            if vib and d >= 5 and '=' not in post:
                for k in range(3, d): s.put(r + k, ch, fx=4, par=(vspeed << 4) | (vdepth - 1 if k < 5 else vdepth))
            if '\\' in post:
                for k in range(max(1, d - 2), d): s.put(r + k, ch, fx=2, par=0x14)
            if gate and d > gate: s.off(r + gate, ch)
            last = True; prev = n; r += d
        if last and not ring: s.off(r, ch)
        if check is not None: assert r - start == check, (text[:40], r - start, check)
        return r
    def end(s, r, ch): s.off(r, ch)
    def echo(s, src, dst, r0, r1, delay, scale, inst, tr=0, minv=2):
        for r in range(r0, r1):
            c = s.c.get((r, src))
            if not c: continue
            rr = r + delay
            if rr >= s.rows: continue
            d = list(c)
            if d[1]: d[1] = inst
            if d[0] and d[0] != OFF: d[0] += tr
            if d[2] >= 0x10 and d[2] <= 0x50: d[2] = 0x10 + max(minv, int(round((d[2] - 0x10) * scale)))
            s.c[(rr, dst)] = d
        s.off(r1 + delay, dst)          # never let an echo hang past its section
    VEL = {'X': 1.0, 'x': 0.80, 'o': 0.60, '-': 0.36, ',': 0.22}
    def grid(s, ch, start, text, inst, vol=64, note=60, pan=None, fx=None):
        text = text.replace(' ', '').replace('|', '')
        for i, c in enumerate(text):
            if c == '.': continue
            s.put(start + i, ch, note, inst, vol * s.VEL[c])
            if pan is not None: s.put(start + i, ch, fx=8, par=pan)
            if fx: s.put(start + i, ch, fx=fx[0], par=fx[1])
    def clear(s, ch, r0, r1):
        for r in range(r0, r1): s.c.pop((r, ch), None)
    def patterns(s, plen=64):
        pats = []; order = []; seen = {}
        for p in range(0, s.rows, plen):
            rows = [[tuple(s.c.get((p + r, ch), (0, 0, 0, 0, 0))) for ch in range(s.nch)] for r in range(plen)]
            key = str(rows)
            if key not in seen: seen[key] = len(pats); pats.append(rows)
            order.append(seen[key])
        return pats, order
