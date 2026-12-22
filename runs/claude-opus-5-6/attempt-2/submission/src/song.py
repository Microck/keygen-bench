"""offline activation - composition.  Written in A minor / C major coordinates; T transposes."""
from dsl import *
import numpy as np
BARS = 96
CHN = ['kick','snare','clap','hats','shaker','ride','tom','crashL','crashR','fx','bass','lead','leadL','leadR','low',
       'harm','harmE','suL','suR','arp','pluck','pluckR','pluckL','ch1','ch2','ch3','ch4','bell','bellR','hol','holE','fx2']
C = {n: i for i, n in enumerate(CHN)}
GROUPS = {'kick':['kick'],'snare':['snare','clap'],'hats':['hats','shaker','ride'],'tom':['tom'],'crash':['crashL','crashR'],'fx':['fx','fx2'],
          'bass':['bass'],'lead':['lead'],'leadecho':['leadL','leadR'],'low':['low'],'harm':['harm','harmE'],'super':['suL','suR'],'arp':['arp'],
          'pluck':['pluck','pluckR','pluckL'],'chords':['ch1','ch2','ch3','ch4'],'bell':['bell','bellR'],'hollow':['hol','holE']}
# symbol: bass, arp triad (bottom..top), pad voicing, riff (t,m,b,upper)
H = {
 'Am':   ('A1', 'A4 C5 E5',  'A3 C4 E4 A4',   'A5 E5 C5 B5'),
 'C':    ('C2', 'G4 C5 E5',  'G3 C4 E4 G4',   'G5 E5 C5 A5'),
 'G':    ('G1', 'G4 B4 D5',  'G3 B3 D4 G4',   'G5 D5 B4 A5'),
 'D/F#': ('F#1','F#4 A4 D5', 'F#3 A3 D4 F#4', 'F#5 D5 A4 G5'),
 'F':    ('F1', 'F4 A4 C5',  'F3 A3 C4 G4',   'F5 C5 A4 G5'),
 'C/E':  ('E1', 'G4 C5 E5',  'G3 C4 E4 G4',   'E5 C5 G4 D5'),
 'Dm7':  ('D2', 'F4 A4 D5',  'F3 A3 C4 D4',   'F5 D5 A4 E5'),
 'E7':   ('E1', 'G#4 B4 D5', 'G#3 B3 D4 E4',  'E5 B4 G#4 F5'),
 'E7s':  ('E1', 'A4 B4 E5',  'A3 B3 D4 E4',   'E5 B4 A4 D5'),
 'Em7':  ('E1', 'G4 B4 E5',  'G3 B3 D4 E4',   'G5 E5 B4 A5'),
 'A7':   ('A1', 'G4 C#5 E5', 'G3 A3 C#4 E4',  'G5 E5 C#5 A5'),
 'G/B':  ('B1', 'G4 B4 D5',  'G3 B3 D4 G4',   'G5 D5 B4 A5'),
 'D7':   ('D2', 'F#4 A4 C5', 'F#3 A3 C4 D4',  'F#5 D5 C5 A5'),
 'E7/G#':('G#1','G#4 B4 D5', 'G#3 B3 D4 E4',  'G#5 E5 B4 B5'),
 'Bm7b5':('B1', 'F4 A4 D5',  'F3 A3 B3 D4',   'F5 D5 B4 A5'),
 'Bm7':  ('B1', 'F#4 B4 D5', 'F#3 A3 B3 D4',  'F#5 D5 B4 A5'),
 'F#ø':  ('F#1','F#4 A4 C5', 'F#3 A3 C4 E4',  'F#5 C5 A4 E5'),
 'B7':   ('B1', 'F#4 A4 D#5', 'F#3 A3 B3 D#4', 'F#5 D#5 B4 A5'),
 'F#7':  ('F#1','F#4 A#4 C#5','F#3 A#3 C#4 E4','F#5 C#5 A#4 G5'),
 'Dm9':  ('D2', 'F4 A4 C5',  'F3 A3 C4 E4',   'E5 C5 A4 F5'),
 'Fmaj': ('F1', 'E4 A4 C5',  'E3 A3 C4 E4',   'E5 C5 A4 G5'),
 'G6':   ('G1', 'G4 B4 E5',  'G3 B3 D4 E4',   'E5 D5 B4 G5'),
 'Cmaj': ('C2', 'G4 B4 E5',  'G3 B3 C4 E4',   'E5 B4 G4 D5'),
 'Am9':  ('A1', 'G4 B4 C5',  'G3 B3 C4 E4',   'E5 C5 B4 G5'),
}
def ar(sym): return [midi(x) for x in H[sym][1].split()]
def pv(sym): return [midi(x) for x in H[sym][2].split()]
def rf(sym): return [midi(x) for x in H[sym][3].split()]
def bs(sym): return midi(H[sym][0])

