"""Instrument bank."""
from synth import *
def cents(N, cs): return [int(round(N * (2 ** (c / 1200) - 1))) for c in cs]
def cyc(root, sec): return max(8, int(round(f_of(root) * sec / 2)) * 2)

def lead_in(make, sec=.005):
    def mk(r):
        y, a, l, rate = make(r); n = int(sec * rate)
        return np.concatenate([np.zeros(n), y]), a + n if l else 0, l, rate
    return mk

def build():
    I = {}; order = []; seed('start')
    def add(key, inst): I[key] = len(order) + 1; order.append(inst); seed(key)
    # FT2 fades every new note in over 5 ms; a 5 ms lead-in keeps drum transients out of that ramp
    one = lambda name, d, vol=64, pan=128, rate=SR, bits=16, pre=224: Instrument(name, [Sample(np.concatenate([np.zeros(pre), d]), name, rate, 60, vol, pan, bits=bits)])
    # ---- drums
    add('kick', one('kick', kick()))
    add('snare', one('snare', snare()))
    add('clap', one('clap', clap()))
    add('bigsn', one('big room snare', big_snare()))
    add('hat', one('hat closed', hat(0.022, 0.09), pan=172))
    add('ohat', one('hat open', hat(0.115, 0.36, 0.55, 6800), pan=92))
    add('shk', one('shaker', shaker(), pan=44))
    add('ride', one('ride', ride(), pan=212))
    add('crL', one('crash L', crash(), pan=6))
    add('crR', one('crash R', crash(), pan=250))
    add('rev', one('reverse crash', rev_crash(), pre=0))
    r_ = riser(6.4)[:int(6.4 * SR)]
    add('riser', one('riser', norm(fft_shape(r_, lambda f: (f < 10800) * 1.0)[::2]), rate=SR // 2, bits=8, pre=0))
    add('impact', one('impact', impact()))
    add('tom', one('tom', tom()))
    add('zap', one('zap', zap()))
    n = int(.07 * SR); t = np.arange(n) / SR
    add('clv', one('clave', fade(norm((np.sin(2 * np.pi * 2637 * t) + .5 * np.sin(2 * np.pi * 3951 * t)) * np.exp(-t / .011)), 4, 500), pan=66))
    # ---- bass
    rel = 5
    bz = [28, 32, 36, 40, 44, 48, 52]
    def mb(r):
        return bank(r, 6, [(0, 0, 'saw', 1.0, 0), (0, 0.0, 'square', 0.60, 0), (0, 0, 'sine', 0.10, 0)], attack=0.34,
                    tone=lambda f: lp(7000, 1)(f) * hp(48, 1)(f) * peak(800, 2.1, 0.8)(f), fmax=11000, fenv=(4800 * (f_of(r) / 55) ** 0.35, 780 * (f_of(r) / 55) ** 0.35, 0.070, 1.35), drive=2.0,
                    blip=(7, 0.004))
    ss, km = zones(bz, lead_in(mb), 'bass')
    add('bass', Instrument('bass', ss, km, venv=[(0, 64), (6, 58), (24, 50), (28, 0)], vsus=2, fade=4096))
    def ms(r):
        return bank(r, 8, [(0, 0, 'sine', 1.0, 0), (0, 0, 'saw', 0.22, 0)], attack=0.05, tone=lp(320, 1.5), fmax=3000, drive=1.3)
    ss, km = zones([28, 34, 40, 46], ms, 'sub')
    add('sub', Instrument('sub bass', ss, km, venv=[(0, 0), (3, 64), (30, 56), (44, 0)], vsus=2, fade=1500))
    # ---- leads
    lz = [55, 61, 67, 73, 79, 85, 91]
    def lead(tone_, sr=SR):
        def mk(r):
            N = cyc(r, 0.62); d1 = cents(N, [6.5])[0] or 1
            d1 = 1      # constant 1.6 Hz drift on every zone, oscillators start in phase so short notes stay solid
            return bank(r, N, [(0, 0, 'pulse', 1.0, (0.31, 0.12, 1, 0.75)), (d1, -0.04, 'pulse', 0.42, (0.43, 0.06, 1, 0.4))],
                        attack=0.05, tone=tone_, fmax=min(17000, sr * .39), blip=(12, 0.007), sr=sr)
        return mk
    ltone = lambda f: lp(8600, 1)(f) * hp(170, 1)(f) * peak(3100, 1.45, 0.7)(f)
    lenv = [(0, 60), (2, 64), (13, 49), (32, 43), (48, 0)]
    ss, km = zones(lz, lead(ltone), 'lead')
    add('lead', Instrument('pwm lead', ss, km, venv=lenv, vsus=3, fade=1200))
    etone = lambda f: lp(2600, 1.2)(f) * hp(300, 1)(f)
    ss, km = zones(lz, lead(etone, 24000), 'echo', pan=8)
    eenv = [(0, 24), (3, 64), (16, 52), (34, 46), (90, 0)]
    add('leL', Instrument('lead echo L', ss, km, venv=eenv, vsus=3, fade=500))
    ss2 = [Sample(x.data, x.name, 44100, 60, 64, 248, x.loop) for x in ss]
    for a, b in zip(ss, ss2): b.rel, b.fine = a.rel, a.fine
    add('leR', Instrument('lead echo R', ss2, km, venv=eenv, vsus=3, fade=500))
    def hollow(r):
        N = cyc(r, 0.7); d1 = cents(N, [5])[0] or 1
        return bank(r, N, [(0, 0, 'square', 1.0, 0), (1, -0.29, 'pulse', 0.40, (0.40, 0.08, 1, 0.1)), (0, 0, 'sine', 0.35, 0)],
                    attack=0.08, tone=lambda f: lp(2900, 1.2)(f) * hp(110, 1)(f) * peak(1100, 1.3)(f), fmax=11000, blip=(-1.5, 0.018), sr=30000)
    ss, km = zones([50, 56, 62, 68, 74, 80, 86], hollow, 'hollow')
    henv = [(0, 40), (4, 64), (24, 56), (44, 0)]
    add('hol', Instrument('hollow lead', ss, km, venv=henv, vsus=2, fade=900))
    def solo(r):
        N = cyc(r, 0.62); d1 = cents(N, [7])[0] or 1
        return bank(r, N, [(0, 0, 'saw', 1.0, 0), (max(1, d1 // 2), -0.29, 'pulse', 0.70, (0.20, 0.07, 1, 0.2)), (0, -0.25, 'pulse', 0.35, 0.5)],
                    attack=0.05, tone=lambda f: lp(8000, 1.1)(f) * hp(220, 1)(f) * peak(2200, 1.40, 0.9)(f), fmax=17000, blip=(4, 0.005), drive=1.4)
    ss, km = zones(lz, solo, 'solo')
    add('solo', Instrument('solo lead', ss, km, venv=[(0, 62), (2, 64), (10, 54), (26, 50), (38, 0)], vsus=3, fade=1500))
    ss2 = [Sample(x.data, x.name, 44100, 60, 64, 78, x.loop) for x in ss]
    for a, b in zip(ss, ss2): b.rel, b.fine = a.rel, a.fine
    add('harm', Instrument('harmony lead', ss2, km, venv=[(0, 62), (2, 64), (10, 54), (26, 50), (38, 0)], vsus=3, fade=1500))
    # ---- supersaws
    def sup(tone_, sec=0.6, cs=(-17, -11, -5.5, 0, 5, 10.5, 16), g=(0.55, 0.7, 0.85, 1.0, 0.85, 0.7, 0.55)):
        def mk(r):
            N = cyc(r, sec); ds = cents(N, cs)
            # pick start phases whose fundamental + 2nd partial stay strong through the first half second
            tt = np.arange(0, 0.5, 0.01) * f_of(r) / N; best = None
            for _ in range(400):
                ph = rng.random(len(ds)); sc = 0
                for h, w in ((1, 1.0), (2, .5), (3, .3)):
                    e = np.abs(sum(a * np.exp(2j * np.pi * h * (d * tt + p)) for d, a, p in zip(ds, g, ph))); sc += w * (e.mean() + 1.2 * e.min() + .6 * e[:12].mean())
                if best is None or sc > best[0]: best = (sc, ph)
            return bank(r, N, [(d, p, 'saw', a, 0) for d, a, p in zip(ds, g, best[1])], attack=0.004, tone=tone_, fmax=16500)
        return mk
    st = lambda f: lp(7600, 1)(f) * hp(260, 1.5)(f)
    senv = [(0, 56), (3, 64), (20, 54), (36, 0)]
    for k, pan in (('suL', 4), ('suR', 252)):
        ss, km = zones([62, 68, 74, 80, 86], sup(st), 'super', pan=pan)
        add(k, Instrument('super lead ' + k[-1], ss, km, venv=senv, vsus=2, fade=1300))
    ct = lambda f: lp(5200, 1)(f) * hp(280, 1.5)(f)
    ss, km = zones([53, 58, 63, 68], sup(ct, 0.8), 'chord', peak_=0.8)
    add('chord', Instrument('super chords (pump)', ss, km, venv=[(0, 12), (4, 24), (10, 50), (16, 64), (23, 64), (24, 12)], vloop=(0, 5), fade=3000))
    add('stab', Instrument('super stab', ss, km, venv=[(0, 64), (5, 46), (12, 20), (26, 0)], fade=0))
    # ---- pad: slow detune, circular reverb baked into the loop
    pir = reverb_ir(1.3, 0.45, 200, 5000)
    def pad(r):
        N = cyc(r, 1.5); ds = cents(N, (-11, -6, 0, 5, 12))
        y, a, L, rate = bank(r, N, [(d, rng.random(), 'saw', 1, 0) for d in ds], attack=0.0, sr=24000,
                             tone=lambda f: lp(1500, 1.2)(f) * hp(200, 1.5)(f), fmax=7000)
        ir = np.zeros(L); q = pir[::2]
        for i in range(0, len(q), L): ir[:len(q[i:i + L])] += q[i:i + L]
        y = y + 0.8 * np.fft.irfft(np.fft.rfft(y) * np.fft.rfft(ir), L)
        return y, 0, L, rate
    ss, km = zones([53, 59, 65, 71], pad, 'pad')
    add('pad', Instrument('soft pad', ss, km, venv=[(0, 0), (16, 40), (48, 64), (96, 0)], vsus=2, fade=500))
    add('padp', Instrument('soft pad (pump)', ss, km, venv=[(0, 22), (5, 34), (12, 58), (17, 64), (23, 64), (24, 22)], vloop=(0, 5), fade=1500))
    # ---- choir: glottal saws through fixed 'ah' formants
    def form(f):
        g = 0
        for c, bw, a in ((680, 110, 1.0), (1120, 130, .62), (2750, 210, .22), (3400, 260, .13)): g = g + a / np.sqrt(1 + ((f - c) / bw) ** 2)
        return g * lp(4800, 1.5)(f) * hp(200, 1)(f)
    def choir(r):
        N = cyc(r, 1.7); ds = cents(N, (-14, -5, 6, 15))
        P = best_period(r, 26000); L = N * P; rate = f_of(r) * P; t = np.arange(L) / L; y = np.zeros(L)
        for k, d in enumerate(ds):
            vib = .0016 * N / (2 * np.pi * (8 + k)) * np.sin(2 * np.pi * ((8 + k) * t + rng.random())) * 2   # each singer has a slightly different vibrato
            ph = (N + d) * t + vib + rng.random()
            for h in range(1, int(6000 // f_of(r)) + 1): y += form(h * f_of(r)) / h ** .55 * np.sin(2 * np.pi * h * ph)
        ir = np.zeros(L); q = pir[::2]
        for i in range(0, len(q), L): ir[:len(q[i:i + L])] += q[i:i + L]
        y = y + 0.7 * np.fft.irfft(np.fft.rfft(y) * np.fft.rfft(ir), L)
        return y, 0, L, rate
    ss, km = zones([65, 69, 73, 77, 83, 88], choir, 'choir')
    add('choir', Instrument('ah choir', ss, km, venv=[(0, 0), (14, 30), (40, 64), (96, 0)], vsus=2, fade=600))
    # ---- chips
    def chip(r): return bank(r, 4, [(0, 0, 'pulse', 1.0, 0.25)], attack=0.0, tone=lambda f: lp(9000, 1)(f) * hp(350, 1)(f), fmax=17000)
    ss, km = zones([60, 66, 72, 78, 84], lead_in(chip), 'chip', pan=26)
    aenv = [(0, 64), (4, 44), (12, 30), (36, 14), (60, 0)]
    add('arp', Instrument('chip arp L', ss, km, venv=aenv, fade=2500))
    ss, km = zones([60, 66, 72, 78, 84], lead_in(lambda r: bank(r, 4, [(0, 0, 'pulse', 1.0, 0.125)], attack=0.0, tone=lambda f: lp(9000, 1)(f) * hp(350, 1)(f), fmax=17000)), 'chip', pan=230)
    add('arpR', Instrument('chip arp R', ss, km, venv=aenv, fade=2500))
    # ---- the 1985 kit: hard-edged single cycles, 60 Hz stepped envelopes
    def sq(duty):
        def mk(r):
            P = best_period(r, SR); y = np.where(np.arange(P) < round(P * duty), 1.0, -1.0); y -= y.mean()
            return np.round(np.tile(y, 2) * 100) / 127, 0, 2 * P, f_of(r) * P
        return mk
    ss, km = zones([57, 64, 71, 78, 85], sq(.5), 'sq50', peak_=.55, pan=122)
    add('sq50', Instrument('8-bit square', ss, km, venv=[(0, 64), (3, 56), (10, 44), (20, 40), (26, 0)], vsus=3))
    ss, km = zones([57, 64, 71, 78, 85], sq(.25), 'sq25', peak_=.6, pan=176)
    add('sq25', Instrument('8-bit pulse', ss, km, venv=[(0, 64), (3, 56), (10, 44), (20, 40), (26, 0)], vsus=3))
    ss, km = zones([57, 64, 71, 78], sq(.25), 'sq25', peak_=.6, pan=92)
    add('arpS', Instrument('8-bit chords', ss, km, venv=[(0, 64), (6, 48), (36, 36), (60, 20), (90, 0)]))
    def tri(r):
        P = best_period(r, SR); x = np.arange(P) / P
        st = np.floor(x * 32).astype(int); lv = np.where(st < 16, st, 31 - st) / 7.5 - 1
        return np.tile(lv, 2), 0, 2 * P, f_of(r) * P
    ss, km = zones([36, 43, 50, 57], tri, 'tri', peak_=.9)
    add('tri', Instrument('8-bit triangle', ss, km, venv=[(0, 64), (9, 64), (10, 0)]))
    def lfsr(n, hold, short=False):
        r = 1; o = np.zeros(n // hold + 1)
        for i in range(len(o)):
            b = (r ^ (r >> (6 if short else 1))) & 1; r = (r >> 1) | (b << 14); o[i] = 1 if r & 1 else -1
        return np.repeat(o, hold)[:n]
    def stepenv(n, lv): return np.repeat(np.array(lv) / 15.0, 735)[:n]
    lv = [15, 13, 10, 8, 6, 5, 4, 3, 2, 1, 1]
    add('csn', one('8-bit snare', fade(norm(lfsr(735 * 11, 4) * stepenv(735 * 11, lv), .8), 0, 200)))
    lv = [12, 7, 3, 1]
    add('chat', one('8-bit hat', fade(norm(lfsr(735 * 4, 2) * stepenv(735 * 4, lv), .7), 0, 200), pan=140))
    n = 735 * 9; fr = np.repeat(np.array([420, 230, 150, 108, 84, 68, 58, 50, 46.0]), 735)
    ph = np.cumsum(fr) / SR % 1; st = np.floor(ph * 32).astype(int); y = np.where(st < 16, st, 31 - st) / 7.5 - 1
    add('ckick', one('8-bit kick', fade(y * stepenv(n, [15, 15, 15, 14, 13, 11, 8, 5, 2]) * .95, 0, 300)))
    # ---- pluck riff, three brightness stages
    def pl(fs, fe, tau, sr=SR):
        def mk(r):
            N = cyc(r, 0.35); d1 = cents(N, [8])[0] or 1
            k = (f_of(r) / 440) ** 0.3
            return bank(r, N, [(0, 0, 'saw', 1.0, 0), (d1, -0.29, 'pulse', 0.6, 0.25)], attack=0.22, tone=lambda f: hp(260, 1)(f) * lp(11000, 1)(f), fmax=min(16500, sr * .39),
                        fenv=(fs * k, fe * k, tau, 0.95), sr=sr)
        return mk
    penv_ = [(0, 64), (5, 40), (14, 19), (30, 6), (48, 0)]
    for k, p in (('pl1', (1300, 420, 0.05, 26000)), ('pl2', (2800, 600, 0.05)), ('pl3', (6200, 900, 0.055))):
        ss, km = zones([62, 68, 74, 80, 86], lead_in(pl(*p)), 'pluck', pan=74)
        add(k, Instrument('riff pluck ' + k[-1], ss, km, venv=penv_, fade=2500))
    ss, km = zones([62, 68, 74, 80, 86], pl(1500, 500, 0.05, 26000), 'pluck', pan=244)
    add('plR', Instrument('pluck echo R', ss, km, venv=penv_, fade=2500))
    ss2 = [Sample(x.data, x.name, 44100, 60, 64, 14, x.loop) for x in ss]
    for a, b in zip(ss, ss2): b.rel, b.fine = a.rel, a.fine
    add('plL', Instrument('pluck echo L', ss2, km, venv=penv_, fade=2500))
    # ---- bell
    ss, km = zones([67, 74, 81, 88], lead_in(bell), 'bell', pan=110)
    add('bell', Instrument('glass bell', ss, km))
    ss2 = [Sample(fade(fft_shape(x.data, lambda f: lp(2400, 1)(f) * (f < 10500)), 20, 4000)[::2], x.name, 22050, 60, 64, 240) for x in ss]
    for a, b in zip(ss, ss2): b.rel, b.fine = a.rel - 12, a.fine
    add('belR', Instrument('bell echo', ss2, km))
    for line in ('', 'offline activation', 'original keygen tune', 'all sounds synthesised', 'no samples ripped', 'loops forever, like', 'the trial period'):
        order.append(Instrument(line))
    return I, order
