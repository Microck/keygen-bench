"""Instrument bank. Order here = instrument number in the module."""
from functools import partial
import numpy as np
import synth as s
from xmlib import Sample, Instrument, note

Z_L = [('B4', 64, 31), ('F#5', 64, 29), ('B5', 64, 22), ('F#6', 32, 15), ('B7', 32, 10)]
Z_E = [('B4', 64, 30), ('B5', 64, 20), ('B7', 32, 10)]
Z_D = [('B4', 32, 15), ('B5', 32, 15), ('B7', 16, 7)]          # the dull echo twins need less resolution
Z_P = [('A4', 64, 31), ('B7', 64, 24)]
Z_C = [('B4', 128, 44), ('B5', 64, 24), ('B7', 32, 12)]
Z_K = [('B4', 64, 31), ('B5', 32, 15), ('B6', 16, 7), ('B7', 16, 5)]

VOL = dict(kick=64, snare=46, snclap=46, hatc=38, hato=30, crash=20, crashR=20, tom=38, zap=16, sub=40,
           noise=16, bass=50, growl=44, stabL=27, stabR=27, pluck=24, pluckE=12, pluckM=24, pluckD=24,
           padL=18, padC=14, padR=18, verse=56, verseE=19, hero=42, heroE=16, heroL=20, heroR=20, solo=29, soloE=10,
           soft=42, softE=15, bell=20, bellE=10, rev=30)


MASTER = 0.815        # keeps the busiest bars just under full scale at FT2's default amplification


def build(V=VOL):
    bank = []

    def add(key, ins):
        ins.key = key
        bank.append(ins)

    dr = s.drum
    add('kick', dr('kick', s.kick(), V['kick']))
    add('snare', dr('snare', s.snare(), V['snare'], 132))
    add('snclap', dr('snare+clap', s.snare(True), V['snclap'], 128))
    add('hatc', dr('hat closed', s.hat(.07, .016), V['hatc'], 176))
    add('hato', dr('hat open', s.hat(.30, .085, 5400), V['hato'], 88))
    cr = s.crash()
    add('crash', dr('crash L', cr, V['crash'], 40, 8))
    add('crashR', dr('crash R', s.crash(), V['crashR'], 216, 8))
    add('tom', dr('tom', s.tom(), V['tom'], 120))
    add('zap', dr('zap', s.zap(), V['zap'], 160))
    add('sub', Instrument('sub drop', [Sample(s.subdrop(11025), 'sub drop', V['sub'], 128, s.D_REL - 24, s.D_FINE)]))
    nl = s.noise_loop()
    add('noise', Instrument('noise', [Sample(nl, 'noise loop', V['noise'], 128, s.D_REL, s.D_FINE, (0, len(nl)), bits=8)],
                            venv=[(0, 64), (1, 64), (7, 0)], vsus=1))
    b = s.bass(cut=(3800, 720), tau=.09, sub=.10, duty=.25, res=1.2, drive=1.4, tilt=.25, mix=(.7, .5))
    add('bass', Instrument('bass', [Sample(b * .97 / abs(b).max(), 'bass', V['bass'], 128, 48, 0, (36 * 512, 512))],
                           venv=[(0, 64), (1, 64), (3, 0)], vsus=1))
    g = s.bass(cut=(1700, 1050), tau=.2, pre=16, loop=48, duty=.32, dd=.14, sub=.15, res=.9, drive=1.4, tilt=.2)
    add('growl', Instrument('bass pwm', [Sample(g * .97 / abs(g).max(), 'bass pwm', V['growl'], 128, 48, 0,
                                                (16 * 512, 48 * 512))],
                            venv=[(0, 64), (1, 64), (6, 0)], vsus=1))
    add('stabL', s.multizone('chip chord L', Z_C, partial(s.chip_chord), V['stabL'], 16, 32, 128, 3))
    add('stabR', s.multizone('chip chord R', Z_C, partial(s.chip_chord, dk=.9), V['stabR'], 240, 32, 128, 3))
    pl = dict(loop=0, rel=3, dur=.42)
    add('pluck', s.multizone('pluck', Z_K, s.pluck(5200, .11), V['pluck'], 48, **pl))
    add('pluckM', s.multizone('pluck mid', Z_K, s.pluck(2800, .125, .32), V['pluckM'], 48, **pl))
    add('pluckE', s.multizone('pluck echo', Z_K, s.pluck(2600, .11), V['pluckE'], 228, **pl))
    add('pluckD', s.multizone('pluck dark', Z_K, s.pluck(1500, .14, .4), V['pluckD'], 48, **pl))
    for k, nm, pan in (('padL', 'pad L', 8), ('padC', 'pad C', 128), ('padR', 'pad R', 248)):
        add(k, s.multizone(nm, Z_P, partial(s.pad), V[k], pan, 32, 256, 10))
    add('verse', s.multizone('lead verse', Z_L, s.lead_verse, V['verse'], 128, rel=4))
    add('verseE', s.multizone('lead verse echo', Z_D, partial(s.lead_verse, dk=.38), V['verseE'], 224, rel=6))
    add('hero', s.multizone('lead hero', Z_L, s.lead_hero, V['hero'], 128, rel=5))
    add('heroE', s.multizone('lead hero echo', Z_D, partial(s.lead_hero, dk=.3), V['heroE'], 224, rel=7))
    add('heroL', s.multizone('lead hero wide L', Z_E, partial(s.lead_wide, side=0), V['heroL'], 12, rel=5))
    add('heroR', s.multizone('lead hero wide R', Z_E, partial(s.lead_wide, side=1), V['heroR'], 244, rel=5))
    add('solo', s.multizone('lead solo', Z_L, s.lead_solo, V['solo'], 128, rel=5))
    add('soloE', s.multizone('lead solo echo', Z_D, partial(s.lead_solo, dk=.6), V['soloE'], 224, rel=7))
    add('soft', s.multizone('lead soft', Z_E, s.lead_soft, V['soft'], 128, rel=8))
    add('softE', s.multizone('lead soft echo', Z_D, partial(s.lead_soft, dk=.6), V['softE'], 224, rel=8))
    add('bell', Instrument('bell', [Sample(s.bell_data(32), 'bell', V['bell'], 100, 0)]))
    add('bellE', Instrument('bell echo', [Sample(s.bell_data(16, soft=.5), 'bell echo', V['bellE'], 210, -12)]))
    rv = cr[:int(44100 * 1.2)][::-1].copy()
    rv *= np.linspace(0, 1, len(rv)) ** 1.5
    add('rev', dr('reverse crash', s.norm(s.fade(rv, 6)), V['rev'], 128, 8))
    for ins in bank:
        for q in ins.samples:
            q.data = q.data * (MASTER * 1.12 if ins.key == 'kick' else MASTER)
    return bank
