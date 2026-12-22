"""Tiny composing engine: text notation -> tracker cells. 1 row = 1/32 note (speed 3)."""
import re, numpy as np
from xm import Pattern, write_xm
R16 = 2; BAR = 32
NN = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def midi(s):
    m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', s); assert m, s
    return 12*(int(m[3])+1)+NN[m[1]]+{'': 0, '#': 1, 'b': -1}[m[2]]
def key(m): return m-11

class Song:
    def __init__(self, bars, chans, insnum):
        self.R = bars*BAR; self.C = chans; self.g = np.zeros((self.R, chans, 5), np.int32); self.ins = insnum
        self.log = {}                              # channel -> [(row, midi, durrows)] for analysis
    def put(self, r, ch, note=None, ins=None, vol=None, eff=None, par=None):
        if not 0 <= r < self.R: return
        c = self.g[r, ch]
        if note is not None: c[0] = 97 if note == 'off' else key(note)
        if ins is not None: c[1] = self.ins[ins]
        if vol is not None: c[2] = 0x10+int(max(0, min(64, round(vol))))
        if eff is not None: c[3] = eff; c[4] = par or 0
    def off(self, r, *chs):
        for ch in chs: 
            if 0 <= r < self.R: self.g[r, ch] = (97, 0, 0, 0, 0)
    def clear(self, r0, r1, *chs):
        for ch in chs: self.g[max(0, r0):r1, ch] = 0

    def line(self, ch, bar, text, ins, vol=50, tr=0, acc=5, porta=0x20, at=0):
        """melodic line, one token per 16th:
        D5 note   D5! accent   D5, ghost   D5' short   D5/E5 two 32nds
        D5~ glide into the note, re-articulated   D5_ legato glide   D5^ scoop up from a tone below
        . hold    - off    v fall (pitch slides down)    a37 hold, broken into a fast 0xy chord"""
        toks = text.replace('|', ' ').split(); r = bar*BAR+at*R16; ev = []
        for k, tk in enumerate(toks):
            parts = tk.split('/')
            for j, p in enumerate(parts):
                rr = r+k*R16+j
                if p == '.': continue
                if p == '-': self.off(rr, ch); ev.append((rr, None)); continue
                if re.fullmatch('a[0-9A-F]{2}', p): self.put(rr, ch, eff=0, par=int(p[1:], 16)); self.put(rr+1, ch, eff=0, par=int(p[1:], 16)); continue
                if p == 'v': self.put(rr, ch, eff=2, par=0x0C); self.put(rr+1, ch, eff=2, par=0x14); continue
                m = re.fullmatch(r"([A-G][#b]?\d)([~_^!,']*)", p); assert m, (p, text)
                n = midi(m[1])+tr; fl = m[2]; pos = (k+at) % 16
                v = vol+(acc if pos % 4 == 0 else 0)-(acc if (pos % 2 == 1 or j) else 0)
                if '!' in fl: v += acc+2
                if ',' in fl: v *= .6
                if '~' in fl or '_' in fl:
                    last = next((q for _, q in reversed(ev) if q is not None), n-7)
                    spd = max(4, min(0xF0, abs(n-last)*4))          # constant glide time: 4 ticks
                    self.put(rr, ch, n, ins if '~' in fl else None, v, 3, spd); self.put(rr+1, ch, eff=3, par=0)
                elif '^' in fl:
                    self.put(rr, ch, n-2, ins, v); self.put(rr+1, ch, n, None, None, 3, 0x10); self.put(rr+2, ch, eff=3, par=0)
                else: self.put(rr, ch, n, ins, v)
                if "'" in fl: self.off(rr+1, ch)
                ev.append((rr, n))
        end = r+len(toks)*R16
        for i, (rr, n) in enumerate(ev):
            if n is not None:
                self.log.setdefault(ch, []).append((rr, n, (ev[i+1][0] if i+1 < len(ev) else end)-rr))
        return ev
    def hits(self, ch, bar, pat, m, at=0):
        """drum line; 16 chars = 16ths, 32 chars = 32nds"""
        pat = pat.replace(' ', '').replace('|', ''); step = 2 if len(pat) <= 16 else 1
        for i, c in enumerate(pat):
            if c in m:
                ins, v, n = (m[c]+(60,))[:3]; self.put(bar*BAR+at*R16+i*step, ch, n, ins, v)
    def arp(self, ch, bar, base, xy, ins, gate, vol=50, at=0, xy2=None, lo=.55):
        """0xy chord: gate has one char per 16th: x hit, o soft hit, . ring, - off"""
        r = bar*BAR+at*R16; on = False
        for i, c in enumerate(gate.replace(' ', '')):
            rr = r+i*R16
            if c in 'xo': self.put(rr, ch, base, ins, vol*(1 if c == 'x' else lo)); on = True
            elif c == '-': self.off(rr, ch); on = False
            if on:
                a = xy2 if (xy2 is not None and i % 2) else xy
                self.put(rr, ch, eff=0, par=a); self.put(rr+1, ch, eff=0, par=a)
    def pad(self, chs, bar, notes, inss, vol, beats=4, at=0, pump=None):
        r = bar*BAR+at*R16
        for ch, n, i in zip(chs, notes, inss):
            if pump is None: self.put(r, ch, n, i, vol)
            else:
                for k in range(beats*8):         # set volume each row, slide between rows: tick-smooth ducking
                    v, w = round(vol*pump[k % 8]), round(vol*pump[(k+1) % 8]); x = min(15, round((w-v)/3)) if w > v else 0
                    self.put(r+k, ch, n if k == 0 else None, i if k == 0 else None, v, 0xA if x > 0 else 0, x << 4)
            self.log.setdefault(ch, []).append((r, n, beats*8))
    def echo(self, src, dst, ins, delay, scale, r0=0, r1=None):
        r1 = r1 or self.R; s = self.g[r0:r1, src].copy()
        for i in range(len(s)):
            n, a, v, e, p = s[i]; rr = r0+i+delay
            if not (n or a or v or e or p) or rr >= self.R: continue
            self.g[rr, dst] = (n, self.ins[ins] if a else 0, 0x10+max(1, round((v-0x10)*scale)) if 0x10 <= v <= 0x50 else v, e, p)
    def fallpitch(self, ch, bar, at, n, rows, speed, ins, vol):
        r = bar*BAR+at*R16; self.put(r, ch, n, ins, vol, 2, speed)
        for k in range(1, rows): self.put(r+k, ch, eff=2, par=0)
        self.off(r+rows, ch)
    def patterns(self, rows=128):
        out = []
        for r in range(0, self.R, rows):
            p = Pattern(rows, self.C); p.d[:] = self.g[r:r+rows]; out.append(p)
        return out
