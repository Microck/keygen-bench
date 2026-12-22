"""The composition. 104 bars, 4/4, speed 6. Bars are counted from 0."""
import numpy as np
from xmlib import note, KEYOFF, Module
from score import Song
import instruments as I

TITLE = 'day thirty one'
BPM, SPEED = 140, 6
(KICK, SNARE, HAT, SHK, PERC, PERC2, BASS, STL, STR, PLK, PLKE, PD1, PD2, PD3, PD4,
 LEAD, LEADL, LEADR, LEADE, LEADF, SEC, SECE, FXA, FXB) = range(24)
NCH = 24

INTRO, A, B, C, D, E, C2, C3, T, END = 0, 4, 20, 28, 44, 60, 76, 84, 100, 104


def make(V=None):
    V = dict(I.VOL, **(V or {}))
    bank = I.build(V)
    ix = {b.key: i + 1 for i, b in enumerate(bank)}
    S = Song(END, NCH)
    N = note

    # ------------------------------------------------------------ harmony
    # name: bass, left triad (0xy), right triad (0xy), pad voices, pluck ladder R 3 5 7 9 10
    def ch(b, l, r, p, a):
        return dict(bass=N(b), L=(N(l[0]), l[1]), R=(N(r[0]), r[1]),
                    pad=[N(x) for x in p.split()], arp=[N(x) for x in a.split()])
    H = {
        'Am9':  ch('A1', ('A4', 0x37), ('E4', 0x37), 'E4 G4 C5', 'A4 C5 E5 G5 B5 C6'),
        'Am7':  ch('A1', ('A4', 0x37), ('E4', 0x38), 'E4 G4 C5', 'A4 C5 E5 G5 B5 C6'),
        'F9':   ch('F1', ('A4', 0x37), ('C5', 0x47), 'E4 A4 C5', 'F4 A4 C5 E5 G5 A5'),
        'F':    ch('F1', ('F4', 0x47), ('C5', 0x59), 'F4 A4 C5', 'F4 A4 C5 F5 G5 A5'),
        'G':    ch('G1', ('G4', 0x47), ('D5', 0x59), 'G4 B4 D5', 'G4 B4 D5 G5 A5 B5'),
        'G6':   ch('G1', ('G4', 0x47), ('E4', 0x37), 'D4 G4 B4', 'G4 B4 D5 E5 A5 B5'),
        'Bb9':  ch('A#1', ('D4', 0x37), ('F4', 0x47), 'D4 F4 A4', 'A#4 D5 F5 A5 C6 D6'),
        'E7':   ch('E1', ('E4', 0x47), ('G#4', 0x36), 'D4 G#4 B4', 'E4 G#4 B4 D5 F5 G#5'),
        'E/G#': ch('G#1', ('E4', 0x47), ('G#4', 0x36), 'D4 G#4 B4', 'E4 G#4 B4 D5 E5 G#5'),
        'Dm9':  ch('D2', ('F4', 0x47), ('A4', 0x37), 'F4 A4 C5', 'D4 F4 A4 C5 E5 F5'),
        'Em7':  ch('E1', ('G4', 0x47), ('E4', 0x37), 'D4 G4 B4', 'E4 G4 B4 D5 E5 G5'),
        'C':    ch('C2', ('G4', 0x59), ('E4', 0x38), 'E4 G4 C5', 'C4 E4 G4 B4 D5 E5'),
        'G/B':  ch('B1', ('G4', 0x47), ('D4', 0x59), 'D4 G4 B4', 'G4 B4 D5 E5 A5 B5'),
        'D/F#': ch('F#1', ('A4', 0x59), ('F#4', 0x38), 'D4 F#4 A4', 'D4 F#4 A4 C5 E5 F#5'),
        'D9':   ch('D2', ('F#4', 0x36), ('C4', 0x4A), 'C4 F#4 A4', 'D4 F#4 A4 C5 E5 F#5'),
        'A':    ch('A1', ('A4', 0x47), ('E4', 0x59), 'E4 A4 C#5', 'A4 C#5 E5 G#5 B5 C#6'),
        'A6':   ch('A1', ('A4', 0x47), ('F#4', 0x37), 'E4 F#4 C#5', 'A4 C#5 E5 F#5 B5 C#6'),
        'A/C#': ch('C#2', ('A4', 0x47), ('E4', 0x59), 'E4 A4 C#5', 'A4 C#5 E5 G#5 B5 C#6'),
        'DM9':  ch('D2', ('F#4', 0x37), ('A4', 0x47), 'F#4 A4 C#5', 'D4 F#4 A4 C#5 E5 F#5'),
        'E6':   ch('E1', ('E4', 0x47), ('C#4', 0x37), 'E4 G#4 B4', 'E4 G#4 B4 C#5 F#5 G#5'),
        'C#m7': ch('C#2', ('E4', 0x47), ('G#4', 0x37), 'E4 G#4 B4', 'C#4 E4 G#4 B4 C#5 E5'),
        'F#m9': ch('F#1', ('A4', 0x47), ('C#4', 0x37), 'E4 A4 C#5', 'F#4 A4 C#5 E5 G#5 A5'),
        'Bm9':  ch('B1', ('D4', 0x47), ('F#4', 0x37), 'D4 F#4 A4', 'B3 D4 F#4 A4 C#5 D5'),
        'Esus': ch('E1', ('E4', 0x57), ('D4', 0x59), 'D4 A4 B4', 'E4 A4 B4 D5 F#5 A5'),
        'G7':   ch('G1', ('G4', 0x47), ('B3', 0x36), 'F4 G4 B4', 'G4 B4 D5 F5 A5 B5'),
        'C9':   ch('C2', ('E4', 0x37), ('G4', 0x47), 'E4 G4 B4', 'C4 E4 G4 B4 D5 E5'),
        'Bm7b5': ch('B1', ('D4', 0x37), ('F4', 0x36), 'D4 F4 A4', 'B3 D4 F4 A4 B4 D5'),
        'F#sus': ch('F#1', ('B4', 0x57), ('E4', 0x57), 'E4 F#4 B4', 'F#4 B4 C#5 E5 G#5 B5'),
        'F#7':  ch('F#1', ('F#4', 0x47), ('A#4', 0x36), 'E4 F#4 A#4', 'F#4 A#4 C#5 E5 F#5 A#5'),
    }

    def tr(c, k):
        if not k:
            return c
        return dict(bass=c['bass'] + k, L=(c['L'][0] + k, c['L'][1]), R=(c['R'][0] + k, c['R'][1]),
                    pad=[x + k for x in c['pad']], arp=[x + k for x in c['arp']])

    chords = {}

    def prog(bar, text, k=0):
        for i, t in enumerate(text.split()):
            a = t.split('|')
            chords[bar + i] = (tr(H[a[0]], k), tr(H[a[-1]], k), len(a) > 1)

    chorus = 'F9 G6 Em7 Am7 F9 G6 C|G/B Am7'
    prog(INTRO, 'Am9 F9 Bb9 E7')
    prog(A, 'Am9 Am9 F9 G6 Am9 Am9 Bb9 E7 ' * 2)
    prog(B, 'Dm9 Dm9 Em7 Em7 F9 D/F# G6 E/G#')
    prog(C, chorus + ' F9 G6 Em7 Am7 Dm9 E7 F|G A')
    prog(D, 'DM9 E6 C#m7 F#m9 DM9 E6 A/C# F#m9 Bm9 C#m7 DM9 E6 Bm9 C#m7 DM9 Esus|E7')
    prog(E, 'Am9 D9 Am9 D9 F9 G6 Bb9 E7 Dm9 G7 C9 F9 Bm7b5 E7 Am9 E7')
    prog(C2, 'F9 G6 Em7 Am7 F9 G6 C|G/B F#sus|F#7')
    prog(C3, chorus + ' F9 G6 Em7 Am7 Dm9 E7 F|G A', 2)
    prog(T, 'A', 2)
    prog(T + 1, 'A6 G6|F E7')

    def cat(bar, r):
        c = chords[bar]
        return c[0] if r < 8 or not c[2] else c[1]

    # ------------------------------------------------------------ drums
    kv = V['kick'] / 64
    KV = {'X': 64 * kv, 'y': 54 * kv, 'x': 46 * kv, '-': 30 * kv}
    sv, cv, hv, ov = V['snare'] / 50, V['snclap'] / 54, V['hatc'] / 28, V['hato'] / 23
    SV = {'S': ('snare', 50 * sv), 's': ('snare', 32 * sv), 'g': ('snare', 13 * sv), 'C': ('snclap', 54 * cv),
          'c': ('snclap', 32 * cv), 'R': ('snare', 42 * sv), 'r': ('snare', 26 * sv)}
    HV = {'h': ('hatc', 28 * hv), '-': ('hatc', 13 * hv), 'x': ('hatc', 20 * hv), 'o': ('hato', 23 * ov),
          'O': ('hato', 28 * ov)}
    TOMN = {'1': 'E3', '2': 'A3', '3': 'C4', '4': 'E4', '5': 'A4'}

    def dr(bar, k=None, s=None, h=None, p=None):
        for ln, chn in ((k, KICK), (s, SNARE), (h, HAT), (p, PERC)):
            if not ln:
                continue
            q = ln.replace(' ', '')
            assert len(q) == 16, (bar, ln, len(q))
            for i, c in enumerate(q):
                r = bar * 16 + i
                if c == '.':
                    continue
                if chn == KICK:
                    S.put(r, KICK, N('C4'), ix['kick'], KV[c])
                elif chn == SNARE:
                    key, v = SV[c]
                    S.put(r, SNARE, N('C4'), ix[key], v, (14, 0x93) if c in 'Rr' else None)
                elif chn == HAT:
                    key, v = HV[c]
                    S.put(r, HAT, N('C4'), ix[key], v)
                else:
                    if c in '*+':                       # stereo pair of crashes
                        q_, n_ = (1, 'C4') if c == '*' else (.6, 'D4')
                        S.put(r, PERC, N(n_), ix['crash'], V['crash'] * q_)
                        S.put(r, PERC2, N(n_), ix['crashR'], V['crashR'] * q_)
                    elif c == 'z':
                        S.put(r, PERC, N('C4'), ix['zap'], V['zap'])
                    elif c in TOMN:
                        S.put(r, PERC, N(TOMN[c]), ix['tom'], V['tom'])

    # intro
    dr(0, 'X... .... ..x. ....', None, '.... .... .... ....', '*... .... .... ....')
    dr(1, 'X... .... X... ..x.', None, '..x. ..x. ..x. ..x.')
    dr(2, 'X..x .... ..X. ....', '.... S... .... S..g', 'h.-h .-h- h.-h .-o.', '*... .... .... ....')
    dr(3, 'X..x ..X. ..X. X...', '.... S..s .sS. sRRR', 'h.-h .-h- h... ....', '.... .... .... 4321')

    v1 = ('X..x .... ..X. ....', '.... S... .g.. S...', 'h.-h .-h. h.-h .-o.')
    v2 = ('X... ...X ..X. ..x.', '.... S..g .... S..g', 'h.-h .-h. h.-h -.o-')
    for i in range(16):
        k, s_, h_ = v1 if i % 2 == 0 else v2
        p = '*... .... .... ....' if i in (0, 8) else None
        if i >= 8:
            h_ = 'h-ox h-o- h-ox h-o-' if i % 2 == 0 else 'h-ox h-o- h-ox -ho-'
        if i in (3, 11):
            k, s_, p = 'X... ...X ..X. X...', '.... S..g .g.. S.gs', '.... .... .... ..z.'
        if i == 7:
            k, s_, p = 'X..x ..X. ..X. .X..', '.... S..g .gs. S.sS', '.... .... .... .421'
        if i == 15:
            k, s_, h_, p = 'X..x ..X. X.X. X...', '.... S..s ..s. SsRR', 'h-ox h-o- h... ....', '.... .... 5.4. .321'
        dr(A + i, k, s_, h_, p)

    # pre chorus - half time, then it accelerates
    for i in range(8):
        p = '*... .... .... ....' if i == 0 else None
        if i < 4:
            dr(B + i, 'X... .... ..x. ....' if i % 2 == 0 else 'X... ..x. ..x. ....',
               '.... .... S... ....' if i % 2 == 0 else '.... .... S... ..g.', 'h.x. h.x. h.x. h.x-', p)
        elif i < 6:
            dr(B + i, 'X... ..X. X... ..x.', '.... S... .... S...', 'h-x- h-x- h-x- h-x-', p)
        elif i == 6:
            dr(B + i, 'X... X... X... X...', 's.s. s.s. s.s. s.s.', 'h-x- h-x- h-x- h-x-', p)
        else:
            dr(B + i, 'X... X... X.X. ....', 'ssss ssss SSRR RR..', 'h-h- h-h- .... ....', '.... .... .... ..z.')

    # chorus grooves
    def chorus_drums(b, n, last):
        for i in range(n):
            k = 'X... y... X... y...' if i % 2 == 0 else 'X... y... X..x y.x.'
            s_ = '.... C... .... C...'
            h_ = '--o- --o- --o- --o-' if i % 2 == 0 else '--o- --o- --o- -xo-'
            p = '*... .... .... ....' if i % 8 == 0 else ('+... .... .... ....' if i % 8 == 4 else None)
            if i % 4 == 3:
                s_, p = '.... C..g .... C.ss', '.... .... .... ..z.'
            if i % 8 == 7:
                k, s_, p = 'X... X..x X.X. X...', '.... C..s ..s. CsRR', '.... .... .... 4.21'
            if n == 16 and i == 14:                     # lean into the F - G - A cadence
                k, s_ = 'X... y... X..x y.x.', '.... C..s .s.s CssS'
            if i == n - 1 and last:
                k, s_, h_, p = last
            dr(b + i, k, s_, h_, p)
    chorus_drums(C, 16, ('X... .... .... ....', None, None, '*... .... .... ....'))
    # break down / build
    for i in range(16):
        b = D + i
        if i == 0:
            dr(b, None, None, None, '+... .... .... ....')
        elif i in (2, 3):
            dr(b, None, None, '..-. ..-. ..-. ..-.')
        elif 4 <= i < 8:
            dr(b, 'x... .... ..-. ....', '.... .... c... ....' if i < 7 else '.... .... c... ..c.', '..x. ..x. ..x. ..x-',
               '+... .... .... ....' if i == 4 else None)
        elif 8 <= i < 12:
            dr(b, 'X... X... X... X...', None if i < 10 else '.... c... .... c...', '-.x- -.x- -.x- -.x-',
               '*... .... .... ....' if i == 8 else None)
        elif 12 <= i < 14:
            dr(b, 'X... X... X... X...', 'r.s. s.s. s.s. s.s.' if i == 13 else 's... s... s... s.s.', '-.x- -.x- -.x- -.x-')
        elif i == 14:
            dr(b, 'X... X... X... X...', 'ssss ssss ssss ssss', 'h-h- h-h- h-h- h-h-')
        elif i == 15:
            dr(b, 'X.X. X.X. X... ....', 'SsSs SsSs RRRR ....', None, '.... .... .... ..z.')
    # solo groove
    e1 = ('X..x ..X. ..X. ....', '.... C..g .g.. C...', 'h-ox h-o- h-ox h-o-')
    e2 = ('X..x ...X ..X. ..x.', '.... C..g .... C..g', 'h-ox h-o- h-ox -ho-')
    e3 = ('X..x ..X. .xX. ....', '.... C.gg .g.. C.g.', 'h-oh h-o- hho- h-oh')      # busier under the sixteenth runs
    e4 = ('X..x ..X. .xX. ..x.', '.... C.gg .g.. C.gg', 'h-oh h-o- hho- hhoh')
    for i in range(16):
        k, s_, h_ = (e1, e2, e3, e4)[i % 2 + (2 if i >= 8 else 0)]
        p = '*... .... .... ....' if i in (0, 8) else None
        if i in (3, 11):
            k, s_, p = 'X..x ...X ..X. X...', '.... C..g .g.. C...', '.... .... .... ..31'
        if i == 7:
            k, s_, h_, p = 'X..x ..X. X.X. X...', '.... C..s .ss. CsRR', 'h-ox h-o- h... ....', '.... .... 5.4. 4321'
        if i == 14:
            k, s_ = 'X... X... X... X...', '.... C... .... C.ss'
        if i == 15:
            k, s_, h_, p = 'X... X... X.X. ....', 'ssss ssSs SSRR R...', 'h-h- h-h- .... ....', '.... .... .... 4321'
        dr(E + i, k, s_, h_, p)
    S.put((C + 13) * 16 + 4, KICK, vol=44 * kv)
    chorus_drums(C2, 8, ('X... X... X.X. X.X.', 'ssss Cs ss SSSS RRRR', 'h-h- h-h- .... ....', None))
    chorus_drums(C3, 16, ('X... X... X..x X.x.', '.... C... .... C.ss', '--o- --o- --o- --o-', '*... .... .... ....'))
    dr(T, 'X... X... X... X...', '.... C... .... C...', '--o- --o- --o- --o-', None)
    dr(T + 1, 'X... X... X..x X.x.', '.... C... .... C.ss', '--o- --o- --o- --o-', '+... .... .... ....')
    dr(T + 2, 'X... .... X... ..x.', '.... S... .... S..s', 'h.x. h.x. h.x. h.x.')
    dr(T + 3, 'X..x ..X. ..X. X...', '.... S..s .sS. sRRR', 'h.-h .-h- h... ....', '.... .... .... 4321')

    def cresc(b0, b1, lo):
        a0, a1 = b0 * 16, b1 * 16
        for r in range(a0, a1):
            if S.d[r, SNARE, 2]:
                f = lo + (1 - lo) * (r - a0) / (a1 - a0 - 4)
                S.d[r, SNARE, 2] = 0x10 + int(np.clip(round((S.d[r, SNARE, 2] - 0x10) * min(f * 1.12, 1.12)), 3, 64))
    cresc(B + 6, B + 8, .5)
    cresc(D + 12, D + 16, .35)
    cresc(E + 15, E + 16, .6)
    cresc(C2 + 7, C2 + 8, .6)

    def shaker(bar, v=1.0):
        for r in range(16):
            S.put(bar * 16 + r, SHK, N('A#3'), ix['hatc'], V['hatc'] * v * (.62 if r % 4 == 2 else .38 if r % 2 else .26),
                  (8, 0x38))
    for i in range(16):
        shaker(C3 + i)
    for i in range(8, 15):
        shaker(A + i, .7)
    for i in range(3):
        shaker(T + i)

    # ------------------------------------------------------------ bass
    def step_to(cur, nxt):
        d = nxt - cur
        if d == 0:
            return cur + 10 if cur < N('C2') else cur - 2
        if d > 0:
            return nxt - 1
        return {-4: nxt + 2, -3: nxt + 1, -5: nxt + 1, -6: nxt + 1, -2: nxt + 1, -1: nxt + 12}.get(d, nxt + 1)

    def nb(bar):
        nxt = bar + 1
        return chords[nxt][0]['bass'] if nxt in chords else chords[A][0]['bass']

    bv = V['bass'] / 46

    def bass_funk(bar, alt=False):
        c = chords[bar][0]['bass']
        ap = step_to(c, nb(bar))
        o = c + 12
        r0 = bar * 16
        i = ix['bass']
        if not alt:
            ev = [(0, c, 48), (3, c, 40), (6, o, 44), (8, c, 46), (10, c, 42), (11, o, 44), (14, ap, 44)]
            off = [2, 5, 7, 9, 13]
        else:
            ev = [(0, c, 48), (3, c, 40), (6, o, 44), (7, c, 38), (8, c + 7, 42), (10, c, 46), (11, o, 44),
                  (13, c + 10 if c != N('A#1') else c + 7, 40), (14, ap, 44), (15, ap, 34)]
            off = [2, 5, 9, 12]
        for r, n, v in ev:
            S.put(r0 + r, BASS, n, i, v * bv)
        for r in off:
            S.put(r0 + r, BASS, KEYOFF)

    def bass_gallop(bar, last=True):
        r0 = bar * 16
        i = ix['bass']
        ap = step_to(cat(bar, 15)['bass'], nb(bar))
        for r in range(16):
            c = cat(bar, r)['bass']
            q = r % 4
            if q == 0:
                S.put(r0 + r, BASS, c, i, 38 * bv)
            elif q == 1:
                S.put(r0 + r, BASS, KEYOFF)
            elif q == 2:
                S.put(r0 + r, BASS, c + (7 if r == 10 and bar % 2 else 0), i, 46 * bv)
            else:
                S.put(r0 + r, BASS, c + 12, i, 42 * bv)
        if last:
            S.put(r0 + 14, BASS, ap, i, 46 * bv)
            S.put(r0 + 15, BASS, ap, i, 40 * bv)

    def bass_long(bar, inst, v, pat='x... .... .... ....', octs=0):
        r0 = bar * 16
        v = v * (V['bass'] / 46 if inst == 'bass' else V['growl'] / 42)
        for r, q in enumerate(pat.replace(' ', '')):
            c = cat(bar, r)['bass'] + octs
            if q == 'x':
                S.put(r0 + r, BASS, c, ix[inst], v)
            elif q == 'o':
                S.put(r0 + r, BASS, c + 12, ix[inst], v * .9)
            elif q == 'a':
                ap = step_to(c, nb(bar))
                if D <= bar < E - 1:            # A major here: walk in with scale tones instead of semitones
                    nx = nb(bar)
                    ap = nx + 2 if nx <= N('F1') else next(x for x in (nx - 1, nx - 2) if (x - 1) % 12 in (9, 11, 1, 2, 4, 6, 8))
                S.put(r0 + r, BASS, ap, ix[inst], v * .9)
            elif q == '=':
                S.put(r0 + r, BASS, KEYOFF)

    bass_long(0, 'growl', 42)
    bass_long(1, 'growl', 42, 'x... .... .... x.a.')
    bass_funk(2)
    bass_funk(3, True)
    for i in range(16):
        bass_funk(A + i, alt=(i % 4 == 3))
    for i in range(8):
        bass_long(B + i, 'growl', 44, 'x... .... ..x. o.a.' if i < 6 else ('x.x. x.x. x.x. x.a.' if i == 6 else 'x.x. x.x. x.x. x=..'))
    for i in range(15):
        bass_gallop(C + i)
    bass_long(C + 15, 'growl', 44, 'x... .... .... .=..')
    for i in range(8):
        bass_long(D + i, 'growl', 30, 'x... .... .... ..a.' if i not in (3, 7) else 'x... .... .... x...')
    for i in range(8, 15):
        bass_long(D + i, 'growl', 36, 'x.x. x.x. x.x. x.x.' if i >= 12 else 'x..x ..x. x..x ..a.')
    bass_long(D + 15, 'growl', 40, 'x.x. x.x. x.x. =...')
    for i in range(16):
        if i < 8:
            bass_funk(E + i, alt=(i % 4 == 3))
        elif i < 14:
            bass_funk(E + i, alt=(i % 2 == 1))
        else:
            bass_gallop(E + i, last=(i == 14))
    bass_long(E + 15, 'bass', 46, '.... .... x.x. x=..')
    for i in range(8):
        bass_gallop(C2 + i)
    for i in range(16):
        bass_gallop(C3 + i)
    bass_gallop(T)
    bass_gallop(T + 1)
    bass_funk(T + 2)
    # half-bar change by hand in the turnaround
    for r in range(16):
        S.d[(T + 2) * 16 + r, BASS] = 0
    S.line(T + 2, BASS, ix['bass'], 'G1:48 . = G1:40 . = G2:44 = F1:48 . = F1:40 . = F2:44 F1:40', volmul=bv)
    bass_funk(T + 3, True)

    # ------------------------------------------------------------ chip chords (arpeggio effect)
    def stabs(bar, pat, v=1.0, k=0, fade=False):
        on = False
        for r, q in enumerate(pat.replace(' ', '')):
            c = cat(bar, r)
            row = bar * 16 + r
            for chn, key, side in ((STL, 'stabL', 'L'), (STR, 'stabR', 'R')):
                n, xy = c[side]
                if q in 'xX':
                    S.put(row, chn, n + k, ix[key], V[key] * v * (1 if q == 'X' else .72), (0, xy))
                elif q == '=':
                    S.put(row, chn, KEYOFF)
                elif q == '-' or q == '.':
                    if on:
                        S.put(row, chn, fx=(0, xy))
                        if fade:
                            S.d[row, chn, 2] = 0x61
            on = (q in 'xX') or (on and q != '=')

    def swell(bar, v0, v1, k=0):
        for r in range(16):
            row = bar * 16 + r
            v = v0 + (v1 - v0) * r / 15
            if r % 4 == 2:
                v *= .55                      # light gate so it breathes with the hats
            for chn, key, side in ((STL, 'stabL', 'L'), (STR, 'stabR', 'R')):
                n, xy = cat(bar, r)[side]
                S.put(row, chn, n + k if r == 0 else 0, ix[key] if r == 0 else 0, V[key] * v, (0, xy))
    TRES, TRESF = 'X.=x .=X= X.=x .=X=', 'X.=x .=X= X=xX =X=x'      # 3-3-2, and its busier fourth bar
    for i in (0, 1):
        swell(i, .3 + .35 * i, .65 + .35 * i)
        for chn in (STL, STR):
            S.put(2 * 16, chn, KEYOFF)
    for i in (2, 3):
        stabs(i, '..x= ..x= ..x= ..x=' if i == 2 else '..x= ..x= ..x= ....')
    for i in range(16):
        stabs(A + i, '..X= ..X= ..X= .X=.' if i % 4 != 3 else '..X= ..X= .x=X =.X=', .95)
    for i in range(4):
        swell(B + 4 + i, .25 + .15 * i, .4 + .2 * i, 0)
    for chn in (STL, STR):
        r = (B + 7) * 16 + 14
        S.d[r:r + 2, chn] = 0
        S.put(r, chn, KEYOFF)
    for i in range(15):
        stabs(C + i, TRES if i % 4 != 3 else TRESF)
    stabs(C + 15, 'X... .... .... .=..', .95, fade=True)
    for i in range(14):
        stabs(E + i, '..X= .x=. ..X= .X=.' if i % 2 == 0 else '..X= .x=. x=X= .X=.')
    stabs(E + 14, 'X.=x .=X= X.=x .=X=')
    stabs(E + 15, 'x=x= x=x= X=X= ....')
    for i in range(8):
        stabs(C2 + i, TRES if i % 4 != 3 else TRESF)
    for i in range(16):
        stabs(C3 + i, TRES if i % 4 != 3 else TRESF)
    for i in range(3):
        stabs(T + i, 'X.=x .=X= X.=x .=X=' if i < 2 else 'X.=. .... X.=. ....')
    stabs(T + 3, '..x= ..x= ..x= ....')

    # ------------------------------------------------------------ plucked sixteenths
    P6 = [0, 2, 4, 5, 4, 2] * 3
    PUP = [0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3, 4, 5, 4, 3]
    P3 = [5, 3, 1, 4, 2, 0] * 3
    P35 = [5, 4, 2, 5, 4, 2, 5, 4, 2, 5, 4, 2, 5, 4, 5, 4]
    P8 = [0, 0, 2, 2, 4, 4, 5, 5, 4, 4, 2, 2, 3, 3, 1, 1]
    EIGHTS = 'x.x.x.x.x.x.x.x.'

    def plucks(bar, idx, key='pluck', v=1.0, mask='x' * 16, octv=0, ramp=None):
        for r in range(16):
            if mask[r] == '.':
                continue
            c = cat(bar, r)
            acc = 1.0 if (r == 0 or idx[r] == max(idx) or mask[r] == 'X') else .7
            vv = V[key] * v * acc
            if ramp:
                vv *= ramp[0] + (ramp[1] - ramp[0]) * r / 16
            S.put(bar * 16 + r, PLK, c['arp'][idx[r]] + octv, ix[key], vv)

    plucks(0, P6, 'pluckD', 1.45)
    plucks(1, P6, 'pluckM', 1.35)
    plucks(2, P6, 'pluck', 1.1)
    plucks(3, P6, 'pluck', 1.1, 'xxxxxxxx........')
    for i in range(16):
        if i < 8:       # first verse: a pulse under the riff, sixteenths only where the lead holds a note
            plucks(A + i, P6, 'pluckM', .74, 'x..x..x..x..x.x.' if i % 2 == 0 else 'x..x..x.xxxxxxxx')
        else:
            plucks(A + i, P6, 'pluckM', .8)
    for i in range(8):
        plucks(B + i, P8 if i < 4 else PUP, 'pluck', .66 + .04 * i, EIGHTS if i < 4 else 'x' * 16)
    for i in range(15):
        plucks(C + i, P35, 'pluck', .72)
    plucks(C + 15, PUP, 'pluck', .9)
    for i in range(8):
        plucks(D + i, P8 if i < 4 else P6, 'pluckM', .95 if i < 4 else .8, EIGHTS if i < 4 else 'x' * 16)
    for i in range(8, 16):
        plucks(D + i, PUP if i < 12 else P35, 'pluckM' if i < 10 else 'pluck', .72 + .04 * (i - 8), octv=0 if i < 12 else 12)
    for i in range(8, 14):
        plucks(E + i, P8, 'pluckM', .7, EIGHTS)
    for i in range(8):
        plucks(C2 + i, P35, 'pluck', .72)
    for i in range(16):
        plucks(C3 + i, P35 if i % 4 != 3 else PUP, 'pluck', .76 if i < 8 else .62, octv=0 if i < 8 else 12)
    for i in range(3):
        plucks(T + i, PUP, 'pluck', .76)
    plucks(T + 3, P6, 'pluck', 1.1, 'xxxxxxxx........')
    S.echo(PLK, PLKE, 0, END, 3, {ix[k]: (ix['pluckE'], V[k], V['pluckE']) for k in ('pluck', 'pluckM', 'pluckD')}, wrap=A * 16)
    # in the open sections the plucks drift slowly across the field, their echo mirrors them
    for b0, b1 in ((0, 2), (D, D + 12)):
        for r in range(b0 * 16, b1 * 16):
            p = int(round(128 + 104 * np.sin(2 * np.pi * r / 48 - 1.2)))
            if S.d[r, PLK, 1]:
                S.d[r, PLK, 3:] = 8, p
            if S.d[r, PLKE, 1]:
                S.d[r, PLKE, 3:] = 8, 255 - p

    # ------------------------------------------------------------ pads
    PADS, PKEY = (PD1, PD2, PD3, PD4), ('padL', 'padC', 'padR', 'padC')
    PVOL = {PD1: 1, PD2: 1, PD3: 1, PD4: 1.15}

    def pads(bar, n, v=1.0, pump=False):
        for b in range(bar, bar + n):
            for half in (0, 8):
                c = cat(b, half)
                if half == 8 and not chords[b][2]:
                    continue
                root = c['bass'] + 24
                if root > N('D#4'):
                    root -= 12
                for chn, key, nn in zip(PADS, PKEY, c['pad'] + [root]):
                    S.put(b * 16 + half, chn, nn, ix[key], V[key] * v * PVOL[chn])
            if pump:
                for r in range(16):
                    row = b * 16 + r
                    if S.d[row, KICK, 0] and S.d[row, KICK, 2] >= 0x10 + 40:
                        for chn, key in zip(PADS, PKEY):
                            full = V[key] * v * PVOL[chn]
                            lo = full * .3
                            sl = max(1, int(np.ceil((full - lo) / 10)))
                            S.put(row, chn, vol=lo, fx=(10, sl << 4))
                            if r + 1 < 16:
                                S.put(row + 1, chn, fx=(10, sl << 4))
                            if r + 2 < 16 and not S.d[row + 2, KICK, 0]:
                                S.put(row + 2, chn, vol=full)

    def padoff(bar, r=0):
        for chn in PADS:
            S.put(bar * 16 + r, chn, KEYOFF)
    pads(A + 8, 8, .62)
    pads(B, 8, .95)
    padoff(B + 7, 14)
    pads(C, 15, 1.05, pump=True)
    pads(C + 15, 1, 1.05)
    pads(D, 8, 1.15)
    pads(D + 8, 8, 1.1, pump=True)
    padoff(D + 15, 12)
    pads(E + 8, 6, .7)
    pads(E + 14, 1, .8, pump=True)
    padoff(E + 15)
    pads(C2, 8, 1.05, pump=True)
    pads(C3, 16, 1.1, pump=True)
    pads(T, 3, 1.05, pump=True)
    padoff(T + 3)

    # ------------------------------------------------------------ melody
    run = 'E6:36 . D6:30 B5:28 C6:32 B5:28 G#5:30 E5:28 F5:34 E5:30 D5:32 B4:30 C5:34 B4:32 G#4:36 B4:36'
    vm, hm, sm = V['verse'] / 38, V['hero'] / 40, V['soft'] / 40
    S.line(3, LEAD, ix['verse'], run, volmul=vm)

    a = {
        1: 'A4 . A4:32 . = C5 . = D5 . = C5:34 . A4 . =',
        2: '. . E5/ . = D5:34 . C5 . = D5 . . ~ ~ =',
        3: 'C5 . C5:32 . = D5 . D#5:28{ED2} E5 . = C5:34 . A4 . =',
        4: '. . D5 . = C5:34 . B4 . = G4 . . ~ ~ =',
        6: '. . G5/ . = E5:34 . D5 . = E5/ . . ~ ~ ~',
        7: 'F5 . F5:32 . = D5 . E5:28{ED2} F5 . = D5:34 . A4 . =',
        8: 'G#4 . = B4 . = D5 . = E5 . G#5 . = B5 .',
        10: '. . E5 . = D5:34 . C5 . = D5 . = E5 . G5',
        11: 'A5/ . . ~ = G5 . = E5 . = C5:34 . D5 . =',
        12: '. . E5/ . = D5:34 . B4 . = D5 . . ~ ~ =',
        14: '. . G5/ . = A5 . G5:34 . = E5 . . ~ ~ ~',
        15: 'F5 . . ~ D5 . . = F5 . . A5 . . F5 .',
        16: 'E5 . . . ~ ~ ~ = . . B4 . D5 . E5 .',
    }
    a[9] = a[1]
    a[5] = a[13] = 'A4 . A4:32 . = C5 . = D5 . D#5:32 . D5:34 C5:32 A4 .'      # same riff, bluer
    for i in range(1, 17):
        S.line(A + i - 1, LEAD, ix['verse'], a[i], volmul=vm, dyn=38)
        if i > 8:                       # second time the riff is doubled an octave down
            S.line(A + i - 1, LEADL, ix['soft'], a[i], volmul=.55 * sm, dyn=38, tr=-12)
    S.put(B * 16, LEADL, KEYOFF)

    pre = [
        'F5 . . . ~ ~ E5 . F5 . . ~ A5 . . ~',
        'E5 . . . ~ ~ ~ ~ ~ ~ ~ . = . D5 E5',
        'G5 . . . ~ ~ F5 . G5 . . ~ B5 . . ~',
        'D5 . . . ~ ~ ~ ~ ~ ~ ~ . = . E5 G5',
        'A5 . . . ~ ~ G5 . A5 . . ~ C6 . . ~',
        'A5 . . . ~ ~ F#5 . A5 . . ~ D6 . . ~',
        'B5 . . . ~ ~ A5 . B5 . . ~ D6 . . ~',
        'E6 . . . ~ ~ D6 . B5 . D6 . G#5 . B5 .',
    ]
    for i, t in enumerate(pre):
        S.line(B + i, LEAD, ix['soft'] if i < 4 else ix['hero'], t, vol=None if i < 4 else 32 + i, volmul=hm if i >= 4 else sm, dyn=40)

    c = {
        1: 'C6 . . = A5 . . C6 . . D6 . . E6 . .',
        2: 'D6 . . ~ ~ ~ B5 . G5 . . ~ B5 . . ~',
        3: 'B5 . . = G5 . . B5 . . C6 . . D6 . .',
        4: 'C6 . . ~ ~ ~ A5 . E5 . . ~ ~ ~ G5 A5',
        6: 'G6/ . . ~ ~ ~ E6 . D6 . . ~ B5 . D6 .',
        7: 'E6 . . ~ C6 . G5 . D6 . . ~ B5 . G5 .',
        8: 'A5 . . . ~ ~ ~ ~ .{037} .{037} .{037}!61 .{037}!61 .{037}!61 .{037}!61 .{037}!61 =',
        9: 'C6 . B5 C6 A5 . . C6 . . D6 . . E6 . .',
        10: 'D6 . . ~ ~ E6 D6 B5 G5 . . ~ B5 . C6 D6',
        11: 'B5 . A5 B5 G5 . . B5 . . C6 . . D6 . .',
        12: 'C6 . . ~ ~ ~ A5 . E6 . . ~ ~ ~ D6 E6',
        13: 'F6/ . . = D6 . . F6 . . E6 . . D6 . .',
        14: 'E6 . . = B5 . D#6:30{ED3} E6 . . D6 . . B5 . .',
        15: 'C6 . . ~ A5 . C6 . D6 . . ~ B5 . D6 .',
        16: 'E6/ . . . ~ ~ ~ ~ .{059} .{059} .{059}!61 .{059}!61 .{059}!61 .{059}!61 .{059}!61 =',
    }
    c[5] = 'C6 . . = A5 . . C6 . . D6 . D#6:30{ED3} E6 . .'
    for i in range(1, 17):
        S.line(C + i - 1, LEAD, ix['hero'], c[i], volmul=hm, dyn=40)

    # breakdown - new lyrical line, bell answers
    dl = [
        '. . . . C#6 . . . ~ ~ B5>0C . A5 . . ~',
        'B5 . . . . ~ ~ ~ ~ ~ G#5 . E5 . . ~',
        '. . . . B5 . . . ~ ~ A5>0C . G#5 . . ~',
        'A5 . . . . ~ ~ ~ ~ ~ E5 . C#5 . . ~',
        '. . . . C#6 . . . ~ ~ D6>08 . E6 . . ~',
        'F#6>08 . . . ~ ~ E6 . D6 . . ~ B5 . . ~',
        'C#6 . . . . ~ ~ ~ ~ ~ B5 . A5 . . ~',
        'A5 . . . . ~ ~ ~ ~ ~ ~ ~ = . . .',
    ]
    for i, t in enumerate(dl):
        S.line(D + i, LEAD, ix['soft'], t, volmul=sm, dyn=40)
    # second half of the breakdown becomes a duet (the wide-lead channels are free here)
    for i, t in enumerate((
            '. . . . A5{850} . . . ~ ~ B5{850} . C#6{850} . . ~',
            'D6{850} . . . ~ ~ C#6{850} . B5{850} . . ~ G#5{850} . . ~',
            'A5{850} . . . . ~ ~ ~ ~ ~ G#5{850} . E5{850} . . ~',
            'F#5{850} . . . . ~ ~ ~ ~ ~ ~ ~ = . . .')):
        S.line(D + 4 + i, LEADL, ix['soft'], t, vol=26, volmul=sm)
    bl = [
        '. . . . . . . . . . . . . . . .',
        '. . . . . . . . . . . . E6 . B5 .',
        '. . . . . . . . . . . . . . . .',
        '. . . . . . . . . . . . C#6 . E6 .',
        'A5 . . . . . . . . . . . . . . .',
        '. . . . . . . . . . . . E6 . F#6 .',
        'A6 . . . . . . . . . . . . . . .',
        '. . . . C#6 . . E6 . . A6 . . G#6 . .',
        'F#6 . . D6 . . A5 . . B5 . . C#6 . . .',
        'E6 . . C#6 . . G#5 . . B5 . . C#6 . . .',
        'F#6 . . E6 . . A5 . . C#6 . . E6 . . .',
        'G#6 . . E6 . . B5 . . C#6 . . E6 . . .',
        'F#6 . . D6 . . A5 . . B5 . . C#6 . . .',
        'E6 . . C#6 . . G#5 . . B5 . . E6 . . .',
        'F#6 . . E6 . . A5 . . C#6 . . F#6 . A6 .',
        'A6 . . F#6 . . E6 . G#6 . . . . . . .',
    ]
    for i, t in enumerate(bl):
        S.line(D + i, SEC, ix['bell'], t)
    S.put(E * 16, SEC, KEYOFF)
    S.line(0, SEC, ix['bell'], 'C6 . . . A5 . . C6 . . D6 . . E6 . .', vol=1.4 * V['bell'])
    S.line(1, SEC, ix['bell'], '. . . . . . C6 . A5 . . . G5 . . .', vol=1.4 * V['bell'])
    # high counter line under the second verse, bell answers inside the first chorus
    cm = [
        'E6 . . . . . ~ ~ ~ ~ ~ ~ ~ ~ ~ ~',
        'D6 . . . . ~ ~ ~ C6 . . . ~ ~ ~ ~',
        'C6 . . . . . ~ ~ ~ ~ ~ ~ ~ ~ ~ ~',
        'B5 . . . . . ~ ~ ~ ~ ~ ~ D6 . . .',
        'C6 . . . . . ~ ~ ~ ~ ~ ~ ~ ~ ~ ~',
        'E6 . . . . ~ ~ ~ D6 . . . ~ ~ ~ ~',
        'D6 . . . . . ~ ~ ~ ~ ~ ~ F6 . . .',
        'E6 . . . . . ~ ~ D6 . . . B5 . . =',
    ]
    for i, t in enumerate(cm):
        S.line(A + 8 + i, SEC, ix['soft'], t, vol=17, volmul=sm)
    S.line(B + 1, SEC, ix['bell'], '. . . . A5 . C6 . E6 . . . . . . .')      # bell fills the held notes
    S.line(B + 3, SEC, ix['bell'], '. . . . B5 . D6 . G6 . . . . . . .')
    S.line(C + 3, SEC, ix['bell'], '. . . . . . . . . E6 C6 A5 E6 . . .')
    S.line(C + 7, SEC, ix['bell'], '. . . . E6 . C6 . E6 . A6 . G6 . E6 .')

    # a slow rising line pushes through the build, then everything stops for a beat
    for i, t in enumerate(('F#5', 'G#5', 'A5', 'B5')):
        S.line(D + 12 + i, LEAD, ix['hero'], t + ' . . . ~ ~ ~ ~ ~ ~ ~ ~ ' + ('~ ~ ~ ~' if i < 3 else '= . . .'),
               vol=(15, 19, 24, 30)[i], volmul=hm)

    solo = [
        'E5/ . . G5>14 . . A5 . . . ~ ~ ~ . G5 A5>10',
        'C6 . A5 . . F#5 . . E5 . . F#5 . A5 . .',
        'E5/ . . G5>14 . . A5 . . C6 . . D6 . D#6>0A .',
        'E6>0C . . ~ ~ ~ D6 . C6 . A5 . F#5 . A5 .',
        'G5 A5 C6 E6 . . D6>10 . C6 . . A5 . . C6>14 .',
        'B5 . . D6>14 . . G6/ . . . ~ ~ ~ . E6 D6>10',
        'F6/ . . D6 . . A5 . . D6 . . F6>14 . A6 .',
        'G#6>0C . . ~ ~ ~ E6 . D6 . B5 . G#5 . E5 .',
        'D5 F5 A5 D6 F6 E6 D6 C6 D6 . A5 . F5 . A5 .',
        'B4 D5 G5 B5 D6 C6 B5 A5 B5 . G5 . D5 . G5 .',
        'E6 D6 C6 B5 C6 G5 E5 G5 C6 . E6 . G6 . E6 .',
        'A6 G6 F6 E6 F6 C6 A5 C6 E6 . . ~ C6 . A5 .',
        'B5 A5 F5 D5 B4 D5 F5 A5 B5 . D6 . F6 . A6 .',
        'G#6 F6 E6 D6 B5 G#5 F5 E5 D6 B5 G#5 E5 F5 G#5 B5 D6',
        'C6 . . . E6 . . . A5{037} .{037} .{037} .{037} .{037}!61 .{037}!61 .{037}!61 .{037}!61',
        'G#5{036} .{036} .{036} .{036} .{036} .{036} .{036} = B5 . D6 . E6 . B5 .',
    ]
    # two players: the pulse lead answers the saw in bars 3-4 and 11-12, then they finish together
    for i, t in enumerate(solo):
        who = 'verse' if i in (2, 3, 10, 11) else 'solo'
        S.line(E + i, LEAD, ix[who], t, volmul=V[who] / 40 * (.92 if who == 'verse' else 1), dyn=40)
    duet = [
        'A5 F5 D5 B4 A4 B4 D5 F5 A5 . B5 . D6 . F6 .',
        'F6 D6 B5 B5 G#5 F5 D5 B4 B5 G#5 F5 B4 D5 F5 G#5 B5',
        'A5 . . . C6 . . . E5{058} .{058} .{058} .{058} .{058}!61 .{058}!61 .{058}!61 .{058}!61',
        'E5{047} .{047} .{047} .{047} .{047} .{047} .{047} = G#5 . B5 . D6 . G#5 .',
    ]
    for i, t in enumerate(duet):
        S.line(E + 12 + i, LEADL, ix['verse'], t, volmul=V['verse'] / 40 * .62, dyn=40)

    # chorus 2 (A minor) and the lift to B minor
    cc = dict(c)
    cc[8] = 'C#6 . . ~ ~ ~ B5 . A#5 . . ~ C#6 . E6 .'
    for i in range(1, 9):
        S.line(C2 + i - 1, LEAD, ix['hero'], cc[i], volmul=hm, dyn=40)
    for i in range(1, 9):
        S.line(C3 + i - 1, LEAD, ix['hero'], c[i], tr=2, volmul=hm, dyn=40)
    # last time round the lead climbs above the tune, which moves into the second voice
    top = [
        'E6 . D6 E6 C6 . . E6 . . F6 . . G6 . .',
        'G6/ . . ~ ~ ~ D6 . B5 . . ~ D6 . E6 G6',
        'D6 . C6 D6 B5 . . D6 . . E6 . . G6 . .',
        'E6 . . ~ ~ ~ C6 . A5 . . ~ C6 . E6 G6',
        'A6/ . . = F6 . . A6 . . G6 . . F6 . .',
        'G#6 . . = E6 . . G#6 . . F6 . . D6 . .',
        'F6 . . ~ C6 . F6 . G6 . . ~ D6 . G6 .',
        'A6/ . . . ~ ~ ~ ~ .{047} .{047} .{047}!61 .{047}!61 .{047}!61 .{047}!61 .{047}!61 =',
    ]
    low = [c[1], c[2], c[3], 'C6 . . ~ ~ ~ A5 . E5 . . ~ A5 . C6 D6', c[13], c[14], c[15],
           'E6/ . . . ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ . =']
    for i in range(8):
        S.line(C3 + 8 + i, LEAD, ix['hero'], top[i], tr=2, volmul=hm, dyn=38)
        S.line(C3 + 8 + i, SEC, ix['hero'], low[i], tr=2, volmul=hm, dyn=30)

    h = {
        1: 'A5 . . = E5 . . A5 . . B5 . . C6 . .',
        2: 'B5 . . ~ ~ ~ G5 . D5 . . ~ G5 . . ~',
        3: 'G5 . . = E5 . . G5 . . A5 . . B5 . .',
        4: 'A5 . . ~ ~ ~ E5 . C5 . . ~ ~ ~ E5 F5',
        6: 'D6 . . ~ ~ ~ B5 . A5 . . ~ G5 . B5 .',
        7: 'C6 . . ~ G5 . E5 . B5 . . ~ G5 . D5 .',
        8: 'E5 . . . ~ ~ ~ ~ ~ ~ ~ ~ = . . .',
        9: 'A5 . G5 A5 E5 . . A5 . . B5 . . C6 . .',
        10: 'B5 . . ~ ~ C6 B5 G5 D5 . . ~ G5 . A5 B5',
        11: 'G5 . F5 G5 E5 . . G5 . . A5 . . B5 . .',
        12: 'A5 . . ~ ~ ~ E5 . C6 . . ~ ~ ~ B5 C6',
        13: 'D6 . . = A5 . . D6 . . C6 . . A5 . .',
        14: 'B5 . . = G#5 . . B5 . . B5 . . G#5 . .',
        15: 'A5 . . ~ F5 . A5 . B5 . . ~ G5 . B5 .',
        16: 'C#6 . . . ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~',
    }
    h[5] = h[1]
    for i in range(9, 17):
        S.line(C + i - 1, SEC, ix['soft'], h[i], vol=24, volmul=sm)
    S.put((C + 15) * 16 + 15, SEC, KEYOFF)
    hh = dict(h)
    hh[8] = 'F#5 . . ~ ~ ~ E5 . C#5 . . ~ F#5 . A#5 .'
    for i in range(1, 9):
        S.line(C2 + i - 1, SEC, ix['soft'], hh[i], vol=26, volmul=sm)
    for i in range(1, 9):
        S.line(C3 + i - 1, SEC, ix['soft'], h[i], vol=28, tr=2, volmul=sm)

    # turnaround: B  A6  G|F  E7
    S.line(T, LEAD, ix['hero'], '= . . . F#5 . B5 . D#6 . . ~ F#6 . D#6 .', volmul=hm, dyn=40)
    S.line(T + 1, LEAD, ix['hero'], 'E6 . . ~ C#6 . A5 . E5 . . ~ A5 . C#6 .', volmul=hm, dyn=40)
    S.line(T + 2, LEAD, ix['hero'], 'D6 . . ~ B5 . G5 . C6 . . ~ A5 . F5 .', volmul=hm, dyn=40)
    S.line(T + 3, LEAD, ix['verse'], run, volmul=vm)
    S.line(T, SEC, ix['soft'], '= . . . D#5 . F#5 . B5 . . ~ D#6 . B5 .', vol=26, volmul=sm)
    S.line(T + 1, SEC, ix['soft'], 'C#6 . . ~ A5 . E5 . C#5 . . ~ E5 . A5 .', vol=26, volmul=sm)
    S.line(T + 2, SEC, ix['soft'], 'B5 . . ~ G5 . D5 . A5 . . ~ F5 . C5 =', vol=26, volmul=sm)

    em = {ix[k]: (ix[k + 'E'], V[k], V[k + 'E']) for k in ('verse', 'hero', 'solo', 'soft', 'bell')}
    S.echo(LEAD, LEADE, 0, END, 3, em, wrap=A * 16)
    S.echo(LEAD, LEADF, 0, END, 6, em, .62, wrap=A * 16, pan=0x28)
    S.echo(SEC, SECE, 0, END, 6, em, wrap=A * 16)
    # the hero lead gets two extra detuned voices left and right, only where it has to be big
    wide = [(C, C + 16, .8), (C2, C2 + 8, .9), (C3, C3 + 16, 1.0), (T, T + 3, 1.0)]
    for b0, b1, g in wide:
        for r in range(b0 * 16, b1 * 16):
            q = S.d[r, LEAD]
            if q[1] and q[1] != ix['hero']:
                continue
            for chn, key in ((LEADL, 'heroL'), (LEADR, 'heroR')):
                e = S.d[r, chn]
                e[:] = q
                if q[1]:
                    e[1] = ix[key]
                    e[2] = 0x10 + int(round(V[key] * g * (q[2] - 0x10) / V['hero']))
        for chn in (LEADL, LEADR):
            if b1 * 16 < len(S.d) and not S.d[b1 * 16, LEADL + (chn - LEADL), 0]:
                S.put(b1 * 16, chn, KEYOFF)

    # ------------------------------------------------------------ fx
    def riser(bar, n, v0=2, v1=34, semis=20):
        rows = n * 16
        p = max(1, round(semis * 16 / (rows * 5)))
        for r in range(rows):
            S.put(bar * 16 + r, FXA, N('C3') if r == 0 else 0, ix['noise'] if r == 0 else 0,
                  v0 + (v1 - v0) * (r / rows) ** 1.5, (1, p))
        end = (bar + n) * 16
        if end < len(S.d):
            S.put(end, FXA, KEYOFF)

    def faller(bar, n=1, v0=26):
        rows = n * 16
        for r in range(rows):
            if S.d[bar * 16 + r, FXA, 0]:
                S.d[bar * 16 + r, FXA] = 0
            S.put(bar * 16 + r, FXA, N('C5') if r == 0 else 0, ix['noise'] if r == 0 else 0,
                  v0 * (1 - r / rows) ** 1.5, (2, 5))
        S.put((bar + n) * 16, FXA, KEYOFF)

    def sub(bar):
        S.put(bar * 16, FXB, N('C4'), ix['sub'], V['sub'])

    def rev(bar):      # reverse crash that lands on the first beat of `bar`
        S.put(bar * 16 - 11, FXB, N('C4'), ix['rev'], V['rev'])
    sub(0)
    faller(0)
    riser(2, 2, 1, 24)
    rev(A)
    rev(A + 8)
    rev(B)
    riser(B + 6, 2)
    sub(C)
    faller(C)
    rev(C + 8)
    sub(C + 15)
    sub(D)
    faller(D)
    rev(D + 8)
    riser(D + 12, 4, 1, 40, 26)
    sub(E)
    faller(E)
    rev(E + 8)
    riser(E + 14, 2)
    sub(C2)
    faller(C2)
    riser(C2 + 6, 2)
    sub(C3)
    faller(C3)
    rev(C3 + 8)
    rev(T)
    riser(T + 2, 2, 1, 24)
    rev(END)
    S.d[A * 16, FXA] = [KEYOFF, 0, 0, 0, 0]

    # ------------------------------------------------------------ groove
    # The funk parts swing: rows alternate 7 and 5 ticks (58 %).  Everything else runs straight on 6.
    swung = set(range(INTRO, B)) | set(range(E, E + 8)) | {T + 2, T + 3}
    for bar in range(END):
        for r in range(16):
            if bar in swung:
                S.put(bar * 16 + r, KICK, fx=(15, 5 if r % 2 else 7))
                e = S.d[bar * 16 + r, SNARE]
                if e[3] == 14 and e[4] == 0x93 and r % 2 == 0:
                    e[4] = 0x94             # two even hits on the long rows of a roll
            elif r == 0 and (bar % 4 == 0 or bar - 1 in swung):
                S.put(bar * 16, KICK, fx=(15, 6))

    # ------------------------------------------------------------ module
    # drop key zones that no note ever triggers; neighbours take over their part of the keyboard
    for i, ins in enumerate(bank, 1):
        if len(ins.samples) < 2:
            continue
        hit = (S.d[:, :, 1] == i) & (S.d[:, :, 0] > 0) & (S.d[:, :, 0] < KEYOFF)
        used = sorted({ins.keymap[n - 1] for n in S.d[:, :, 0][hit]})
        if not used:
            continue
        near = {z: min(range(len(used)), key=lambda j: abs(used[j] - z)) for z in range(len(ins.samples))}
        ins.keymap = [near[z] for z in ins.keymap]
        ins.samples = [ins.samples[z] for z in used]
    M = Module(TITLE, NCH, SPEED, BPM)
    M.instruments = bank
    M.patterns, M.order = S.patterns()
    M.restart = A // 4
    return M, S, ix


if __name__ == '__main__':
    import sys
    m, s, ix = make()
    out = sys.argv[1] if len(sys.argv) > 1 else 'tune.xm'
    m.save(out)
    print('saved', out, 'patterns', len(m.patterns), 'order', m.order, 'restart', m.restart)
