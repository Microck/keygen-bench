"""Build the XM module from the score, save it and render a preview."""
import sys, os, json, math
sys.path.insert(0, '/workspace/src')
import numpy as np
from fastmcp import FastMCP, text_of
import wavtool as W
import score as SC

MAN = json.load(open('/workspace/wav/manifest.json'))
BY_INST = {e['inst']: e for e in MAN}
PAN = {1: 128, 2: 128, 3: 0x96, 4: 0x52, 5: 0xAE, 6: 128, 7: 128, 8: 128,
       9: 0x5C, 10: 0xA4, 11: 128, 12: 128, 13: 0x7A, 14: 128, 15: 128,
       16: 128, 17: 128, 18: 0x9A, 19: 0x66, 20: 128}
# extra instruments that duplicate a sample with a different pan position
DUPES = {18: (11, 'ARPR'), 19: (12, 'STABL'), 20: (14, 'PADR')}
SAMPLE_VOL = {e['inst']: 64 for e in MAN}
LEVEL = 0.88          # global trim applied to every note volume

SONG_NAME = 'Neon Keygen'


def build(render=True, out_xm='/workspace/submission/tune.xm', out_wav='/workspace/wav/preview.wav',
          verbose=True):
    order, P = SC.build_score()
    m = FastMCP()
    nch = max(SC.CH.values()) + 1
    if nch % 2:
        nch += 1
    print('creating module: %d channels, %d patterns' % (nch, len(order)))
    print(text_of(m.call('module_new', channels=nch, name=SONG_NAME)))
    print(text_of(m.call('song_set', name=SONG_NAME, bpm=SC.BPM, speed=SC.SPEED,
                         length=len(order), loop_start=0)))
    # instruments
    for e in MAN:
        inst = e['inst']
        r = m.call('sample_load', path='/workspace/wav/' + e['wav'], instrument=inst, sample=0)
        if r.get('isError'):
            print('SAMPLE LOAD FAIL', e, r)
        m.call('sample_set', instrument=inst, sample=0, name=e['name'][:22],
               volume=SAMPLE_VOL[inst], panning=PAN.get(inst, 128), loop_start=0,
               loop_length=0, flags=0x10)
        m.call('instrument_set', instrument=inst, name=e['name'][:22])
    for inst, (src, nm_) in DUPES.items():
        srcwav = BY_INST[src]['wav']
        m.call('sample_load', path='/workspace/wav/' + srcwav, instrument=inst, sample=0)
        m.call('sample_set', instrument=inst, sample=0, name=nm_, volume=64,
               panning=PAN.get(inst, 128), loop_start=0, loop_length=0, flags=0x10)
        m.call('instrument_set', instrument=inst, name=nm_)
    # patterns
    dupes = 0
    warns = []
    ranges = {9: (SC.LEAD_REG, SC.LEAD_CAP), 10: (SC.LEAD_REG, SC.LEAD_CAP),
              11: (SC.ARP_REG, SC.ARP_CAP), 12: (SC.STAB_REG, SC.STAB_CAP),
              13: (SC.PLUCK_REG, SC.PLUCK_CAP), 14: (SC.PAD_REG, SC.PAD_CAP),
              7: (SC.BASS_REG, SC.BASS_CAP), 8: (SC.BASS_REG, SC.BASS_CAP)}
    for pi in sorted(P):
        p = P[pi]
        m.call('pattern_clear', pattern=pi)
        m.call('pattern_set_length', pattern=pi, rows=p.rows)
        seen = {}
        for ev in p.ev:
            key = (ev['ch'], ev['row'])
            if key in seen:
                dupes += 1
            seen[key] = ev
            vol = max(17, min(64, int(round(ev['vol'] * LEVEL))))
            args = dict(pattern=pi, row=ev['row'], channel=ev['ch'], instrument=ev['inst'],
                        note=(ev['note'] if ev['note'] is not None else 0),
                        volume=vol)
            # note=None cells are command-only rows (volume fades); note 0 = no note
            if ev['eff'] is not None:
                args['effect'] = ev['eff']; args['effect_param'] = ev['par'] or 0
            r = m.call('pattern_set_cell', **args)
            if r.get('isError'):
                print('CELL FAIL', pi, ev, text_of(r))
            if ev['note'] is not None and ev['inst'] in ranges:
                lo, hi = ranges[ev['inst']]
                sounding = ev['note'] - SC.OFF[ev['inst']]
                if sounding < lo or sounding > hi:
                    warns.append((pi, ev['ch'], ev['row'], SC.nm(ev['note']), ev['inst']))
        if verbose:
            print('  pattern %2d: %d rows, %d cells' % (pi, p.rows, len(p.ev)))
    for i, pat in enumerate(order):
        m.call('order_set', position=i, pattern=pat)
    print('duplicate cells:', dupes)
    if warns:
        print('range warnings (%d):' % len(warns))
        for w in warns[:20]:
            print('   ', w)
    os.makedirs(os.path.dirname(out_xm), exist_ok=True)
    print(text_of(m.call('module_save', path=out_xm, format='xm')))
    print('xm size', os.path.getsize(out_xm))
    if render:
        r = text_of(m.call('module_render', path=out_wav, rate=44100, bits=16, amp=16, loops=1))
        print('render:', r)
        a, fs, ch = W.read_wav(out_wav)
        print('wav: %.2f s, peak %.3f, rms %.4f' % (len(a)/fs, np.abs(a).max(),
              float(np.sqrt((a**2).mean()))))
    m.close()
    return order, P


if __name__ == '__main__':
    build()