CTR = [None, None]
def compose(I, mix=None):
    s = Song(len(CHN), BARS * 16)
    V = dict(kick=64, snare=51, clap=30, hat=35, ohat=28, shk=25, ride=17, crash=36, rev=34, riser=40, impact=34, tom=42, zap=26, clv=15, bigsn=40, choir=28, chip=40, tri=46, ck=50, cs=34, ch=20,
             bass=60, sub=36, lead=56, low=22, harm=27, hol=34, solo=44, sup=44, chord=41, stab=36, pad=28, padp=33, arp=39, pluck=60, bell=46)
    if mix: V.update(mix)
    B = lambda b: b * 16
    # ------------------------------------------------------------------ helpers
    def chord(t, d, notes, inst, vol, tr=0, pans=(18, 238, 66, 190)):
        for i, n in enumerate(notes):
            s.put(t, C['ch%d' % (i + 1)], n + tr, I[inst], vol, 8, pans[i])
            if d: s.off(t + d, C['ch%d' % (i + 1)])
    def xpad(t, d, notes, vol, names, pans=(18, 238, 66, 190)):
        """pad chord that releases under the next one: call with alternating channel banks for a true crossfade"""
        for i, n in enumerate(notes):
            s.put(t, C[names[i]], n, I['pad'], vol, 8, pans[i]); s.off(t + d, C[names[i]])
    def arpg(t, sym, rhythm, vol, tr=0, inst='arp'):
        bar = t // 16; ch2 = 'bellR' if (32 <= bar < 48 or 80 <= bar < 96) else 'suR'
        a = ar(sym); par = ((a[1] - a[0]) << 4) | (a[2] - a[0])
        a2 = sorted([a[1], a[2], a[0] + 12]); par2 = ((a2[1] - a2[0]) << 4) | (a2[2] - a2[0])   # next inversion up
        for i, c in enumerate(rhythm):
            if c in 'Xxo': s.put(t + i, C[ch2], a2[0] + tr, I['arpR'], vol * .94 * {'X': 1.0, 'x': .8, 'o': .55}[c])
            if c != '.': s.put(t + i, C[ch2], fx=0, par=par2)
            if c == '.':
                continue
            if c in 'Xxo': s.put(t + i, C['arp'], a[0] + tr, I[inst], vol * {'X': 1.0, 'x': .8, 'o': .55}[c])
            if c == '_' : s.off(t + i, C['arp']); continue
            s.put(t + i, C['arp'], fx=0, par=par)
    RIFF = 'tmbtmbumbtmbtmbm'
    RIFF2 = 'bmtmumtmbmtmumtm'
    def riff(t, sym, inst, vol, tr=0, pat=RIFF, n=16, off=0):
        k = dict(zip('tmbu', rf(sym)))
        for i in range(n):
            acc = 1.0 if pat[(i + off) % 16] in 'tu' else 0.72
            s.put(t + i, C['pluck'], k[pat[(i + off) % 16]] + tr, I[inst], vol * acc)
    def bassline(t, sym, pat, lead_in=None, vol=None, tr=0, up=0, third=None):
        """pat chars: R root, O octave, 5 fifth, 3 third(+oct), 8=O soft, n lead-in, . rest(note keeps), _ off"""
        vol = vol or V['bass']; r = bs(sym) + tr + up; pcs = [x - bs(sym) for x in ar(sym)]
        minor3 = 3 if any(p % 12 == 3 for p in pcs) else 4
        fifth = 6 if any(p % 12 == 6 for p in pcs) and not any(p % 12 == 7 for p in pcs) else 7
        for i, c in enumerate(pat):
            if c == '.': continue
            if c == '_': s.off(t + i, C['bass']); continue
            n = {'R': r, 'O': r + 12, '8': r + 12, '5': r + fifth, '3': r + 12 + minor3, '7': r + 10, 'r': r}.get(c)
            if c == 'n': n = midi(lead_in) + tr if lead_in else r + 12
            v = vol * (0.80 if c in '8r' else 1.0)
            s.put(t + i, C['bass'], n, I['bass'], v)
            s.log.append((t + i, 1, n, C['bass'], 'bass'))
    def crash(t, v=1.0):
        s.put(t, C['crashL'], 60, I['crL'], V['crash'] * v); s.put(t, C['crashR'], 60, I['crR'], V['crash'] * v)
    def drums(t, k='', sn='', cl='', h='', oh='', sh='', rd='', tm=''):
        if k: s.grid(C['kick'], t, k, I['kick'], V['kick'])
        if sn: s.grid(C['snare'], t, sn, I['snare'], V['snare'])
        if cl: s.grid(C['clap'], t, cl, I['clap'], V['clap'])
        if h: s.grid(C['hats'], t, h, I['hat'], V['hat'])
        if oh: s.grid(C['hats'], t, oh, I['ohat'], V['ohat'])
        if sh: s.grid(C['shaker'], t, sh, I['shk'], V['shk'])
        if rd: s.grid(C['ride'], t, rd, I['ride'], V['ride'])
    def toms(t, text, v=1.0, tr=0):
        pans = {}
        for tok in text.split():
            nm, d = tok.split(':')
            if nm != '-':
                m = midi(nm) + tr; s.put(t, C['tom'], m, I['tom'], V['tom'] * v, 8, int(np.clip(128 + (60 - m) * 7, 40, 216)))
            t += int(d)

    SEC = dict(intro=0, A=8, B=24, C=32, D=48, S=56, F=72)
    PA = ['Am', 'C', 'G', 'D/F#', 'F', 'C/E', 'Dm7', 'E7']
    # ================================================================== INTRO
    t = B(0)
    crash(t); s.put(t, C['fx2'], 60, I['impact'], V['impact'])
    # one hit to open the tune - and to land the E7 that comes round from the last bar
    s.put(t, C['kick'], 60, I['kick'], V['kick'])
    for cn, n, pan in zip(('harm', 'harmE', 'low', 'hol'), pv('Am'), (18, 238, 66, 190)): s.put(t, C[cn], n, I['stab'], V['stab'], 8, pan)
    for b, sym in enumerate(PA):
        st = ['pl1', 'pl2', 'pl2', 'pl2', 'pl3', 'pl3', 'pl3', 'pl3'][b]
        riff(t + b * 16, sym, st, V['pluck'] * [1.15, 1.15, 1.1, 1.1, 1.15, 1.1, 1.15, 1.2][b])
        xpad(t + b * 16, 16, pv(sym), V['pad'] * [.7, .75, .8, .85, .9, .95, 1, 1][b], (('ch1', 'ch2', 'ch3', 'ch4'), ('harm', 'harmE', 'low', 'hol'))[b % 2])
    for b in range(4):
        s.put(t + b * 16, C['bass'], bs(PA[b]) + (0 if b else 0), I['sub'], V['sub'] * .9)
    for b in range(4, 7): bassline(t + b * 16, PA[b], 'R_R_R_R_R_R_R_R_', vol=V['bass'] * [.62, .72, .84][b - 4])
    bassline(t + 7 * 16, 'E7', 'R_R_R_R_R_O_R_O_', vol=V['bass'] * .95)
    # the little 8-bit kit opens the show (and comes back alone for the fake drop)
    s.grid(C['hats'], t + 16, 'x...o...x...o.oo', I['chat'], V['ch'] * .55)
    for b in (2, 3):
        s.grid(C['kick'], t + b * 16, 'X...X...X...X...' if b == 2 else 'X..X..X.X..X..X.', I['ckick'], V['ck'] * .72)
        s.grid(C['hats'], t + b * 16, 'x.o.x.oox.o.x.oo', I['chat'], V['ch'] * .8); drums(t + b * 16, sh='-.,.-.,.-.,.-.,.')
    s.grid(C['snare'], t + 3 * 16, '....x.......x...', I['csn'], V['cs'] * .7)
    for b in (4, 5, 6): drums(t + b * 16, k='x...x...x...x...' if b < 6 else 'X...X...X...X...', h='..o...o...o...o.', sh='x-o-x-o-x-o-x-o-')
    drums(t + 7 * 16, k='X...X...X.......', h='..o...o.........')
    s.grid(C['snare'], t + 5 * 16, '....-.......-...', I['snare'], V['snare'])
    s.grid(C['snare'], t + 6 * 16, '....o..,....o.-o', I['snare'], V['snare'])
    s.grid(C['snare'], t + 7 * 16, '-.-.-.-.ooxxXX..', I['snare'], V['snare'])
    s.put(B(7), C['fx'], 60, I['rev'], V['rev']); s.put(B(3), C['fx'], 60, I['rev'], V['rev'] * .8)
    s.grid(C['snare'], B(3) + 8, '......-o', I['snare'], V['snare'])
    for b in range(8): arpg(t + b * 16, PA[b], 'x..x..x.x..x..x.', V['arp'] * [.42, .46, .50, .55, .7, .8, .9, 1][b])
    # the bell hints at the chorus melody before anyone knows it is one
    s.line(C['bell'], B(0), 'A5:6 G5:2 A5:3 C6:3 B5:8 A5:2 B5:3 D6:3 E6:8 D6:2 B5:3 G5:3 C6:8 B5:2 A5:8', I['bell'], V['bell'] * .70, vib=False, tag='bell')
    s.line(C['bell'], B(4), 'F5:6 E5:2 F5:3 A5:3 G5:8 F5:2 G5:3 B5:3 C6:8 B5:2 C6:3 E6:3 D6:8', I['bell'], V['bell'] * .80, vib=False, check=54, tag='bell', ring=True)
    # pick-up run into the theme
    s.line(C['lead'], B(7) + 6, 'E5:1 F5:1 G#5:1 A5:1 B5:1 C6:1 D6:1 B5:1 G#5:2', I['lead'], V['lead'] * .85, vib=False, tag='lead')

    # ================================================================== THEME A
    t = B(8)
    A1 = ('A5:3 G#5:1 A5:2 E5:2 C5:2 D5:2 E5:4 | G5:6 F5:1 E5:1 D5:3 E5:3 C5:2 | D5:3 C#5:1 D5:2 B4:2 G4:2 A4:2 B4:4 | D5:6 E5:1 F#5:1 A5:3 F#5:3 G5:2 |'
          'A5:3 G5:1 A5:2 F5:2 C5:2 D5:2 F5:4 | G5:6 A5:1 B5:1 C6:3 B5:3 G5:2 | F5:3 E5:1 F5:2 A5:2 G5:2 F5:2 E5:2 D5:2 | E5:6 F#5:1 G#5:1 B5:4 G#5:4')
    A2 = ('{G#5}A5:3! G#5:1 A5:2 E5:2 C5:2 D5:2 E5:4 | G5:6 F5:1 _E5:1 D5:3 E5:3 G5:2 | B5:3! A#5:1 B5:2 G5:2 D5:2 E5:2 G5:4 | A5:6 B5:1 _C#6:1 D6:3 C#6:3 A5:2 |'
          'C6:3! B5:1 C6:2 A5:2 F5:2 G5:2 A5:4 | {D6}E6:6 D6:1 _C6:1 B5:3 C6:3 G5:2 | A5:3 G5:1 F5:2 D5:2 G#5:2 B5:2 D6:2 B5:2 | A5:12\\ -:4')
    s.line(C['lead'], t, A1, I['lead'], V['lead'] * .95, check=128, tag='lead')
    s.line(C['lead'], t + 128, A2, I['lead'], V['lead'] * .95, check=128, tag='lead')
    s.line(C['low'], t + 128, A2, I['hol'], V['low'], tr=-12, check=128, tag='low')
    TW = ('A5:3 G5:1 A5:2 F5:2 C5:2 E5:2 F5:4 | C6:6 B5:1 A5:1 G5:3 A5:3 E5:2 | F5:3 E5:1 D5:2 A4:2 E5:2 G#5:2 B5:2 G#5:2 | E5:12\\\\ -:4')
    s.line(C['harm'], t + 192, TW, I['harm'], V['harm'] * .92, check=64, tag='harm')          # twin lead for the last four bars
    lead_in = ['B1', 'A1', 'G2', 'A1', 'C2', 'C2', 'D#2', 'G#1']
    for p in range(2):
        for b, sym in enumerate(PA):
            q = t + p * 128 + b * 16
            if p == 1 and b == 6:
                bassline(q, 'Dm7', 'R.OR.RO.'); bassline(q + 8, 'E7', 'R.OR.On.', lead_in='G#1'); 
            elif p == 1 and b == 7:
                bassline(q, 'Am', 'R.OR.RO.'); bassline(q + 8, 'A7', 'R.OR3.n.', lead_in='C#2')
            else:
                pat = 'R.OR.RO.R.OR.Rn.'
                if p == 1 and b in (1, 2, 4): pat = 'R.OR.5O.R.O5.On.'
                if p == 0 and b == 7: pat = 'R.OR.RO.R.3R5.n.'
                bassline(q, sym, pat, lead_in=lead_in[b])
    # drums A
    K = 'X...X...X...X...'; S1 = '....X.......X...'; S2 = '....X..,.,..X..,'
    for b in range(16):
        q = t + b * 16; two = b >= 8
        k = K if b % 4 != 3 else 'X...X...X..xX...'
        sn = S2 if b % 2 else S1
        if b % 8 == 3: sn = '....X..,.,..X.-o'
        if b in (7,): k, sn = 'X...X...X.......', '....X...x.xxXoXX'
        if b == 15: k, sn = 'X...X...X.X.....', '....X.......X.xx'
        drums(q, k=k, sn=sn, h='o.x.o.x.o.x.o.x.' if not two else 'o...o...o...o...', sh='o-x-o-x-o-x-o-x-')
        if two and b != 15: drums(q, cl='....x.......x...'); s.grid(C['hats'], q, '..x...x...x...x.', I['ohat'], V['ohat'])
        elif not two and b % 4 == 3: s.grid(C['hats'], q, '..............x.', I['ohat'], V['ohat'])
    toms(B(23) + 8, 'D4:2 A3:1 A3:1 F3:2 D3:2')
    crash(t); crash(t + 128, .72)
    # chips + riff + pads
    for p in range(2):
        for b, sym in enumerate(PA):
            q = t + p * 128 + b * 16
            half = {(1, 6): ('Dm7', 'E7'), (1, 7): ('Am', 'A7')}.get((p, b))
            if half:
                for h, sy in enumerate(half):
                    arpg(q + 8 * h, sy, 'x..x..x.', V['arp']); riff(q + 8 * h, sy, 'pl2', V['pluck'] * .62, n=8)
                    chord(q + 8 * h, 0, pv(sy), 'padp', V['padp'] * .7)
            else:
                arpg(q, sym, '..xx..xx..xx..xx' if p == 0 else 'x..x..x.x..x..x.', V['arp'])
                riff(q, sym, 'pl2', V['pluck'] * (.72 if p == 0 else .62))
                if p == 1: chord(q, 0, pv(sym), 'padp', V['padp'] * .7)
    # bell twinkles answering the held notes in A2
    for b, tx in ((1, 'E6:1 C6:1 G5:1 E6:1'), (3, 'F#6:1 D6:1 A5:1 F#6:1'), (5, 'G6:1 E6:1 C6:1 G5:1')):
        s.line(C['bell'], t + 128 + b * 16 + 2, tx, I['bell'], V['bell'] * .42, vib=False, ring=True)

    # ================================================================== THEME B  (rising bass)
    t = B(24)
    PB_ = [('Dm7',), ('Em7',), ('F',), ('G',), ('Am',), ('G/B',), ('C', 'D7'), ('E7s', 'E7')]
    B1 = ('-:2 A3:2 D4:2 F4:4 ~G4:4 F4:2 | -:2 B3:2 E4:2 G4:4 ~A4:4 G4:2 | -:2 C4:2 F4:2 A4:4 ~B4:4 A4:2 | -:2 D4:2 G4:2 B4:4 ~D5:4 B4:2 |'
          'C5:6 B4:2 C5:3 E5:3 D5:8 C5:2 D5:3 G5:3 E5:8 D5:2 F#5:3 A5:3 B5:6 ~A5:4 | G#5:1 B5:1 E6:1 D6:1 B5:1 G#5:1 E5:1 G#5:1')
    s.line(C['hol'], t, B1, I['hol'], V['hol'], check=128, tag='hollow', vdepth=4)
    for b in range(4, 8):       # the riff creeps back in while the bass climbs
        for h, sy in enumerate(PB_[b]): riff(t + b * 16 + 8 * h, sy, 'pl2' if b < 6 else 'pl3', V['pluck'] * (.34 + .08 * (b - 4)), n=(16 if len(PB_[b]) == 1 else 8) - (4 if b == 7 and h == 1 else 0))
    # octave support growing in the 2nd half
    B2 = ('C5:6 B4:2 C5:3 E5:3 D5:8 C5:2 D5:3 G5:3 E5:8 D5:2 F#5:3 A5:3 B5:6 ~A5:4 | G#5:1 B5:1 E6:1 D6:1 B5:1 G#5:1 E5:1 G#5:1')
    s.line(C['lead'], t + 64, B2, I['lead'], V['lead'] * .80, check=64, tag='lead')
    PB = PB_
    ups = {'Em7': 12, 'F': 12, 'G': 12, 'Am': 12, 'G/B': 12, 'C': 12, 'D7': 12, 'E7s': 24, 'E7': 24}
    ups = {'Dm7': 0, 'Em7': 12, 'F': 12, 'G': 12, 'Am': 12, 'G/B': 12, 'C': 12, 'D7': 12, 'E7s': 12, 'E7': 12}
    bl = ['D2', 'F2', 'G2', 'A2', 'B2', 'C3', 'D3', 'E2']
    for b, syms in enumerate(PB):
        q = t + b * 16
        if len(syms) == 1:
            bassline(q, syms[0], 'R....RO._.R...n.' if b < 4 else 'R.OR..R.O.R.RRn.', lead_in=['E2', 'F2', 'G2', 'A2', 'B2', 'C3'][b], up=ups[syms[0]])
            chord(q, 0, pv(syms[0]), 'padp', V['padp'] * .92)
            arpg(q, syms[0], '......x..x..x...' if b < 4 else 'x..x..x.x..x..x.', V['arp'] * .9)
            if b < 4:       # a ping in the hole the melody leaves on the downbeat
                s.put(q, C['pluck'], rf(syms[0])[0], I['pl3'], V['pluck'] * .85); s.put(q + 1, C['pluck'], rf(syms[0])[0] + 12, I['pl3'], V['pluck'] * .6)
        else:
            for h, sy in enumerate(syms):
                bassline(q + 8 * h, sy, 'R.OR..R.' if b == 6 else ('R.R.R.RR' if h == 0 else 'R.R.'), up=ups[sy])
                chord(q + 8 * h, 0, pv(sy), 'padp', V['padp'] * .92)
                arpg(q + 8 * h, sy, 'x..x..x.', V['arp'])
    for b in range(4):
        q = t + b * 16
        drums(q, k='X.........X.....' if b % 2 == 0 else 'X..x......X...x.', sn='........X.......' if b % 2 == 0 else '........X..,..,.', h='x...o...x...o...', sh='x.-.x.-.x.-.x.-.')
    for b in range(4): s.put(t + b * 16 + 8, C['clap'], 60, I['bigsn'], V['bigsn'])
    for b in range(4, 7):
        q = t + b * 16
        drums(q, k='X.....X...X.....' if b < 6 else 'X...X...X...X...', sn='....X.......X...', h='o.x.o.x.o.x.o.x.', sh='o-x-o-x-o-x-o-x-')
    drums(t + 7 * 16, k='X.X.X.X.XXX.....', sn='o.o.o.o.ooxxX...')
    s.off(t + 7 * 16 + 12, C['bass'])
    crash(t, .9); s.put(t, C['fx2'], 60, I['impact'], V['impact'] * .7)
    s.put(B(28), C['fx'], 60, I['riser'], V['riser'])
    s.put(B(31), C['fx2'], 60, I['rev'], V['rev'])

    # ================================================================== CHORUS
    L1 = 'A5:6 G5:2 A5:3 C6:3 B5:8 A5:2 B5:3 D6:3 E6:8 D6:2 B5:3 G5:3 C6:8 B5:2 A5:4 G5:2 E5:2'
    L2 = 'F5:6 E5:2 F5:3 A5:3 G5:8 F5:2 G5:3 B5:3 C6:8 B5:2 C6:3 E6:3 D6:8 B5:2 G#5:3 B5:3 G#5:2'
    L3 = 'A5:6 G5:2 A5:3 C6:3 ^B5:8 A5:2 B5:3 D6:3 ^E6:8 D6:2 E6:3 F6:3 ^E6:8 C6:2 A5:4 B5:2 C6:2'
    L4 = '^D6:6 C6:2 A5:3 F5:3 ^B5:8 A5:2 G#5:3 B5:3 A5:18\\\\'
    N3 = 'F5:6 E5:2 F5:3 A5:3 G5:8 F5:2 G5:3 B5:3 B5:8 G#5:2 B5:3 D6:3 C6:8 A5:2 E5:4 G5:2 A5:2'
    N4 = 'A5:6 A5:2 F5:3 D5:3 G#5:8 E5:2 E5:3 G#5:3 E5:18'
    PC = [('F',), ('G',), ('Em7',), ('Am', 'A7'), ('Dm7',), ('G',), ('C',), ('E7',), ('F',), ('G',), ('E7/G#',), ('Am',), ('Dm7',), ('E7',), ('Am',), ('Am',)]
    def chorus(b0, T, final=False):
        t = B(b0)
        lines = (L1, L2, L3, L4)
        if final:        # last time round: chromatic approach notes and a turn before the second phrase
            lines = ('A5:6 G5:1 _G#5:1 A5:3 C6:3 ^B5:8 A5:1 _A#5:1 B5:3 D6:3 ^E6:8 D6:1 _C6:1 B5:3 G5:3 ^C6:8 B5:2 A5:2 B5:1 _A5:1 G5:2 E5:2',
                     'F5:6 D#5:1 _E5:1 F5:3 A5:3 ^G5:8 F5:1 _F#5:1 G5:3 B5:3 ^C6:8 B5:2 C6:3 E6:3 ^D6:8 B5:2 G#5:3 B5:3 G#5:2', L3,
                     '^D6:6 C6:2 A5:3 F5:3 ^B5:8 A5:2 G#5:3 B5:3 A5:4 B5:2 C6:2 ^E6:10')   # and this time the last note climbs
        for k, L in enumerate(lines):
            tt = t + 64 * k; n = 64 if k < 3 else 48
            s.line(C['lead'], tt, L, I['lead'], V['lead'], tr=T, check=n, tag='lead')
            s.line(C['suL'], tt, L, I['suL'], V['sup'], tr=T - 12, check=n, vib=True, vdepth=2)
            s.line(C['suR'], tt, L, I['suR'], V['sup'], tr=T - 12, check=n, vib=True, vdepth=2)
        for k, L in ((2, N3), (3, N4.replace('E5:18', 'E5:4 G5:2 A5:2 ^C6:10') if final else N4)):
            s.line(C['harm'], t + 64 * k, L, I['harm'], V['harm'], tr=T, check=64 if k == 2 else 48, tag='harm')
        nb = len(PC)
        for b, syms in enumerate(PC):
            q = t + b * 16
            if b >= 14: break
            nxt = PC[b + 1][0]
            up = {'D2': 0}.get(H[syms[0]][0], 0)
            if len(syms) == 2:
                bassline(q, syms[0], 'R.RR..OR', tr=T); bassline(q + 8, syms[1], '..RR.3', tr=T)
            else: bassline(q, syms[0], {4: 'R.RR..OR..R5.O', 7: 'R.RR..OR.R3.5O', 10: 'R.RR..3R..RR.5'}.get(b, 'R.RR..OR..RR.O'), tr=T)
            nn = bs(nxt) + T
            s.put(q + 14, C['bass'], nn, I['bass'], V['bass']); 
            for h, sy in enumerate(syms):
                d = 16 // len(syms)
                chord(q + h * d, 0, pv(sy), 'chord', V['chord'], tr=T)
                arpg(q + h * d, sy, 'x.xx.xx.x.xx.xx.'[:d], V['arp'] * .9, tr=T)
                riff(q + h * d, sy, 'pl3', V['pluck'] * .52, tr=T, pat=RIFF2, n=d)
        q = t + 7 * 16 + 8
        for i, v in ((0, 1), (2, .8), (4, 1), (5, .75), (6, .9), (7, .75)):
            chord(q + i, 0, pv('E7'), 'stab', V['stab'] * v * .66, tr=T)
        for b in range(14):
            q = t + b * 16
            k = K if b % 4 != 3 else 'X...X...X..xX.x.'
            sn = S2 if b % 2 else S1
            if b == 7: k, sn = 'X...X...X.X.X...', '....X..xX.xxXoXX'
            if b == 13: k = 'X...X...X..x..x.'
            drums(q, k=k, sn=sn, cl='....X.......X...' if b != 7 else '....X...........', h='o..xo..xo..xo..x' if final else 'o...o...o...o...', sh='o-x-o-x-o-x-o-x-',
                  rd='x.o.x.o.x.o.x.o.' if b >= 8 or final else '')
            s.grid(C['hats'], q, '..x...x...x...x.', I['ohat'], V['ohat'])
        crash(t); crash(t + 128); s.put(t, C['fx2'], 60, I['impact'], V['impact'] * .8)
        if final:
            CF = ('A4:2 C5:2 F5:4 -:8 | B4:2 D5:2 G5:4 -:8 | G4:2 B4:2 E5:4 -:8 | A4:2 C5:2 E5:4 C#5:2 E5:2 G5:4 |'
                  'A4:2 D5:2 F5:4 -:8 | B4:2 D5:2 G5:4 -:8 | G4:2 C5:2 E5:4 -:8 | B4:2 D5:2 G#5:4 -:8')
            s.line(C['hol'], t, CF, I['hol'], V['hol'] * .50, tr=T, check=128, tag='hollow')
            CF2 = ('A4:2 C5:2 F5:4 -:8 | B4:2 D5:2 G5:4 -:8 | G#4:2 B4:2 E5:4 -:8 | A4:2 C5:2 E5:4 C5:2 E5:2 A5:4 | A4:2 D5:2 F5:4 -:8 | G#4:2 B4:2 E5:4 -:8')
            s.line(C['hol'], t + 128, CF2, I['hol'], V['hol'] * .46, tr=T, check=96, tag='hollow')
        if final:        # descant: one distant voice over the last eight bars
            s.line(C['bell'], t + 128, 'C6:16 D6:16 D6:16 C6:8 E6:8 F6:16 E6:8 D6:8 E6:16', I['choir'], V['choir'] * .85, tr=T, vib=False, check=112, tag='choir')
        toms(t + 7 * 16 + 8, 'E4:1 E4:1 D4:1 D4:1 B3:1 B3:1 G#3:1 G#3:1', .75 if final else .9, tr=T)
        if final: crash(t + 64, .7); crash(t + 192, .7)
    chorus(32, 0)
    for k in range(4, 12): s.put(B(46) + k, C['lead'], fx=0, par=0x37)      # held note breaks into a chip chord
    # bars 47-48: landing into the break
    q = B(46)
    chord(q, 24, pv('Am'), 'chord', V['chord']); bassline(q, 'Am', 'R.RR..OR..RR.O5.'); bassline(q + 16, 'Am', 'R.......R_......', vol=V['bass'])
    drums(q, k='X...X...X...X...', sn='....X.......X.xx', cl='....X.......X...', h='o...o...o...o...', sh='o-x-o-x-o-x-o-x-')
    drums(q + 16, k='X.......'); s.put(q + 16, C['clap'], 60, I['bigsn'], V['bigsn'] * 1.05)
    riff(q, 'Am', 'pl3', V['pluck'] * .62, pat=RIFF2); riff(q + 16, 'Am', 'pl2', V['pluck'] * .62, pat=RIFF2, n=8); riff(q + 24, 'Am', 'pl1', V['pluck'] * .6, pat=RIFF2, n=8)
    arpg(q, 'Am', 'x.xx.xx.x.xx.xx.', V['arp'] * .9)
    crash(q, .8)
    toms(B(47), 'A3:2 A3:1 E3:1 -:4')
    s.put(B(47), C['fx2'], 60, I['rev'], V['rev'])

    # ================================================================== BREAK
    t = B(48)
    held = {}
    PD = ['Dm9', 'Fmaj', 'Em7', 'G6', 'Cmaj', 'Am9', 'F#ø', None]
    DB = 'A5:12 G5:4 A5:6 C6:6 B5:16 A5:4 B5:6 D6:6 E6:16 D6:4 B5:6 G5:6 C6:16 B5:4 A5:8 G#5:8'
    s.line(C['bell'], t, DB, I['bell'], V['bell'], check=128, vib=False, tag='bell')
    s.line(C['lead'], t, DB, I['hol'], V['hol'] * .58, check=128, tag='lead', vdepth=3)      # breathy double keeps the long notes singing
    CM = '-:4 A3:2 C4:2 F4:4 ~E4:4 | C4:12 -:4 | -:4 B3:2 D4:2 G4:4 ~E4:4 | D4:12 -:4 | -:4 C4:2 E4:2 B4:4 ~G4:4 | E4:12 -:4 | -:4 C4:2 E4:2 A4:4 ~F#4:4 | B4:8 ~D5:8'
    s.line(C['hol'], t, CM, I['hol'], V['hol'] * .62, check=128, tag='hollow', vdepth=4)
    for b, sym in enumerate(PD):
        q = t + b * 16
        for h, sy in enumerate((sym,) if sym else ('E7s', 'E7')):
            xpad(q + 8 * h, 16 if sym else 8, pv(sy), V['pad'] * 1.1, (('ch1', 'ch2', 'ch3', 'ch4'), ('harmE', 'low', 'arp', 'ride'))[(b + h) % 2])
            s.put(q + 8 * h, C['bass'], bs(sy) + (0), I['sub'], V['sub'])
            k = rf(sy); seq = [2, 1, 0, 1, 3, 1, 0, 1]
            if not sym: riff(q + 8 * h, sy, 'pl2' if h == 0 else 'pl3', V['pluck'] * (.5 + .12 * h), n=8 if h == 0 else 4); continue
            for i in range(0, 16 if sym else 8, 2):
                s.put(q + 8 * h + i, C['pluck'], k[seq[(i // 2) % 8]] - (0), I['pl1' if b < 4 else 'pl2'], V['pluck'] * (.70 if i % 4 == 0 else .48))
        for h, sy in enumerate((sym,) if sym else ('E7s', 'E7')):       # choir joins from the second half
            if b >= 2:
                vo = {'Em7': 'G4 B4 D5', 'G6': 'G4 B4 E5', 'Cmaj': 'G4 B4 E5', 'Am9': 'G4 C5 E5', 'F#ø': 'A4 C5 E5', 'E7s': 'A4 B4 E5', 'E7': 'G#4 B4 D5'}[sy].split()
                for i, (cn, pan) in enumerate((('suL', 40), ('suR', 216), ('harm', 128))):
                    new = held.get(cn) != vo[i]; held[cn] = vo[i]          # common tones are held, not re-struck
                    s.put(q + 8 * h, C[cn], midi(vo[i]) if new else None, I['choir'] if new else None, V['choir'] * min(1, .55 + .1 * b), 8, pan)
    for cn in ('suL', 'suR', 'harm'): s.off(B(56), C[cn])
    crash(t, .7); s.put(t, C['fx'], 60, I['impact'], V['impact'] * .9)
    for b in range(2, 8): drums(t + b * 16, h='..-...-...-...-.' if b < 4 else '-.o.-.o.-.o.-.o.', sh=',.-.,.-.,.-.,.-.' if b < 6 else '-,o,-,o,-,o,-,o,')
    for b in range(4, 6): drums(t + b * 16, k='o.........o.....')
    s.grid(C['snare'], t + 6 * 16, ',...,...,...-...-.-.-.-.-ooxX...', I['snare'], V['snare'])
    s.grid(C['kick'], t + 6 * 16, 'o...o...o...o...x.x.x.x.xxxx....', I['kick'], V['kick'])
    s.put(B(52), C['fx'], 60, I['riser'], V['riser'] * 1.1)
    s.put(B(55), C['fx2'], 60, I['rev'], V['rev'] * 1.1)
    s.line(C['lead'], B(55) + 8, 'G#5:1 B5:1 D6:1 F6:1 E6:1 D6:1 B5:1 G#5:1', I['solo'], V['solo'] * .8, vib=False, tag='solo')

    # ================================================================== FAKE DROP: theme A on a 1985 sound chip
    t = B(56)
    CA = ('A5:3 G#5:1 A5:2 E5:2 C5:2 D5:2 E5:4 | G5:3 A5:1 G5:2 F5:1 E5:1 D5:3 E5:3 C5:2 | D5:3 C#5:1 D5:2 B4:2 G4:2 A4:2 B4:4 | D5:3 C#5:1 D5:2 E5:1 F#5:1 A5:3 F#5:3 G5:2 |'
          'C6:3! B5:1 C6:2 A5:2 F5:2 G5:2 A5:4 | E6:3 F6:1 E6:2 D6:1 C6:1 B5:3 C6:3 G5:2 | A5:3 G5:1 F5:2 D5:2 G#5:2 B5:2 D6:2 B5:2 | A5:12\\\\ -:4')
    s.line(C['lead'], t, CA, I['sq50'], V['chip'], check=128, tag='lead')
    s.line(C['harm'], t + 64, TW, I['sq25'], V['chip'] * .62, check=64, tag='harm')
    for k in range(2, 8): s.put(B(63) + k, C['lead'], fx=0, par=0x37)       # last note opens into an arpeggio chord, C64 manners
    PF = [('Am',), ('C',), ('G',), ('D/F#',), ('F',), ('C/E',), ('Dm7', 'E7'), ('Am', 'E7s')]
    li = ['B1', 'A1', 'G2', 'A1', 'C2', 'C2']
    for b, syms in enumerate(PF):
        q = t + b * 16; d = 16 // len(syms)
        for h, sy in enumerate(syms):
            a = ar(sy); par = ((a[1] - a[0]) << 4) | (a[2] - a[0])
            for i in range(d):
                if i in (0, 6, 12): s.put(q + h * d + i, C['arp'], a[0], I['arpS'], V['arp'] * .74)
                s.put(q + h * d + i, C['arp'], fx=0, par=par)
            pat = 'R.OR.RO.R.OR.Rn.' if d == 16 else 'R.OR.RO.'
            for i, c in enumerate(pat):
                if c == '.': continue
                n = bs(sy) + 12 + (12 if c == 'O' else 0)
                if c == 'n': n = midi(li[b]) + 12
                s.put(q + h * d + i, C['bass'], n, I['tri'], V['tri'])
        if b >= 6:      # the real bass fades back in underneath
            for h, sy in enumerate(syms):
                for i in (0, 2, 4, 6): s.put(q + h * d + i, C['low'], bs(sy) + (12 if bs(sy) < 30 else 0), I['bass'], V['bass'] * (.45 + .1 * (b - 6) + .05 * h))
    s.off(B(64), C['low'])
    for b in range(8):
        q = t + b * 16
        s.grid(C['kick'], q, 'X..X..X.X...X...' if b % 2 == 0 else 'X..X..X.X..X..X.', I['ckick'], V['ck'])
        s.grid(C['snare'], q, '....X.......X...' if b % 4 != 3 else '....X.......X.XX', I['csn'], V['cs'])
        s.grid(C['hats'], q, 'x.o.x.oox.o.x.oo', I['chat'], V['ch'])
    for b in range(4, 7):
        drums(t + b * 16, sh='o-x-o-x-o-x-o-x-')
        s.grid(C['clap'], t + b * 16, 'X...X...X...X...', I['kick'], V['kick'] * [.55, .68, .8][b - 4])
    q = B(63); s.clear(C['snare'], q, q + 16); s.clear(C['kick'], q, q + 16)
    drums(q, k='X...X...X.X.XXXX', sn='....X...o.o.xxXX', sh='o-x-o-x-o-x-o-x-')
    s.put(B(60), C['fx'], 60, I['riser'], V['riser'] * 1.1); s.put(B(63), C['fx2'], 60, I['rev'], V['rev'] * 1.1)
    for i in range(4): s.off(B(56), C['ch%d' % (i + 1)])

    # ================================================================== SOLO (circle of fifths, Am -> Em -> Bm)
    t = B(64)
    PS = ['Am', 'Dm7', 'G', 'C', 'F', 'Bm7b5', 'E7', 'Am', 'Am', 'D7', 'G', 'C', 'F#ø', 'B7', 'Em7', 'F#7']
    S1_ = ('/E6:6! D6:1 C6:1 B5:2 C6:2 A5:4 | F6:3! E6:1 D6:2 A5:2 F5:1 G5:1 A5:1 B5:1 C6:2 D6:2 | B5:3! A5:1 G5:2 D5:2 B4:1 D5:1 G5:1 B5:1 /D6:4 | E6:2! D6:1 C6:1 D6:2 C6:1 B5:1 C6:2 G5:2 E5:4 |'
           'A5:1! C6:1 F6:1 C6:1 A5:1! F5:1 C5:1 F5:1 A5:1! C6:1 A5:1 F5:1 C5:1! A4:1 C5:1 F5:1 | B4:1! D5:1 F5:1 A5:1 B5:1! D6:1 F6:1 D6:1 B5:1! A5:1 F5:1 D5:1 B4:1! D5:1 F5:1 A5:1 |'
           'G#5:1! B5:1 D6:1 F6:1 E6:1! D6:1 B5:1 G#5:1 B5:1! G#5:1 E5:1 D5:1 E5:1! G#5:1 B5:1 D6:1 | C6:3! B5:1 A5:2 G#5:1 A5:1 /E5:8\\\\')
    def tap(a, tail):
        x = a.split(); o = []
        for i in range(12): o.append(('' if i % 3 == 0 else '_') + x[i % 3] + ':1' + ('!' if i % 3 == 0 else ''))
        y = tail.split()
        return ' '.join(o) + ' %s:1! _%s:1 %s:1 _%s:1 | ' % tuple(y)
    S2_ = (tap('C6 A5 E5', 'D6 C6 A5 E5') + tap('C6 A5 F#5', 'E6 D6 C6 A5') + tap('B5 G5 D5', 'D6 B5 G5 B5') + tap('E6 C6 G5', 'E6 D6 C6 B5') +
           'F#5:1! A5:1 C6:1 E6:1 A5:1! C6:1 E6:1 F#6:1 E6:1! C6:1 A5:1 C6:1 E6:1! F#6:1 E6:1 C6:1 | D#6:1! B5:1 F#5:1 A5:1 B5:1! D#6:1 F#6:1 D#6:1 B5:1! A5:1 F#5:1 D#5:1 F#5:1! A5:1 B5:1 D#6:1 |'
           'E6:3! D6:1 B5:2 G5:2 E5:1! F#5:1 G5:1 A5:1 B5:1! C#6:1 D6:1 E6:1 | /F#6:6! E6:2 C#6:2 A#5:2 -:4')
    s.line(C['lead'], t, S1_, I['solo'], V['solo'], check=128, tag='solo', vdepth=4)
    s.line(C['lead'], t + 128, S2_, I['solo'], V['solo'], check=128, tag='solo', vdepth=4)
    HS = (tap('A5 E5 C5', 'B5 A5 E5 C5') + tap('A5 F#5 D5', 'C6 B5 A5 F#5') + tap('G5 D5 B4', 'B5 G5 D5 G5') + tap('C6 G5 E5', 'C6 B5 A5 G5') +
          'A4:1! C5:1 E5:1 F#5:1 C5:1! E5:1 F#5:1 A5:1 C6:1! A5:1 E5:1 A5:1 C6:1! E6:1 C6:1 A5:1 | B5:1! F#5:1 D#5:1 F#5:1 F#5:1! B5:1 D#6:1 B5:1 F#5:1! D#5:1 B4:1 A4:1 D#5:1! F#5:1 A5:1 B5:1 |'
          'B5:3! B5:1 G5:2 E5:2 B4:1! D5:1 E5:1 F#5:1 G5:1! A5:1 B5:1 C#6:1 | /C#6:6! A#5:2 F#5:2 E5:2 -:4')
    s.line(C['harm'], t + 128, HS, I['harm'], V['harm'] * .9, check=128, tag='harm', vdepth=4)
    BK = ['X.x.......xx....', 'X.x...x...x..x..']; SK = ['....X..,.,..X..,', '....X..,.,..X.,o']
    lead_s = ['C2', 'F1', 'B1', 'E2', 'C2', 'F1', 'G#1', 'G1', 'C2', 'F#1', 'B1', 'G1', 'C2', 'D#2', 'F1', None]
    for b, sym in enumerate(PS):
        q = t + b * 16
        if b < 15:
            bassline(q, sym, 'R.O.5.O.R.3.5.n.' if b < 8 else 'R.OR5.O.R.3R5.n.', lead_in=lead_s[b])
            arpg(q, sym, 'x..x..x.x..x..x.' if b < 8 else 'x.xx.xx.x.xx.xx.', V['arp'] * .85)
            if b >= 4: chord(q, 0, pv(sym), 'padp', V['padp'] * .9)
            else: chord(q, 3, pv(sym), 'stab', V['stab'], 0); chord(q + 6, 3, pv(sym), 'stab', V['stab'] * .8, 0)
            fill = b in (3, 7, 11)
            drums(q, k=BK[b % 2], sn=SK[b % 2] if not fill else '....X..,.x..X.XX', h='o.x.o.x.o.x.o.x.' if b < 8 else 'o...o...o...o...', sh='o-x-o-x-o-x-o-x-', cl='....x.......x...' if b >= 8 else '')
            if b >= 8: s.grid(C['hats'], q, '..x...x...x...x.', I['ohat'], V['ohat']); drums(q, rd='x...o...x...o...')
    q = t + 15 * 16
    for h in (0, 6, 10):
        chord(q + h, 2, pv('F#7'), 'stab', V['stab'] * 1.25); drums(q + h, k='X'); s.put(q + h, C['clap'], 60, I['bigsn'], V['bigsn']); s.put(q + h, C['bass'], bs('F#7'), I['bass'], V['bass']); s.off(q + h + 2, C['bass'])
    s.grid(C['snare'], q + 12, 'xxXX', I['snare'], V['snare']); toms(q + 11, 'F#4:1 C#4:1 A#3:1 F#3:1 C#3:1')
    crash(t); crash(t + 128); s.put(t, C['fx2'], 60, I['impact'], V['impact'] * .8); s.put(q, C['fx2'], 60, I['rev'], V['rev'] * 1.1)
    s.put(B(76), C['fx'], 60, I['riser'], V['riser'])

    # ================================================================== FINAL CHORUS, a tone up
    chorus(80, 2, final=True)
    q = B(94)   # Bm | Bm7 E7 -> home
    crash(q, .9)
    chord(q, 0, [x + 2 for x in pv('Am')], 'chord', V['chord'])
    chord(q + 16, 0, pv('Bm7'), 'chord', V['chord']); chord(q + 24, 8, pv('E7'), 'chord', V['chord'])
    bassline(q, 'Am', 'R.RR..OR..RR.O5.', tr=2); bassline(q + 16, 'Bm7', 'R.RR..R.'); bassline(q + 24, 'E7', 'R.R.R.n.', lead_in='G#1')
    drums(q, k='X...X...X...X...', sn='....X..,.,..X..,', cl='....X.......X...', h='o..xo..xo..xo..x', sh='o-x-o-x-o-x-o-x-', rd='x.o.x.o.x.o.x.o.')
    drums(q + 16, k='X...X...X.X.....', sn='....X..xX.xxXXX.', cl='....X...........', h='o..xo..x', sh='o-x-o-x-')
    toms(q + 16 + 8, 'E4:1 E4:1 B3:1 B3:1 G#3:1 G#3:1 E3:1 -:1', .9)
    riff(q, 'Am', 'pl3', V['pluck'] * .62, tr=2, pat=RIFF2); riff(q + 16, 'Bm7', 'pl3', V['pluck'] * .62, pat=RIFF2, n=8); riff(q + 24, 'E7', 'pl2', V['pluck'] * .62, pat=RIFF2, n=8)
    arpg(q, 'Am', 'x.xx.xx.x.xx.xx.', V['arp'] * .9, tr=2)
    s.line(C['lead'], q + 18, 'F#6:2 D6:1 B5:1 F#5:2 G#5:1 B5:1 D6:1 E6:1 D6:1 B5:1 -:2', I['lead'], V['lead'] * .9, vib=False, tag='lead')
    s.put(B(95), C['fx2'], 60, I['rev'], V['rev'])

    for b in list(range(16, 23)) + list(range(64, 79)) + list(range(80, 94)):
        for i, c in enumerate('x..x..x...x.x...' if b % 2 == 0 else 'x..x..x...x.xo.o'):
            if c != '.' and all((B(b) + i + k, C['tom']) not in s.c for k in (0, -1)): s.put(B(b) + i, C['tom'], 60, I['clv'], V['clv'] * (1 if c == 'x' else .6))
    for r0, r1, top in ((B(54), B(56), 7), (B(31), B(32), 5), (B(7), B(8), 4)):
        for r in range(r0, r1):
            c = s.c.get((r, C['snare']))
            if c and c[0]: c[0] = 49 + int(top * (r - r0) / (r1 - r0))
    # 32nd drags on the last hit of the big fills
    for b in (16, 40, 64, 88):
        for r in (B(b) - 1, B(b) - 3):
            c = s.c.get((r, C['snare']))
            if c and c[0]: c[3], c[4] = 0xE, 0x93
    # 32nd hat rolls at phrase ends
    for b in (11, 19, 27, 35, 43, 67, 75, 83, 91):
        c = s.c.get((B(b) + 12, C['shaker']))
        if c: 
            for k in (12, 13, 14): s.put(B(b) + k, C['shaker'], 60, I['shk'], V['shk'] * (.6 + .15 * (k - 12)), 0xE, 0x93)
    # little laser zaps as punctuation
    for b, r, n, p in ((11, 12, 67, 60), (15, 6, 72, 200), (27, 4, 60, 190), (35, 14, 72, 70), (43, 14, 74, 190), (67, 12, 69, 60), (71, 4, 65, 200), (83, 14, 74, 66), (91, 14, 76, 190)):
        if (B(b) + r, C['fx']) not in s.c: s.put(B(b) + r, C['fx'], n, I['zap'], V['zap'], 8, p)

    # ================================================================== echoes
    for r0, r1 in ((B(7), B(56)), (B(64), B(96))):
        s.echo(C['lead'], C['leadL'], r0, r1, 3, .41, I['leL'])
        s.echo(C['lead'], C['leadR'], r0, r1, 6, .29, I['leR'])
    s.echo(C['lead'], C['leadL'], B(56), B(64), 3, .40, I['sq25'])
    s.echo(C['harm'], C['harmE'], B(16), B(48), 4, .42, I['leR']); s.echo(C['harm'], C['harmE'], B(64), B(96), 4, .42, I['leR'])
    s.echo(C['hol'], C['holE'], B(24), B(96), 3, .40, I['leR'])
    s.echo(C['pluck'], C['pluckR'], 0, B(96), 3, .50, I['plR'])
    s.echo(C['pluck'], C['pluckL'], 0, B(96), 5, .34, I['plL'])
    s.echo(C['bell'], C['bellR'], 0, B(56), 6, .45, I['belR'])
    for r in range(s.rows):
        b, k = s.c.get((r, C['bass'])), s.c.get((r, C['kick']))
        if b and k and k[0] and b[0] and b[0] != OFF and b[1] == I['bass'] and b[2] >= 0x10: b[2] = 0x10 + int((b[2] - 0x10) * .74)
        sn = s.c.get((r, C['snare']))
        if k and k[0] and sn and sn[0] and sn[2] >= 0x10 + 36: k[2] = 0x10 + int((k[2] - 0x10) * .72)
    for n in ('leadL', 'leadR', 'harmE', 'low'): s.off(0, C[n])        # nothing hangs over the loop point
    rg = np.random.default_rng(5)
    for r in range(s.rows):
        for n in ('hats', 'shaker', 'ride'):
            c = s.c.get((r, C[n]))
            if c and c[2] >= 0x10 and c[1] in (I['hat'], I['ohat'], I['shk'], I['ride']): c[2] = 0x10 + int(np.clip(round((c[2] - 0x10) * rg.uniform(.90, 1.08)), 1, 64))
    # tempo + clean loop state on the very first row
    s.put(0, C['clap'], fx=0xF, par=6); s.put(0, C['tom'], fx=0xF, par=150)
    return s
