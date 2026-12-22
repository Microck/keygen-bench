"""checksum sunrise - composition.  D minor -> F minor -> Db/Ab -> D minor -> E minor -> (A7) -> loop"""
import sys, pickle
import numpy as np
from engine import *
from xm import Instrument
import bank
BPM = 144; SPEED = 3; BARS = 100
CHN = ['kick', 'snare', 'hat', 'perc', 'fxL', 'fxR', 'fx', 'zap', 'bass', 'arpL', 'arpR', 'riff', 'riffE',
       'lead', 'ldL', 'ldR', 'harm', 'eL', 'eR', 'p1', 'p2', 'p3', 'cL', 'cR', 'bell', 'bellE']
c = CH = {k: i for i, k in enumerate(CHN)}; NCH = len(CHN)
INS = ['kick', 'snare', 'snare2', 'hat', 'ohat', 'shaker', 'crashL', 'crashR', 'tom', 'boom', 'riser', 'down', 'swell',
       'bass', 'growl', 'sub', 'arpL', 'arpR', 'riff1', 'riff2', 'riff3', 'riffE', 'lead', 'sync', 'leadL', 'leadR', 'harm', 'echoL', 'echoR',
       'soft', 'softE', 'softF', 'padL', 'padC', 'padR', 'choirL', 'choirR', 'bell', 'bellE', 'zap']
INUM = {k: i+1 for i, k in enumerate(INS)}
SEC = dict(intro=0, riff=4, A1=8, A2=16, C1=24, C2=32, BR=40, SO=48, BD=56, BU=64, A3=68, CL=76, F1=80, F2=88, coda=96)
S = Song(BARS, NCH, INUM)
PADS = [c['p1'], c['p2'], c['p3']]; PI = ['padL', 'padC', 'padR']; CHO = [c['cL'], c['cR']]; CI = ['choirL', 'choirR']
PUMP = [.22, .34, .52, .70, .84, .94, 1.0, 1.0]

# ------------------------------------------------------------------ harmony: arp L (base, 0xy), arp R (base, 0xy), pad voicing
def V(*n): return [midi(x) for x in n]
CHORD = {
 'Dm':    (('A3', 0x58), ('F4', 0x49), V('A3', 'D4', 'F4')),
 'G':     (('B3', 0x38), ('G4', 0x47), V('B3', 'D4', 'G4')),
 'Bb':    (('Bb3', 0x47), ('F4', 0x59), V('Bb3', 'D4', 'F4')),
 'C':     (('C4', 0x47), ('G4', 0x59), V('C4', 'E4', 'G4')),
 'D7':    (('F#3', 0x36), ('F#4', 0x36), V('A3', 'C4', 'F#4')),
 'D':     (('F#3', 0x38), ('F#4', 0x38), V('A3', 'D4', 'F#4')),
 'Gm7':   (('Bb3', 0x47), ('F4', 0x59), V('Bb3', 'D4', 'F4')),
 'C7':    (('Bb3', 0x69), ('G4', 0x39), V('Bb3', 'C4', 'E4')),
 'Fmaj7': (('A3', 0x37), ('E4', 0x58), V('A3', 'C4', 'F4')),
 'Bbmaj7':(('A3', 0x58), ('F4', 0x49), V('A3', 'D4', 'F4')),
 'Em7b5': (('G3', 0x37), ('G4', 0x37), V('Bb3', 'D4', 'E4')),
 'A7':    (('G3', 0x69), ('E4', 0x39), V('G3', 'C#4', 'E4')),
 'E7':    (('G#3', 0x38), ('G#4', 0x38), V('B3', 'D4', 'G#4')),
 'Fm':    (('Ab3', 0x49), ('F4', 0x37), V('Ab3', 'C4', 'F4')),
 'Ab':    (('Ab3', 0x47), ('Eb4', 0x59), V('Ab3', 'C4', 'Eb4')),
 'Db':    (('Ab3', 0x59), ('F4', 0x38), V('Ab3', 'Db4', 'F4')),
 'Eb':    (('Bb3', 0x59), ('Eb4', 0x47), V('Bb3', 'Eb4', 'G4')),
 'Eb9':   (('Bb3', 0x59), ('Eb4', 0x47), V('Bb3', 'Eb4', 'F4')),
 'Bbm7':  (('Ab3', 0x59), ('F4', 0x58), V('Ab3', 'Db4', 'F4')),
 'C7f':   (('G3', 0x59), ('E4', 0x36), V('Bb3', 'C4', 'E4')),
 'Dbmaj7':(('Ab3', 0x59), ('C5', 0x58), V('Ab3', 'C4', 'F4')),
 'Bb7':   (('Ab3', 0x69), ('F4', 0x59), V('Ab3', 'D4', 'F4')),
 'Eb7':   (('G3', 0x36), ('Eb4', 0x4A), V('G3', 'Db4', 'Eb4')),
 'A7sus': (('G3', 0x79), ('E4', 0x5A), V('G3', 'D4', 'E4')),
}
def ch(name, tr=0):
    (a, x), (b_, y), p = CHORD[name]; return midi(a)+tr, x, midi(b_)+tr, y, [n+tr for n in p]
GL = 'x..x..x.x..x..x.'; GR = '..x..x..x.x..x.o'
def arps(b, name, gl=GL, gr=GR, vl=62, vr=57, at=0, upL=0, upR=0, tr=0, four=False):
    a, x, a2, y, p = ch(name, tr); gl, gr = ('-'+q[1:] if q[0] == '.' else q for q in (gl, gr))    # damp the old chord at the bar line
    S.arp(c['arpL'], b, a+upL, x, 'arpL', gl, vl, at=at); S.arp(c['arpR'], b, a2+upR, y, 'arpR', gr, vr, at=at, xy2=((y & 15) << 4 | 12) if four else None); return p

# ------------------------------------------------------------------ drums
K = {'X': ('kick', 64), 'x': ('kick', 56), 'o': ('kick', 36)}
SN = {'X': ('snare', 64), 'x': ('snare', 54), 'o': ('snare', 22), 'i': ('snare', 13), 'O': ('snare', 38), 'C': ('snare2', 64), 'c': ('snare2', 50),
      '1': ('snare', 12), '2': ('snare', 18), '3': ('snare', 25), '4': ('snare', 32), '5': ('snare', 40), '6': ('snare', 48), '7': ('snare', 56), '8': ('snare', 64)}
