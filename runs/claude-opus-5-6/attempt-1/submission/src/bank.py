"""Instrument bank: turns synth.py material into XM instruments (zones, envelopes, auto-vibrato)."""
import numpy as np, synth as S
from xm import Sample, Instrument, tune_for

# linear gain per instrument = the mix desk (patterns keep the full 0..64 range for expression)
GAIN = dict(kick=.88, snare=.84, snare2=.78, hat=.52, ohat=.47, shaker=.36, crashL=.50, crashR=.50, tom=.47, boom=.46,
            riser=.44, down=.40, swell=.44, bass=.64, growl=.31, sub=.54,
            arpL=.41, arpR=.40, riff1=.50, riff2=.45, riff3=.42, riffE=.28,
            lead=.76, sync=.58, harm=.42, echoL=.26, echoR=.21, leadL=.36, leadR=.36, soft=.40, softE=.19, softF=.19,
            padL=.40, padC=.22, padR=.40, choirL=.29, choirR=.29, bell=.29, bellE=.18, zap=.26)
PAN = dict(kick=128, snare=128, snare2=128, hat=156, ohat=156, shaker=76, crashL=20, crashR=236, tom=128, boom=128,
           riser=128, down=128, swell=128, bass=128, growl=128, sub=128,
           arpL=22, arpR=234, riff1=96, riff2=96, riff3=96, riffE=236,
           lead=128, sync=128, harm=84, leadL=6, leadR=250, echoL=18, echoR=238, soft=128, softE=226, softF=32,
           padL=10, padC=128, padR=246, choirL=30, choirR=226, bell=184, bellE=36, zap=84)

for _k in GAIN: GAIN[_k] *= .985                # master trim: about 0.5 dB under full scale at FT2's default amp
def key(m): return m-11                       # midi -> XM key number (1..96)
def zones(tops):                               # list of highest midi note per zone -> 96 entry key map
    km = []
    for k in range(1, 97):
        m = k+11
        km.append(next((i for i, t in enumerate(tops) if m <= t), len(tops)-1))
    return km

def lead_in(x, P, ref, ms=5.0):
    """FT2 fades every new voice in over 5 ms; a matching pre-roll keeps plucked attacks crisp (same trick as the drums)"""
    n = int(ms*0.001*P*S.hz(ref)); return np.concatenate([np.zeros(n), x]), n
def early(z, refs):
    o = []
    for (x, P, st, ln), m in zip(z, refs):
        y, n = lead_in(x, P, m); o.append((y, P, st+n, ln))
    return o
