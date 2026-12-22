import sys, time, pickle, os, copy
import numpy as np
from xmlib import *
import insts, song
_cache = None
def get_insts(force=False):
    global _cache
    if _cache is None: _cache = _get(force)
    return _cache
def _get(force=False):
    p = os.path.join(HERE, 'insts.pkl')
    src = max(os.path.getmtime(os.path.join(HERE, 'synth.py')), os.path.getmtime(os.path.join(HERE, 'insts.py')))
    if not force and os.path.exists(p) and os.path.getmtime(p) > src:
        return pickle.load(open(p, 'rb'))
    I, o = insts.build()
    for x in o: x.kmtab = [x.keymap(i + 12) for i in range(96)] if x.keymap else [0] * 96; x.keymap = None
    pickle.dump((I, o), open(p, 'wb')); return I, o
GAIN = 0.69
def make(path, only=None, mute=None, mix=None, order=None, prune=True):
    I, o = get_insts()
    s = song.compose(I, mix)
    if only is not None:
        keep = {song.C[c] for g in only for c in song.GROUPS[g]}
        for k in list(s.c):
            if k[1] not in keep:
                c = s.c[k]
                if c[3] == 0xF: s.c[k] = [0, 0, 0, c[3], c[4]]
                else: del s.c[k]
    m = Module('offline activation', s.nch, 6, 150)
    m.patterns, m.order = s.patterns(); m.restart = 0
    if order: m.order = order
    for x in o: x.keymap = (lambda tab: (lambda midi_: tab[midi_ - 12]))(x.kmtab)
    # drop key zones no note ever touches (audio unchanged, module much smaller)
    if prune:
        used = {}
        for (r, ch), c in s.c.items():
            if c[0] and c[0] != 97 and c[1]: used.setdefault(c[1], set()).add(c[0] - 1)
        last = {}
        o2 = []
        for i, x in enumerate(o, 1):
            if not x.samples: o2.append(x); continue
            keep = sorted({x.kmtab[n] for n in used.get(i, ())})
            y = copy.copy(x)
            if not keep: y.samples = []; y.kmtab = [0] * 96
            else:
                y.samples = [x.samples[k] for k in keep]
                y.kmtab = [int(min(range(len(keep)), key=lambda q: abs(keep[q] - k))) for k in x.kmtab]
            y.keymap = (lambda tab: (lambda midi_: tab[midi_ - 12]))(y.kmtab); o2.append(y)
        m.instruments = o2
    else: m.instruments = o
    for x in m.instruments:
        for sm in x.samples:
            if not hasattr(sm, 'raw'): sm.raw = sm.data
            sm.data = sm.raw * GAIN * (1.2 if x.name == 'kick' else 1.0)
    open(path, 'wb').write(m.pack())
    for x in list(o) + list(m.instruments): x.keymap = None
    return s, m
if __name__ == '__main__':
    t = time.time(); s, m = make(os.path.join(HERE, 'tune.xm')); print('build', time.time() - t, len(m.patterns), os.path.getsize(os.path.join(HERE, 'tune.xm')) / 1e6)
    t = time.time(); print(render(os.path.join(HERE, 'tune.xm'), os.path.join(HERE, 'tune.wav'))); print('render', time.time() - t)
    x, r = readwav(os.path.join(HERE, 'tune.wav')); print(x.shape[0] / r, 'peak', np.abs(x).max(0), 'rms', np.sqrt((x ** 2).mean()))
