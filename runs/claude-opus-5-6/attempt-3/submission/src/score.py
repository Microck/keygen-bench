"""Timeline + mini notation used to write the tune, then cut into 64-row XM patterns."""
import re
import numpy as np
from xmlib import note, KEYOFF, Pattern

TOK = re.compile(r'^([A-G][#b]?\d|\.|=)?(.*)$')


class Song:
    def __init__(self, bars, channels, bar=16):
        self.bar = bar
        self.bars, self.channels = bars, channels
        self.d = np.zeros((bars * bar, channels, 5), dtype=np.int32)

    # ---- single event
    def put(self, row, ch, n=0, inst=0, vol=None, fx=None):
        c = self.d[row, ch]
        if n:
            c[0] = n
        if inst:
            c[1] = inst
        if vol is not None:
            c[2] = 0x10 + int(np.clip(round(vol), 0, 64))
        if fx is not None:
            c[3], c[4] = fx

    # ---- melodic line; one token per row, '|' only for the eye
    def line(self, bar, ch, inst, text, vol=None, tr=0, vib=0x63, slide=0x18, volmul=1.0, dyn=None):
        toks = [t for t in text.split() if t != '|']
        assert len(toks) % self.bar == 0, (bar, ch, len(toks), text)
        row = bar * self.bar
        for i, t in enumerate(toks):
            r = row + i
            m = TOK.match(t)
            head, tail = m.group(1), m.group(2)
            n = 0
            v, fx, ins = None, None, 0
            raw = None
            acc = 1.0
            if dyn and head and head not in '.=':
                # phrasing: beats speak, off-sixteenths and short notes step back a little
                ln = 1
                while i + ln < len(toks) and not re.match(r'[A-G=]', toks[i + ln]):
                    ln += 1
                acc = (1.0 if i % 4 == 0 else .95 if i % 2 == 0 else .91) * (1.0 if ln >= 3 else .93)
            if head == '=':
                n = KEYOFF
            elif head and head != '.':
                n = note(head) + tr
                ins = inst
                v = vol if not dyn else (vol or dyn) * acc
            scoop = '/' in tail
            for mod in re.findall(r':\d+|>[0-9A-F]{0,2}|~[0-9A-F]{0,2}|\{[0-9A-F]{3}\}|@\d+|![0-9A-F]{2}', tail):
                k = mod[0]
                if k == ':':
                    v = int(mod[1:])
                elif k == '>':
                    fx = (3, int(mod[1:], 16) if len(mod) > 1 else slide)
                    ins = 0
                    v = None if ':' not in tail else v
                elif k == '~':
                    fx = (4, int(mod[1:], 16) if len(mod) > 1 else vib)
                elif k == '{':
                    fx = (int(mod[1], 16), int(mod[2:4], 16))
                elif k == '@':
                    ins = int(mod[1:])
                elif k == '!':
                    raw = int(mod[1:], 16)            # raw volume column (slides)
            if scoop:
                assert toks[i + 1] == '.', ('scoop needs a free row', text)
                self.put(r, ch, n - 1, ins, None if v is None else v * volmul, (1, 3))
                self.put(r + 1, ch, n, 0, None, (3, 0xFF))
            elif n or v is not None or fx or raw:
                self.put(r, ch, n, ins, None if v is None else v * volmul, fx)
                if raw:
                    self.d[r, ch, 2] = raw

    # ---- delayed, quieter copy of a channel on another channel
    def echo(self, src, dst, b0, b1, delay, instmap, gain=1.0, wrap=None, pan=None):
        """instmap: {src inst: (echo inst, source level, echo level)}"""
        n = len(self.d)
        v0 = ve = 1
        for r in range(b0 * self.bar, b1 * self.bar):
            c = self.d[r, src]
            if not c.any():
                continue
            q = r + delay
            if q >= n:
                if wrap is None:
                    continue
                q = q - n + wrap
            if self.d[q, dst].any() and q >= b1 * self.bar:
                continue
            e = self.d[q, dst]
            e[:] = 0
            e[0] = c[0]
            i = int(c[1])
            if i:
                if i not in instmap:
                    e[:] = 0
                    continue
                e[1], l0, l1 = instmap[i]
                v0, ve = l0, l1 * gain
            if 0x10 <= c[2] <= 0x50:
                e[2] = 0x10 + int(np.clip(round((c[2] - 0x10) / v0 * ve), 1, 64))
            elif i:
                e[2] = 0x10 + int(np.clip(round(ve), 1, 64))
            elif c[2] >= 0x60:
                e[2] = c[2]
            if c[3] in (3, 4, 1, 2) or (c[3] == 14 and (c[4] >> 4) in (0xC, 0xD, 0x9)) or (c[3] == 0 and c[4]):
                e[3], e[4] = c[3], c[4]
            if pan is not None and i:
                if c[3] == 1:
                    e[0] = c[0] + 1               # no room for the scoop here, take its target
                e[3], e[4] = 8, pan

    def patterns(self, rows=64):
        """cut into patterns, reuse identical ones. returns (patterns, order)"""
        pats, order, seen = [], [], {}
        assert len(self.d) % rows == 0
        for i in range(0, len(self.d), rows):
            blk = self.d[i:i + rows]
            key = blk.tobytes()
            if key not in seen:
                p = Pattern(rows, self.channels)
                p.d[:] = blk
                seen[key] = len(pats)
                pats.append(p)
            order.append(seen[key])
        return pats, order