def build():
    B = {}
    def add(k, ins): B[k] = ins
    r44, f44 = tune_for(44100.0); r32, f32 = tune_for(32000.0)
    def shot(k, x, title, rel=r44, fine=f44): add(k, Instrument(title, [Sample(title, x*GAIN[k], pan=PAN[k], rel=rel, fine=fine)]))
    shot('kick', S.kick(), 'kick'); shot('snare', S.snare(), 'snare'); shot('snare2', S.snare(clap=1.0), 'snare+clap')
    shot('hat', S.hat(.026, .085, 21), 'hat closed'); shot('ohat', S.hat(.125, .34, 22), 'hat open'); shot('shaker', S.shaker(), 'shaker')
    shot('crashL', S.crash(31), 'crash left'); shot('crashR', S.crash(47), 'crash right')
    shot('tom', S.tom(), 'tom'); r11, f11 = tune_for(11025.0); shot('boom', S.boom()[::4], 'boom', r11, f11)
    shot('riser', S.sweep(3.30, 260, 9500, lambda u: u**1.8*np.minimum(1, (1-u)/0.012), 61), 'riser', r32, f32)
    shot('down', S.sweep(1.60, 9000, 350, lambda u: (1-u)**1.6*np.minimum(1, u/0.004), 62), 'downlifter', r32, f32)
    c = S.crash(77)[S.PRE:S.PRE+int(1.62*44100)]; sw = c[::-1]*np.linspace(0, 1, len(c))**0.6
    sw = S.fade(S.norm(sw), 500); shot('swell', sw, 'reverse crash')

    def looped(k, title, zs, tops, **kw):
        smp = []
        for (x, P, st, ln) in zs:
            smp.append(Sample(title, x*GAIN[k], loop=(st, ln), pan=PAN[k], rel=S.rel_for(P), fine=0))
        add(k, Instrument(title, smp, keymap=zones(tops), **kw))
    # --- bass family
    bz = [S.bass(31, 28), S.bass(36, 34), S.bass(41, 39), S.bass(60, 46)]
    bz = early(bz, (28, 34, 39, 46))
    looped('bass', 'bass', bz, [31, 36, 42, 96], venv=[(0, 64), (5, 58), (16, 46), (40, 40)], vsus=3, fadeout=9000)
    gz = [S.bass(56, 53, 5200, 950, .12, 3.0, 48, .5, 2.6, .20, 256), S.bass(66, 60, 5600, 1100, .12, 2.8, 48, .5, 2.6, .15, 256)]
    gz = early(gz, (53, 60))
    looped('growl', 'growl', gz, [57, 96], venv=[(0, 64), (6, 56), (20, 44), (50, 36)], vsus=3, fadeout=7000)
    x, P = S.subbass(); looped('sub', 'sub', [(x, P, 0, len(x))], [96], venv=[(0, 40), (4, 64), (60, 56), (150, 40)], vsus=3, fadeout=1800)
    # --- chip arpeggios: static pulses, one cycle, band limited per zone
    def arp(k, title, duty, env, fo):
        zs = []
        for top, ref in ((57, 54), (62, 60), (67, 65), (72, 70), (77, 75), (84, 81)):
            if isinstance(duty, tuple): zs.append(S.swept_pulse(top+5, ref, *duty))
            else: x, P = S.static_pulse(top+5, ref, duty); zs.append((x, P, 0, len(x)))
        looped(k, title, zs, [57, 62, 67, 72, 77, 96], venv=env, vsus=len(env)-1, fadeout=fo)
    arp('arpL', 'arp pwm down', (0.50, 0.21), [(0, 64), (3, 50), (9, 32), (24, 20)], 5000)
    arp('arpR', 'arp pwm up', (0.07, 0.27), [(0, 64), (3, 46), (9, 28), (24, 16)], 5000)
    arp('zap', 'zap', 0.5, [(0, 64), (10, 48), (28, 0)], 5000)
    # --- plucks in three filter positions (opens up during the intro / build)
    def pl(k, title, **a):
        smp = []
        for top, ref in ((66, 63), (74, 71), (96, 77)):
            x, P = S.pluck(min(top, 81), ref, **a); x, _ = lead_in(x, P, ref); smp.append(Sample(title, x*GAIN[k], pan=PAN[k], rel=S.rel_for(P)))
        add(k, Instrument(title, smp, keymap=zones([66, 74, 96])))
    pl('riff1', 'pluck dark', fc0=1500, fc1=420, tau=.07, adec=.20, dur=.42)
    pl('riff2', 'pluck mid', fc0=3200, fc1=600, tau=.08, adec=.21, dur=.45)
    pl('riff3', 'pluck bright', fc0=6500, fc1=850, tau=.09, adec=.22, dur=.48)
    pl('riffE', 'pluck echo', fc0=2600, fc1=600, tau=.08, adec=.22, dur=.45)
    # --- lead: two PWM pulses + saw; auto-vibrato with sweep gives the delayed singing vibrato
    LZ = [(69, 72), (76, 78), (81, 84), (87, 90), (93, 96)]
    lz = []
    for ref, top in LZ:
        x, P, C = S.pwm_lead(top, ref, secs=.40); lz.append((x, P, 0, len(x)))
    tops = [t for _, t in LZ]
    le = [(0, 64), (3, 58), (12, 48), (48, 42)]
    vib = (0, 24, 14, 26)
    looped('lead', 'lead', lz, tops, venv=le, vsus=3, fadeout=3600, vib=vib)
    looped('sync', 'sync lead', [S.sync_lead(top, ref) for ref, top in LZ], tops, venv=[(0, 64), (4, 58), (14, 50), (60, 44)], vsus=3, fadeout=3600, vib=(0, 20, 15, 27))
    looped('harm', 'lead harmony', lz, tops, venv=le, vsus=3, fadeout=3600, vib=(0, 30, 11, 25))
    for kk, offs, sd in (('leadL', ((-1, 1.0), (2, .75), (-3, .5)), 5), ('leadR', ((1, 1.0), (-2, .75), (3, .5)), 6)):
        wz = []
        for ref, top in LZ:
            x, P, C = S.wide_lead(top, ref, offs, sd); wz.append((x, P, 0, len(x)))
        looped(kk, 'lead wide '+kk[-1], wz, tops, venv=le, vsus=3, fadeout=3600, vib=vib)
    ez = []
    for ref, top in LZ:
        x, P, C = S.pwm_lead(top, ref, secs=.22, fc=4200, top=9000, rate=24000); ez.append((x, P, 0, len(x)))
    lz = ez
    looped('echoL', 'lead echo left', lz, tops, venv=le, vsus=3, fadeout=2600, vib=vib)
    looped('echoR', 'lead echo right', lz, tops, venv=le, vsus=3, fadeout=2600, vib=vib)
    sz = []
    for ref, top in ((69, 74), (79, 82), (86, 96)):
        x, P, C = S.soft_lead(min(top, 90), ref, secs=.45); sz.append((x, P, 0, len(x)))
    se = [(0, 34), (3, 64), (30, 56), (90, 48)]
    looped('soft', 'hollow lead', sz, [74, 82, 96], venv=se, vsus=3, fadeout=2000, vib=(0, 32, 14, 24))
    for kk, nn in (('softE', 'hollow echo right'), ('softF', 'hollow echo left')): looped(kk, nn, sz, [74, 82, 96], venv=se, vsus=3, fadeout=1600, vib=(0, 32, 14, 24))
    # --- pads / choir
    pe = [(0, 0), (4, 40), (14, 64)]
    for k, sd in (('padL', 11), ('padC', 12), ('padR', 13)):
        x, P = S.supersaw(60, sd); looped(k, 'strings '+k[-1], [(x, P, 0, len(x))], [96], venv=pe, vsus=2, fadeout=1500)
    ce = [(0, 0), (12, 34), (40, 64)]
    for k, sd in (('choirL', 21), ('choirR', 22)):
        x, P = S.choir(67, sd); looped(k, 'choir '+k[-1], [(x, P, 0, len(x))], [96], venv=ce, vsus=2, fadeout=900)
    # --- bell
    for k in ('bell', 'bellE'):
        smp = []
        for ref, d, dc in ((74, 1.15, .40), (84, .95, .34)):
            x, P = S.bell(ref, d, dc, P={74: 64, 84: 32}[ref]); x, _ = lead_in(x, P, ref); smp.append(Sample(k, x*GAIN[k], pan=PAN[k], rel=S.rel_for(P)))
        add(k, Instrument('bell' if k == 'bell' else 'bell echo', smp, keymap=zones([79, 96])))
    return B