H = {'X': ('hat', 60), 'x': ('hat', 46), 'o': ('hat', 28), 'i': ('hat', 16), 'O': ('ohat', 52), 'Q': ('ohat', 34)}
P = {'s': ('shaker', 40), 'S': ('shaker', 60), 'z': ('shaker', 24)}
TM = {'H': ('tom', 54, 65), 'M': ('tom', 56, 60), 'L': ('tom', 60, 55), 'h': ('tom', 36, 65), 'm': ('tom', 38, 60), 'l': ('tom', 42, 55)}
def clr(b, at, *names): S.clear(b*BAR+at*2, (b+1)*BAR, *[c[n] for n in names])
def drums(b, kick=None, snare=None, hat=None, perc=None, tom=None, frm=0):
    """write (part of) a bar; frm = first 16th that is replaced"""
    for nm, pat, m in (('kick', kick, K), ('snare', snare, SN), ('hat', hat, H), ('perc', perc, P), ('perc', tom, TM)):
        if pat is None: continue
        clr(b, frm, nm); pat = pat.replace(' ', ''); S.hits(c[nm], b, pat, m, at=frm)
def crash(b, v=54, at=0):
    S.put(b*BAR+at*2, c['fxL'], 60, 'crashL', v); S.put(b*BAR+at*2, c['fxR'], 60, 'crashR', v)
def fx(b, name, v, at=0, note=60, chn='fx'): S.put(b*BAR+at*2, c[chn], note, name, v)
def zap(b, at, n='C6', rows=8, spd=0x28, v=40): S.fallpitch(c['zap'], b, at, midi(n), rows, spd, 'zap', v)

def groove_A(b0, n, extra=False):                      # syncopated, breakbeat-ish
    ks = ['X.....x...x.....', 'X.....x...x..x..', 'X.....x...x.....', 'X..x..x...x...x.']
    sn = ['....X..i.i..X..o', '....X..i.i..X...', '....X..i.i..X..o', '....X..i.i..X.oo']
    hh = ['x.o.x.o.x.o.x.Q.', 'x.o.x.oix.o.x.o.', 'x.o.x.o.x.o.x.Q.', 'x.o.x.oix.oix.O.']
    for i in range(n): drums(b0+i, ks[i % 4], sn[i % 4], hh[i % 4], 'z.s.S.szz.s.S.s.' if extra else None)
def groove_C(b0, n, snr='C', busy=True, var=0):        # four on the floor; var 1 adds ghosts, var 2 is the full finale
    ks = [['X...x...X...x...', 'X...x...X...x..o', 'X...x...X...x...', 'X...x...X..ox.o.'],
          ['X...x...X...x...', 'X...x..oX...x..o', 'X...x...X.o.x...', 'X...x...X..ox.o.'],
          ['X...x...X..ox...', 'X...x..oX...x.o.', 'X...x...X.o.x..o', 'X...x..oX..ox.o.']][var]
    sn = [['....C.......C...', '....C.......C..o', '....C.......C...', '....C..o....C.o.'],
          ['....C..i.i..C..o', '....C..i.o..C.i.', '....C..i.i..C..o', '....C..o.i..C.oo'],
          ['....C..o.i..C..o', '....C..o.oi.C.oo', '....C..o.i..C..o', '....C.io.oo.C.oo']][var]
    hh = [['o.O.oxO.o.O.oxOi', 'o.O.oxO.o.O.oxOx'], ['o.O.oxO.o.O.oxOi', 'oiO.oxOio.O.oxOx'], ['xoOoxoOoxoOoxoOo', 'xoOoxxOoxoOoxxOx']][var]
    for i in range(n): drums(b0+i, ks[i % 4], sn[i % 4].replace('C', snr), hh[i % 2], 'z.szS.szz.szS.sz' if busy else None)
def groove_D(b0, n):                                   # reprise: driving breakbeat
    ks = ['X..x..x...x.x...', 'X..x..x.x.x..x..', 'X..x..x...x.x...', 'X..x..x.x.x...x.']
    sn = ['....X..o.o..X..o', '....X..o.oi.X.i.', '....X..o.o..X..o', '....X.io.oo.X.oo']
    hh = ['x.Oox.Oox.Oox.Oo', 'x.OoxoOox.OoxoOo']
    for i in range(n): drums(b0+i, ks[i % 4], sn[i % 4], hh[i % 2], 'z.szS.szz.szS.sz')

# ------------------------------------------------------------------ the ostinato (signature riff): 3-3-3-3-2-2, tune on top
def riff(b, top, f1, f2, ins, vol=50, tr=0):
    seq = []
    for t, ln in zip(top.split(), (3, 3, 3, 3, 2, 2)): seq += [(t, 1.0)]+[(f1, .62), (f2, .52)][:ln-1]
    for k, (n, g) in enumerate(seq):
        S.put(b*BAR+k*2, c['riff'], midi(n)+tr, ins if isinstance(ins, str) else ins[k*len(ins)//16], vol*g)
        S.log.setdefault(c['riff'], []).append((b*BAR+k*2, midi(n)+tr, 2))
RIFF = [('D5 D5 E5 F5 E5 C5', 'A4', 'F4'), ('D5 D5 E5 G5 F5 D5', 'B4', 'G4'), ('D5 D5 F5 A5 G5 F5', 'Bb4', 'F4'), ('E5 E5 F5 G5 E5 D5', 'C5', 'G4')]
def bassnotes(b, pat, vol=58, ins='bass'):             # pat: [(16th, midi, gain)]
    for p, m, g in pat:
        S.put(b*BAR+p*2, c['bass'], m, ins, vol*g); S.log.setdefault(c['bass'], []).append((b*BAR+p*2, m, 2))

CA = ['Dm', 'G', 'Bb', 'C']; LEADIN = 'A4 . C5 .'
# ================================================================== INTRO (once): the filter opens on the riff
b = SEC['intro']
for i, f in enumerate([('riff2',), ('riff2',), ('riff2', 'riff3'), ('riff3',)]): riff(b+i, *RIFF[i], f, 58+i)
for i in range(4): arps(b+i, CA[i], vl=[16, 21, 28, 37][i], vr=[12, 17, 24, 33][i])
drums(b+2, 'x.......x.......', None, 'o.i.o.i.o.i.o.i.'); drums(b+3, 'x...x...x.x.x...', '........ ........ 1.2.2.3.34455678', 'o.i.x.i.x.o.xoxo')
crash(b, 34); fx(b, 'boom', 50); fx(b+2, 'riser', 50)
S.line(c['lead'], b, 'D5! a37 a37 a37 a37 a37 a37 a37 - . . . . . . .', 'lead', 36); S.line(c['lead'], b+2, 'D5! a38 a38 a38 a38 a38 a38 a38 - . . . . . . .', 'lead', 40)
for i, n in enumerate(('D2', 'G1', 'Bb1')): S.line(c['bass'], b+i, n+' . . . . . . . . . . . . . . .', 'sub', 46)
S.line(c['bass'], b+3, 'C2 . . . . . C2 . C2 . C2 . C2 C2 C#2 C#2', 'bass', 40)

HIDDEN = [('A4', 'F4'), ('B4', 'G4'), ('Bb4', 'F4'), ('C5', 'G4')]          # the inner line A - B - Bb - C under the theme
for i in range(4): S.pad(CHO, b+i, V(*HIDDEN[i]), CI, 22+5*i)
# ================================================================== RIFF + BAND (comes back as the coda)
BASS_A = ['D2! . . D2 . . D3 . D2 . . D2 . . C2 A1', 'G1! . . G1 . . G2 . G1 . . G1 . G1 A1 .',
          'Bb1! . . Bb1 . . Bb2 . Bb1 . . Bb1 . . B1 .', 'C2! . . C2 . . C3 . C2 . . C2 . . C#2 .']
def riffband(b):
    groove_A(b, 4)
    for i in range(4):
        riff(b+i, *RIFF[i], 'riff3', 60); S.line(c['bass'], b+i, BASS_A[i], 'bass', 54); arps(b+i, CA[i], vl=40, vr=36)
        S.pad(CHO, b+i, V(*HIDDEN[i]), CI, 40)
    drums(b+3, 'x.x.....', '.o.oXOX.', 'x.o.....', tom='......ML', frm=8)
    crash(b, 56); fx(b+3, 'swell', 46); S.line(c['lead'], b+3, LEADIN, 'lead', 44, at=12)
riffband(SEC['riff'])

# ================================================================== A1 : main theme
TH = ['D5! . . F5 . . A5 . . . G5 . F5 . E5 F5',
      'G5! . . F5 . . D5 . . . . . B4 C5 D5 E5',
      'F5! . . E5 . . D5 . . . F5 . G5 . A5 Bb5',
      'C6! . . G5 . . E5 . a38 a38 a38 a38 '+LEADIN,
      'D5! . . F5 . . A5 . . . D6^ . C6 . A5 .',
      'B5! . . A5 . . G5 . . . . . G5 A5 B5 C6',
      'D6! . . C6 . . Bb5 . . . A5 . Bb5 . C6 .',
      'A5! . . G5 . . E5 . a38 a38 a38 a38 '+LEADIN]
b = SEC['A1']; groove_A(b, 8); S.off(b*BAR, *CHO)
for i in range(8):
    S.line(c['lead'], b+i, TH[i], 'lead', 54); p = arps(b+i, CA[i % 4])
    if i >= 4: S.pad(PADS, b+i, p, PI, 22)
    riff(b+i, *RIFF[i % 4], 'riff1', 46, tr=-12); S.line(c['bass'], b+i, BASS_A[i % 4], 'bass', 56)
drums(b+3, snare='XoOX', frm=12); drums(b+7, 'x..x....', '..o.X.OX', 'x.o.x.O.', tom='HH.M.ML.', frm=8)
crash(b, 58); crash(b+4, 32); zap(b+7, 8, 'D6', 8, 0x20, 26)

# ================================================================== A2 : theme with harmony voice, bell answers, inverted bass
TH2 = ['D5! . . F5 . . A5~ . . . G5 . F5 . E5 F5', 'G5! . . F5/G5 F5 . D5 . . . . . B4 C5 D5 E5', 'F5! . . E5/F5 E5 . D5 . . . F5 . G5 . A5 Bb5', 'C6! . . G5 . . E5 . . . . . '+LEADIN,
       'D5! . . F5 . . A5~ . . . D6~ . C6 . D6 E6', 'F6! . . D6 . . B5 . . . . . G5 A5 B5 C6',
       'D6! . . C6/D6 C6 . Bb5 . C6 . . D6 . . E6 .', 'D6! . . . . . . . . . C6 . A5 . F#5 .']
HM2 = ['F4! . . A4 . . D5~ . . . E5 . D5 . C5 D5', 'D5! . . D5 . . B4 . . . . . G4 A4 B4 C5',
       'D5! . . C5 . . Bb4 . . . D5 . E5 . F5 G5', 'G5! . . E5 . . C5 . . . . . . . . .',
       'A4! . . D5 . . F5~ . . . A5~ . G5 . A5 C6', 'D6! . . B5 . . G5 . . . . . D5 F5 G5 A5',
       'Bb5! . . A5 . . F5 . G5 . . A5 . . C6 .', 'A5! . . . . . . . . . F#5 . F#5 . C5 .']
BL2 = ['', '. . . . . . . . D6 . B5 . G5 . . .', '', '. . . . . . . . G5 C6 E6 . G6 . . .',
       '', '. . . . . . . . G6 . F6 . D6 . . .', '', '. . . . F#6 . D6 . C6 . A5 . F#5 . D5 .']
CA2 = ['Dm', 'G', 'Bb', 'C', 'Dm', 'G', ('Bb', 'C'), 'D7']
BASS_A2 = ['D2! . D3, D2 . D2, D3 . D2 . D3, D2 . D2 C2 .', 'B1! . B2, B1 . B1, B2 . G1 . G2, G1 . G1 A1 .',
           'Bb1! . Bb2, Bb1 . Bb1, Bb2 . Bb1 . Bb2, Bb1 . Bb1 B1 .', 'C2! . C3, C2 . C2, C3 . C2 . C3, C2 . C2 C#2 .',
           'D2! . D3, D2 . D2, D3 . D2 . D3, D2 . D2 C2 .', 'B1! . B2, B1 . B1, B2 . G1 . G2, G1 . G1 A1 .',
           'Bb1! . Bb2, Bb1 . Bb1, Bb2 . C2! . C3, C2 . C2, C3 C#2', 'D2! . D3, D2 . D2, D3 . D2 . D3 . F#2 . A2 .']
def theme2(b, bars=8, padv=30, pump=None):
    for i in range(bars):
        S.line(c['lead'], b+i, TH2[i], 'lead', 55); S.line(c['harm'], b+i, HM2[i], 'harm', 45); S.line(c['bass'], b+i, BASS_A2[i], 'bass', 56)
        if BL2[i]: S.line(c['bell'], b+i, BL2[i], 'bell', 50)
        if i == 6:
            for nm, at in (('Bb', 0), ('C', 8)): S.pad(PADS, b+i, arps(b+i, nm, GL[:8], GR[:8], at=at), PI, padv, beats=2, at=at, pump=pump)
            riff(b+i, 'D5 D5 F5 E5 G5 E5', 'Bb4', 'F4', 'riff1', 46, tr=-12)
            for k, n in ((9, 'C5'), (10, 'C5'), (11, 'G4'), (13, 'C5'), (15, 'C5')): S.put((b+i)*BAR+k*2, c['riff'], midi(n)-12, 'riff1', 30)
        else:
            S.pad(PADS, b+i, arps(b+i, CA2[i]), PI, padv, pump=pump)
            riff(b+i, *(('D5 D5 C5 D5 F#5 A5', 'A4', 'F#4') if i == 7 else RIFF[i % 4]), 'riff1', 46, tr=-12)
b = SEC['A2']; theme2(b); groove_A(b, 8, extra=True)
drums(b+3, snare='XOoX', frm=12)
drums(b+7, 'X.....x...x.o.o.', '........X....... 2.3.3.4.45566777', 'x.o.x.o.x.o.x.o.'); clr(b+7, 0, 'perc')
crash(b, 54); crash(b+4, 34); fx(b+6, 'riser', 54)

# ================================================================== CHORUS : circle of fifths, falling sequence answered by the bell
CC = ['Gm7', 'C7', 'Fmaj7', 'Bbmaj7', 'Em7b5', 'A7', 'Dm', 'D7']
CR = ['G1', 'C2', 'F1', 'Bb1', 'E1', 'A1', 'D2', 'D2']
CT = [['Bb4', 'D5', 'F5', 'G5'], ['Bb4', 'C5', 'E5', 'G5'], ['A4', 'C5', 'E5', 'F5'], ['A4', 'Bb4', 'D5', 'F5'],
      ['G4', 'Bb4', 'D5', 'E5'], ['G4', 'A4', 'C#5', 'E5'], ['F4', 'A4', 'D5', 'E5'], ['F#4', 'A4', 'C5', 'D5']]
CL = ['G5! . . D6~ . . . . . . C6 . Bb5 . A5 .', 'Bb5! . . G5 . . E5 . . . . . . . D5 E5',
      'F5! . . C6~ . . . . . . Bb5 . A5 . G5 .', 'A5! . . F5 . . D5 . . . . . . . C5 D5',
      'E5! . . Bb5~ . . . . . . A5 . G5 . F5 .', 'E5! . . G5 . . A5 . C#6 . . E6 . . . .',
      'F6! . . E6 . . D6 . . . . . a37 a37 a37 a37', 'a47 a47 a47 a47 a47 a47 a47 a47 D6 . C6 . A5 . F#5 .']
CH1 = ['Bb4! . . Bb5~ . . . . . . A5 . G5 . F5 .', 'G5! . . E5 . . C5 . . . . . . . Bb4 C5',
       'A4! . . A5~ . . . . . . G5 . F5 . E5 .', 'F5! . . D5 . . A4 . . . . . . . A4 Bb4',
       'G4! . . G5~ . . . . . . F5 . E5 . D5 .', 'C#5! . . E5 . . E5 . A5 . . C#6 . . . .',
       'D6! . . C6 . . A5 . . . . . . . . .', '. . . . . . . . A5 . A5 . F#5 . D5 .']
CL2 = ['G5! . . D6~ . . . . . . C6 D6 C6 Bb5 A5 .', 'Bb5! . . G5 . . E5 . . . . . C5 D5 E5 .',
       'F5! . . C6~ . . . . . . Bb5 C6 Bb5 A5 G5 .', 'A5! . . F5 . . D5 . . . . . Bb4 C5 D5 .',
       'E5! . . Bb5~ . . . . . . D6~ . C6 . Bb5 .', 'A5! . . C#6 . . E6 . G6^ . . E6 . . C#6 .',
       'D6! . . . . . . . . . A5 . D6 . F6 .', 'E6! . . C6 . . Bb5 . . . G5 . E5 . C5 .']
CH2 = ['Bb4! . . Bb5~ . . . . . . A5 Bb5 A5 G5 F5 .', 'G5! . . E5 . . C5 . . . . . G4 Bb4 C5 .',
       'A4! . . A5~ . . . . . . G5 A5 G5 F5 E5 .', 'F5! . . D5 . . A4 . . . . . F4 A4 Bb4 .',
       'G4! . . G5~ . . . . . . Bb5~ . A5 . G5 .', 'E5! . . A5 . . C#6 . E6^ . . C#6 . . A5 .',
       'A5! . . . . . . . . . F5 . A5 . D6 .', 'C6! . . G5 . . E5 . . . E5 . C5 . Bb4 .']
BELL_C = ['', '. . . . . . . . G5 Bb5 C6 E6 G6 . . .', '', '. . . . . . . . F6 D6 Bb5 A5 F5 . . .',
          '', '', '. . . . . . . . D6 A5 F5 D5 F5 A5 D6 F6', 'F#6 . D6 . C6 . A5 . . . . . . . . .']
BELL_C2 = ['', '. . . . . . . . E6 G6 E6 C6 Bb5 . . .', '', '. . . . . . . . D6 F6 D6 Bb5 A5 . . .', '', '', '', '']
CHOIR = [('F5', 'Bb4'), ('E5', 'Bb4'), ('C5', 'A4'), ('D5', 'A4'), ('D5', 'G4'), ('C#5', 'G4'), ('D5', 'A4'), ('D5', 'A4')]   # 3rds and 7ths, stepwise
OST = [('Bb4 Bb4 C5 D5 C5 A4', 'G4', 'D4'), ('C5 C5 D5 E5 D5 Bb4', 'G4', 'E4'), ('A4 A4 Bb4 C5 Bb4 G4', 'F4', 'C4'), ('D5 D5 E5 F5 D5 C5', 'Bb4', 'F4'),
       ('D5 D5 E5 G5 E5 D5', 'Bb4', 'G4'), ('C#5 C#5 E5 G5 E5 C#5', 'A4', 'G4'), RIFF[0], RIFF[0]]        # the opening riff, led round the circle of fifths
RUN = [0, 2, 1, 3, 2, 1, 0, 2, 3, 1, 2, 0, 1, 3, 2, 3]
def approach(a, n): return n-1 if a != n-1 else n+2     # leading note into the next root
def bass_C(b, r, nxt, style, vol=64):
    if style == 'off': pat = [(2, r, 1), (3, r, .72), (6, r, 1), (7, r+12, .8), (10, r, 1), (11, r, .72), (14, r, 1), (15, nxt, .85)]
    else: pat = [(4*q+k, r+(12 if k == 3 and q % 2 else 0), g) for q in range(4) for k, g in ((1, .72), (2, 1), (3, .8))][:-1]+[(15, nxt, .85)]
    for q in range(4): S.off(b*BAR+q*8, c['bass'])
    bassnotes(b, pat, vol)
def chorus(b, tr=0, var=1, style='off', chords=CC, roots=CR, tones=CT, padv=52, lv=56, bell=BELL_C, after='G1', runv=40, run_ins='riff2', choir=0, ost=False):
    L, Hm = (CL, CH1) if var == 1 else (CL2, CH2)
    for i in range(8):
        S.line(c['lead'], b+i, L[i], 'lead', lv, tr=tr); S.line(c['harm'], b+i, Hm[i], 'harm', 44, tr=tr)
        S.pad(PADS, b+i, arps(b+i, chords[i], 'x.oxx.oxx.oxx.ox', '..x.o.x...x.o.xo', 42, 46, upL=12, tr=tr, four=var == 2), PI, padv, pump=PUMP)
        if ost: riff(b+i, *OST[i], run_ins, runv+6, tr=tr)
        for k in range(0 if ost else 16): S.put((b+i)*BAR+k*2, c['riff'], midi(tones[i][RUN[k]])+tr, run_ins, runv*(1 if k % 4 == 2 else .72 if k % 2 == 0 else .55))
        nx = midi(roots[i+1])+tr if i < 7 else midi(after)
        bass_C(b+i, midi(roots[i])+tr, approach(midi(roots[i])+tr, nx), style)
        if bell[i]: S.line(c['bell'], b+i, bell[i], 'bell', 50, tr=tr)
        if choir: S.pad(CHO, b+i, [midi(n)+tr for n in CHOIR[i]], CI, choir)
def tutti(b, name, low, upL=0, upR=0, vp=50):
    """whole band punches the melody rhythm 3-3-4-2-2-2; low = six bass notes"""
    clr(b, 0, 'kick', 'snare', 'hat', 'perc', 'bass', 'arpL', 'arpR', 'riff', 'p1', 'p2', 'p3', 'cL', 'cR')
    drums(b, 'X..X..X...X.x.X.', '...x..C...x.c.cX', 'o.o.o.o.o.o.o.o.', tom='........HM.L.M.L'); a, x, a2, y, p = ch(name)
    for q, ln, n in zip((0, 3, 6, 10, 12, 14), (3, 3, 4, 3, 3, 3), low):
        r = b*BAR+q*2; S.put(r, c['bass'], midi(n), 'bass', 55); S.off(r+ln, c['bass']); S.log.setdefault(c['bass'], []).append((r, midi(n), ln))
        S.put(r, c['arpL'], a+upL, 'arpL', 50); S.put(r, c['arpR'], a2+upR, 'arpR', 47)
        for k in range(ln): S.put(r+k, c['arpL'], eff=0, par=x); S.put(r+k, c['arpR'], eff=0, par=y)
        S.off(r+ln, c['arpL'], c['arpR'])
        for cc, m, i in zip(PADS, p, PI): S.put(r, cc, m, i, vp); S.off(r+ln, cc)
    S.off(b*BAR, *CHO)
b = SEC['C1']; chorus(b); groove_C(b, 8); crash(b, 60); crash(b+4, 40); fx(b, 'down', 44)
drums(b+3, snare='C.oO', frm=12); drums(b+7, snare='O.O.C.OX', tom='.H.H.M.L', frm=8)
b = SEC['C2']
chorus(b, var=2, style='roll', chords=CC[:7]+['C7'], roots=CR[:7]+['C2'], tones=CT[:7]+[['G4', 'Bb4', 'C5', 'E5']], bell=BELL_C2, after='F1', padv=54, choir=22)
groove_C(b, 8, var=1); crash(b, 58); crash(b+4, 40); drums(b+3, snare='C.OX', frm=12)
tutti(b+7, 'C7', ['C2', 'C2', 'C2', 'Bb1', 'G1', 'E1'], 12, 0); crash(b+7, 50)

# ================================================================== BRIDGE : F minor, half time, unison riff, hollow lead
b = SEC['BR']; R1 = 'F1! . . F1 . . Ab1 . Bb1 . . B1 C2~ . . .'
BRB = [R1, 'Eb2! . . C2 . . F1 . . . . . . . C2 Eb2', R1, 'Eb2! . . F2 . . C2 . . . . . Bb1 . C2 .',
       'Db2! . . Db2 . . F2 . Ab2 . . A2 Bb2 . . .', 'Eb2! . . Eb2 . . G2 . Bb2 . . B2 C3 . . .', R1, 'C2! . . C2 . . E2 . G2 . . . Bb2 . C3 .']
BRL = ['', '. . . . . . . . C6 . Bb5 C6 . Ab5 F5 .', '. . . . - . . . . . . . . . . .', '. . . . . . . . Ab5 Bb5 C6 . Eb6~ . C6 .',
       'F6^! . . . . . Eb6 . Db6 . . . Ab5 . . .', 'Bb5! . . . . . C6 . Db6 . . . Eb6~ . . .', 'C6! . . . . . . . . . . . Ab5 Bb5 C6 Eb6', 'E6! . . . . . . . . . . . v v - .']
BC = ['Fm', 'Fm', 'Fm', 'Fm', 'Db', 'Eb', 'Fm', 'C7f']
S.off(b*BAR, c['lead'], c['harm'], c['ldL'], c['ldR'], *PADS)
for i in range(8):
    S.line(c['bass'], b+i, BRB[i], 'bass', 60); S.line(c['riff'], b+i, BRB[i], 'growl', 54, tr=24); S.line(c['riffE'], b+i, BRB[i], 'riff3', 34, tr=36)
    if BRL[i]: S.line(c['lead'], b+i, BRL[i], 'soft', 56)
    p = arps(b+i, BC[i], '....x.o.....x.oo' if i < 4 else 'x.o.x.o.x.o.x.oo', '..x...o...x...o.' if i < 4 else '..x.o.x...x.o.xo', 42, 36, upL=12, upR=12)
    if i >= 4: S.pad(PADS, b+i, p, PI, 40)
    drums(b+i, ['X.....x...x.....', 'X..x......x...o.'][i % 2], ['........C......i', '........C..i..o.'][i % 2],
          ['x.o.x.o.x.o.x.oo', 'x.o.xioix.o.x.O.'][i % 2] if i % 4 != 2 else 'x.i.o.i.x.i.o.i.x.i.oioix.i.oixo', '..z...z...z...z.')
S.off((b+8)*BAR, *PADS)
crash(b, 56); fx(b, 'boom', 46); fx(b, 'down', 40, chn='zap'); fx(b+3, 'swell', 46); zap(b+3, 12, 'C6', 8, 0x20, 28); crash(b+4, 46)
drums(b+7, 'x.x.x.x.', '2.3.4.4.55667788', frm=8); clr(b+7, 8, 'hat', 'perc'); fx(b+6, 'riser', 52)

# ================================================================== SOLO
b = SEC['SO']
SO = ['C6^! . . . . . Bb5 C6 Eb6~ . C6 . Bb5 C6 Ab5 .', 'F5! . Ab5 . C6^ . . Eb6~ . . F6 . Eb6 C6 Bb5 Ab5',
      'F6^! . . D6 . . Bb5 . Bb5 C6 D6 F6 G6 F6 D6 C6', 'Db6! . Ab5 Db6 F6 . Db6 Ab5 Eb6! . Bb5 Eb6 G6 . Eb6/F6 G6',
      'Ab6^! . . G6 . . F6 . . . Eb6 . C6 . Ab5 .', 'Bb5 C6 Eb6! . C6 Eb6 F6! . Eb6 F6 Ab6! . F6 Eb6 C6 Bb5',
      'Ab5! Bb5 Db6 F6 Ab6! F6 Db6 Bb5 Db6! F6 Ab6 F6 Db6 Bb5 Ab5 F5', 'G6^! . . E6 . . C6 . . . Bb5 . G5 . E5 .']
SOH = {4: 'F6^! . . Eb6 . . C6 . . . C6 . Ab5 . F5 .', 5: 'F5 Ab5 Bb5! . Ab5 Bb5 C6! . Bb5 C6 Eb6! . C6 Bb5 Ab5 F5',
       6: 'F5! Ab5 Bb5 Db6 F6! Db6 Bb5 Ab5 Bb5! Db6 F6 Db6 Bb5 Ab5 F5 Db5', 7: 'E6^! . . C6 . . G5 . . . G5 . E5 . C5 .'}
SC = [('Fm', 'F1', 'G1'), ('Ab', 'Ab1', None), ('Bb', 'Bb1', 'C2'), None, ('Fm', 'F1', 'G1'), ('Ab', 'Ab1', None), ('Bbm7', 'Bb1', 'B1'), ('C7f', 'C2', None)]
groove_A(b, 8, extra=True); S.off(b*BAR, c['riff'], c['riffE'])
for i in range(8):
    S.line(c['lead'], b+i, SO[i], 'sync', 57)
    if i in SOH: S.line(c['harm'], b+i, SOH[i], 'harm', 52)
    if SC[i]:
        nm, r, ap = SC[i]; r = midi(r); S.pad(PADS, b+i, arps(b+i, nm, vl=58, vr=52), PI, 46, pump=PUMP)
        bassnotes(b+i, [(0, r, 1), (2, r+12, .6), (3, r, .9), (5, r, .6), (6, r+12, .95), (8, r, 1), (10, r+12, .6), (11, r, .9), (13, r, .6), (14, midi(ap) if ap else r+12, .9)])
    else:
        for nm, at, r in (('Db', 0, 37), ('Eb', 8, 39)):
            S.pad(PADS, b+i, arps(b+i, nm, GL[:8], GR[:8], 58, 52, at=at), PI, 46, beats=2, at=at, pump=PUMP)
            bassnotes(b+i, [(at, r, 1), (at+2, r+12, .6), (at+3, r, .9), (at+5, r, .6), (at+6, r+12, .95)])
crash(b, 60); crash(b+4, 48); drums(b+3, snare='o.o.X.OX', frm=8)
drums(b+7, 'X.....x...x.....', '....X..o.oO.X.X.', tom='........H..M..L.'); fx(b+7, 'swell', 56)

# ================================================================== BREAKDOWN : the theme at half speed, reharmonised around Db / Ab
b = SEC['BD']
BDC = ['Dbmaj7', 'Eb9', 'Bb7', 'Bb7', 'Dbmaj7', 'Ab', 'Eb', 'Eb7']; BDR = ['Db2', 'Eb2', 'D2', 'Bb1', 'Db2', 'C2', 'Eb2', 'Eb2']
AUG = ['F5! . . . . . Ab5 . . . . . C6~ . . .', '. . . . Bb5 . . . Ab5 . . . G5 . Ab5 .',
       'Bb5! . . . . . Ab5 . . . . . F5 . . .', '. . . . . . . . D5 . Eb5 . F5 . G5 .',
       'Ab5! . . . . . G5 . . . . . F5 . . .', '. . . . Ab5 . . . Bb5 . . . C6 . Db6 .',
       'Eb6! . . . . . Bb5 . . . . . G5 . . .', '. . . . . . . . . . . . . . . .']
DBR = [('F5 F5 G5 Ab5 G5 F5', 'C5', 'Ab4'), ('G5 G5 F5 Bb5 G5 F5', 'Eb5', 'Bb4'), ('F5 F5 D5 Ab5 F5 D5', 'D5', 'Bb4'), ('F5 F5 D5 F5 Eb5 D5', 'Bb4', 'Ab4'),
       ('F5 F5 G5 Ab5 G5 F5', 'C5', 'Ab4'), ('Eb5 Eb5 F5 Ab5 Eb5 C5', 'C5', 'Ab4'), ('G5 G5 F5 G5 Bb5 G5', 'Eb5', 'Bb4'), ('G5 G5 F5 G5 Eb5 Db5', 'Bb4', 'G4')]
S.off(b*BAR, c['bell'], c['harm'])
for i in range(8):
    p = ch(BDC[i])[4]; S.line(c['lead'], b+i, AUG[i], 'soft', 48); S.pad(PADS, b+i, p, PI, 54)
    S.line(c['bass'], b+i, BDR[i]+' . . . . . . . . . . . . . . .', 'sub', 52)
    riff(b+i, *DBR[i], 'riff1' if i < 4 else ('riff1', 'riff2'), 42+i, tr=-12)
    if i >= 2: S.pad(CHO, b+i, [p[2]+12, p[1]+12], CI, 34+4*min(i, 5))
S.off(b*BAR, c['arpL'], c['arpR'])
for i, t in ((0, 'F6 . . . . . Ab6 . . . . . C6 . . .'), (2, 'Bb5 . . . . . D6 . . . . . F6 . . .'), (4, 'Ab6 . . . . . G6 . . . . . F6 . . .'), (6, 'Eb6 . . . . . G6 . . . . . Bb6 . . .')):
    S.line(c['bell'], b+i, t, 'bell', 40)
S.line(c['bell'], b+7, '. . . . . . . . Bb5 Db6 Eb6 G6 Bb6 . . .', 'bell', 40)
crash(b, 56); fx(b, 'boom', 64); fx(b+3, 'swell', 38)
for i, kk in ((4, 'o...............'), (5, 'o...............'), (6, 'o.......o.......'), (7, 'o.......o...o...')): drums(b+i, kk, None, 'i.i.o.i.i.i.o.i.')

# ================================================================== BUILD : Eb7 slides to A7, filter opens, everything stops for one beat
b = SEC['BU']; S.off(b*BAR, *PADS, *CHO)
S.line(c['lead'], b, 'G5 . . . . . . . . . . . . . . .', 'soft', 40); S.off((b+1)*BAR, c['lead'])      # common tone over Eb7 -> A7
BUR = [('D5 D5 E5 G5 E5 D5', 'A4', 'E4'), ('D5 D5 E5 G5 A5 G5', 'A4', 'E4'), ('C#5 C#5 E5 G5 E5 C#5', 'A4', 'G4'), ('E5 E5 G5 A5 G5 A5', 'C#5', 'A4')]
for i in range(4):
    riff(b+i, *BUR[i], [('riff1',), ('riff2',), ('riff2', 'riff3'), ('riff3',)][i], 50+4*i)
    p = arps(b+i, 'A7sus' if i < 2 else 'A7', ['x...x...x...x...', 'x.x.x.x.x.x.x.x.', 'x.x.x.x.x.x.x.x.', 'xxxxxxxxxxxxxxxx'][i],
             ['..x...x...x...x.', '..x...x...x...x.', 'xoxoxoxoxoxoxoxo', 'xoxoxoxoxoxoxoxo'][i], 22+6*i, 18+6*i, upL=12, upR=12)
    S.pad(PADS, b+i, p, PI, 34+6*i)
    S.line(c['bass'], b+i, ['A1 . . . A1 . . . A1 . . . A1 . . .', 'A1 . A1 . A1 . A1 . A1 . A1 . A1 . A1 .', 'A1 . A1 . A1 . A1 . A1 . A1 . A1 . A1 .',
                            'A1 A1 A1 A1 A1 A1 A1 A1 A2 A2 A2 A2 . . . .'][i], 'bass', 36+6*i)
    drums(b+i, ['x...x...x...x...', 'x...x...x...x...', 'x.x.x.x.x.x.x.x.', 'xxxxxxxx........'][i],
          ['....3.......3...', '..3...3...3...33', '3.3.4.4.4.4.5.5.', '3.3.4.4.4.4.5.5.55556667........'][i])
fx(b, 'riser', 56, note=50); fx(b+2, 'riser', 56)
S.line(c['lead'], b+2, 'A5! . . G5 . . E5 . . . C#5 . E5 . G5 .', 'lead', 48); S.line(c['lead'], b+3, 'Bb5! . . A5 . . G5 . E5 G5 A5 C#6 . . . .', 'lead', 52)
S.line(c['harm'], b+3, 'G5! . . E5 . . E5 . C#5 E5 E5 A5 . . . .', 'harm', 46)
r = (b+3)*BAR+24; S.clear(r, r+8, *range(NCH)); S.off(r, *[c[k] for k in ('bass', 'arpL', 'arpR', 'riff', 'lead', 'harm', 'p1', 'p2', 'p3', 'fx')])
S.line(c['lead'], b+3, LEADIN, 'lead', 58, at=12); S.line(c['harm'], b+3, 'F4 . A4 .', 'harm', 48, at=12); drums(b+3, snare='..OX', frm=12)

# ================================================================== A3 : theme returns, everything on
TH3 = ['D5! . E5 F5 . G5 A5~ . . . G5 A5 G5 F5 E5 F5', 'G5! . A5 G5 F5 . D5 . . . B5~ . A5 . G5 .',
       'F5! . G5 F5 E5 . D5 . . . F5 G5 A5 . Bb5 .', 'C6! . D6 C6 G5 . E5 . a38 a38 a38 a38 '+LEADIN,
       'D5! . E5 F5 . G5 A5~ . . . D6~ . C6 D6 E6 .', 'F6! . G6 F6 D6 . B5 . . . . . G5 A5 B5 C6',
       'D6! . E6 D6 C6 . Bb5 . . . A5 . Bb5 . C6 .', 'A5! . Bb5 A5 G5 . E5 . . . G5 A5 Bb5 . C6 .']
HM3 = ['F4! . . A4 . . D5~ . . . E5 F5 E5 D5 C5 D5', 'D5! . . D5 D5 . B4 . . . G5~ . F5 . D5 .',
       'D5! . . D5 C5 . Bb4 . . . D5 E5 F5 . G5 .', 'G5! . . G5 E5 . C5 . . . . . . . . .',
       'A4! . . D5 . . F5~ . . . A5~ . G5 A5 C6 .', 'D6! . . D6 B5 . G5 . . . . . D5 F5 G5 A5',
       'Bb5! . . Bb5 A5 . F5 . . . F5 . G5 . A5 .', 'E5! . . F5 E5 . C5 . . . E5 F5 G5 . A5 .']
b = SEC['A3']; groove_D(b, 8)
for i in range(8):
    S.line(c['lead'], b+i, TH3[i], 'lead', 56); S.line(c['harm'], b+i, HM3[i], 'harm', 45); S.line(c['bass'], b+i, BASS_A2[i % 4], 'bass', 57)
    S.pad(PADS, b+i, arps(b+i, CA[i % 4]), PI, 40, pump=PUMP); riff(b+i, *RIFF[i % 4], 'riff1', 36, tr=-12)
    if i in (3, 5): S.line(c['bell'], b+i, BL2[i], 'bell', 50)
for i in range(8): S.pad(CHO, b+i, V(*HIDDEN[i % 4]), CI, 27)
crash(b, 58); fx(b, 'boom', 42); fx(b, 'down', 44, chn='zap'); crash(b+4, 46); drums(b+3, snare='o.oOX.OX', frm=8); drums(b+7, snare='XOXX', frm=12)

# ================================================================== CLIMB  Bb - C - D - E7
b = SEC['CL']; groove_C(b, 4)
CLL = ['D6! . . C6 . . Bb5 . . . Bb5 C6 D6 . F6 .', 'E6! . . D6 . . C6 . . . C6 D6 E6 . G6 .',
       'F#6! . . E6 . . D6 . . . D6 E6 F#6 . A6 .', 'G#6! . . F#6 . . E6 . . . D6 . B5 . G#5 .']
CLH = ['Bb5! . . F5 . . F5 . . . F5 G5 Bb5 . D6 .', 'C6! . . G5 . . G5 . . . G5 A5 C6 . E6 .',
       'D6! . . A5 . . A5 . . . A5 B5 D6 . F#6 .', 'E6! . . B5 . . B5 . . . B5 . G#5 . E5 .']
CLR = [('D5 D5 F5 Bb5 A5 F5', 'Bb4', 'F4'), ('E5 E5 G5 C6 B5 G5', 'C5', 'G4'), ('F#5 F#5 A5 D6 C6 A5', 'D5', 'A4'), ('G#5 G#5 B5 E6 D6 B5', 'E5', 'B4')]
for i, (nm, r, nx) in enumerate((('Bb', 'Bb1', 'B1'), ('C', 'C2', 'C#2'), ('D', 'D2', 'D#2'), ('E7', 'E2', 'G#1'))):
    S.line(c['lead'], b+i, CLL[i], 'lead', 54+i); S.line(c['harm'], b+i, CLH[i], 'harm', 42+i)
    S.pad(PADS, b+i, arps(b+i, nm, vl=58, vr=52), PI, 46+3*i, pump=PUMP); riff(b+i, *CLR[i], 'riff2', 46, tr=-12); bass_C(b+i, midi(r), midi(nx), 'roll')
for i, v in enumerate((('D5', 'Bb4'), ('E5', 'C5'), ('F#5', 'D5'), ('G#5', 'D5'))): S.pad(CHO, b+i, V(*v), CI, 24+3*i)
crash(b, 54); drums(b+2, snare='....C...o.o.C.oO'); drums(b+3, snare='3.3.3.3.4.4.4.4.5.5.5.5.66667788'); clr(b+3, 0, 'perc'); fx(b+2, 'riser', 60)

# ================================================================== FINAL CHORUS in E minor
b = SEC['F1']; chorus(b, tr=2, style='roll', padv=58, lv=58, runv=42, run_ins='riff3', after='A1', choir=30); groove_C(b, 8, var=1)
crash(b, 64); fx(b, 'boom', 60); fx(b, 'down', 46, chn='zap'); crash(b+4, 48); drums(b+3, snare='CoOX', frm=12); drums(b+7, snare='O.OOC.XX', tom='.H.H.M.L', frm=8)
b = SEC['F2']                                          # the circle keeps turning: Em7 -> A7 -> (loop) Dm
chorus(b, tr=2, var=2, style='roll', chords=CC[:7]+['G'], roots=CR[:7]+['G1'], tones=CT[:7]+[['F4', 'G4', 'B4', 'D5']], bell=BELL_C, after='D2', padv=58, lv=58, runv=42, run_ins='riff3', choir=36, ost=True)
for i in (0, 2, 4, 5): S.line(c['bell'], b+i, CL2[i].replace('~', '').replace('^', ''), 'bell', 24, tr=2 if i == 5 else 14)
S.clear((b+6)*BAR, (b+8)*BAR, c['lead'], c['harm'], c['bell']); S.clear((b+7)*BAR, (b+8)*BAR, c['arpL'], c['arpR'], *PADS, *CHO)
S.line(c['lead'], b+6, 'G6! . . F#6 . . E6 . . . D6 . B5 . D6 .', 'lead', 58); S.line(c['harm'], b+6, 'E6! . . D6 . . B5 . . . B5 . G5 . B5 .', 'harm', 50)
S.line(c['lead'], b+7, 'C#6! . . A5 . . G5 . . . E5 . C#5 . A4 -', 'lead', 58); S.line(c['harm'], b+7, 'A5! . . E5 . . E5 . . . C#5 . A4 . E4 -', 'harm', 50)
S.line(c['bell'], b+6, '. . . . . . . . E6 B5 G5 E5 G5 B5 E6 G6', 'bell', 50); S.line(c['bell'], b+7, 'A6 . G6 . E6 . C#6 . A5 . . . . . . .', 'bell', 50)
S.pad(PADS, b+7, arps(b+7, 'A7', 'x.oxx.oxx.oxx.ox', '..x.o.x...x.o.xo', 44, 40, upL=12, upR=12), PI, 58, pump=PUMP); S.pad(CHO, b+7, V('E5', 'C#5'), CI, 36)
groove_C(b, 8, var=2); crash(b, 60); crash(b+2, 34); crash(b+4, 48); crash(b+6, 34); drums(b+3, snare='C.OX', frm=12); tutti(b+7, 'A7', ['A1', 'A1', 'A1', 'G1', 'E2', 'C#2'], 12, 12); crash(b+7, 54); fx(b+7, 'swell', 50)

# ================================================================== CODA : A7 resolves, the riff returns and leads back into the theme (loop point = A1)
b = SEC['coda']; riffband(b)
S.line(c['lead'], b, 'D5! . . . . . . . a37 a37 a37 a37 a37 a37 a37 a37', 'lead', 56); S.line(c['lead'], b+1, 'v v - .', 'lead', 50)
S.line(c['harm'], b, 'A4! . . . . . . . . . . . . . . .', 'harm', 44); S.off((b+1)*BAR+4, c['harm'])
# ------------------------------------------------------------------ doubles and echoes, written out as real tracker channels
A_, E_ = (lambda k: SEC[k]*BAR), BARS*BAR
for a, z in ((A_('C1'), A_('BR')), (A_('A3'), A_('coda')+2*BAR)):     # wide unison lead only where the tune opens up
    S.echo(c['lead'], c['ldL'], 'leadL', 0, 1.0, a, z); S.echo(c['lead'], c['ldR'], 'leadR', 0, 1.0, a, z)
S.echo(c['riff'], c['riffE'], 'riffE', 6, .80, 0, A_('A1')); S.echo(c['riff'], c['riffE'], 'riffE', 6, .62, A_('A1'), A_('BR'))
S.echo(c['riff'], c['riffE'], 'riffE', 6, .80, A_('BD'), A_('BU')+3*BAR+20); S.echo(c['riff'], c['riffE'], 'riffE', 6, .62, A_('A3'), A_('coda')); S.echo(c['riff'], c['riffE'], 'riffE', 6, .80, A_('coda'), E_)
for a, z, q in ((0, A_('C1'), .95), (A_('C1'), A_('BR'), .80), (A_('BR'), A_('CL'), .95), (A_('CL'), A_('coda'), .80), (A_('coda'), E_, .95)):   # drier where it is busy
    S.echo(c['lead'], c['eL'], 'echoL', 6, q, a, z); S.echo(c['lead'], c['eR'], 'echoR', 12, q, a, z)
S.echo(c['bell'], c['bellE'], 'bellE', 6, .9)
for sec, nb in (('BR', 8), ('BD', 9)):                  # hollow lead echoes with its own sound
    for d, k in ((6, 'eL'), (12, 'eR')):
        g = S.g[A_(sec)+d:A_(sec)+nb*BAR+d, c[k], 1]; g[(g == INUM['echoL']) | (g == INUM['echoR'])] = INUM['softF' if k == 'eL' else 'softE']
# ------------------------------------------------------------------ human touch: a few units of velocity drift on hats, shaker and ghost snares
R_ = np.random.default_rng(7)
for k in ('hat', 'perc', 'snare'):
    for r in range(S.R):
        n, i, v = S.g[r, c[k], :3]
        if n and i in (INUM['hat'], INUM['ohat'], INUM['shaker']) or (i == INUM['snare'] and n and v < 0x10+30): S.g[r, c[k], 2] = int(np.clip(v+R_.integers(-3, 4), 0x14, 0x50))
for q in range(4*BAR):                                  # the bar before the loop point must match the bar before the first theme
    for k in ('hat', 'perc', 'snare'): S.g[A_('coda')+q, c[k]] = S.g[A_('riff')+q, c[k]]
# ------------------------------------------------------------------ hygiene: nothing hangs across section cuts or the loop seam
for sec in ('riff', 'coda'):
    for k in ('lead', 'ldL', 'ldR', 'harm', 'arpL', 'arpR', 'p1', 'p2', 'p3', 'cL', 'cR', 'eL', 'eR', 'bell', 'bellE', 'zap'):
        if S.g[A_(sec), c[k], 0] == 0: S.off(A_(sec), c[k])
for k in ('ldL', 'ldR'): S.off(A_('BR'), c[k])

if __name__ == '__main__':
    B = bank.build(); out = sys.argv[1] if len(sys.argv) > 1 else 'tune.xm'
    pats = S.patterns(128)
    msg = [Instrument(t) for t in ('', '  checksum sunrise', '  d minor > f minor >', '  d flat > d minor >', '  e minor > a7 > loop', '', '  all sounds drawn', '  from sines and noise')]
    n = write_xm(out, 'checksum sunrise', pats, list(range(len(pats))), [B[k] for k in INS]+msg, NCH, SPEED, BPM, restart=SEC['A1']//4)

    print('written', out, n, 'bytes', len(pats), 'patterns', BARS*BAR*SPEED*2.5/BPM, 's')
