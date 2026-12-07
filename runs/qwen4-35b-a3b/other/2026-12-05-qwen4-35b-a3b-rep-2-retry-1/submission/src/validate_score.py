import sys
sys.path.insert(0,'/workspace/src')
import score as SC

order, P = SC.build_score()
problems = []
for pi, p in sorted(P.items()):
    seen = {}
    for ev in p.ev:
        if ev['row'] < 0 or ev['row'] >= p.rows:
            problems.append(('row range', pi, ev))
        if ev['vol'] is not None and ev['vol'] < 17:
            problems.append(('low volume', pi, ev))
        if ev['vol'] is not None and ev['vol'] > 64:
            problems.append(('high volume', pi, ev))
        if ev['eff'] is not None and not (0 <= ev['eff'] <= 255):
            problems.append(('effect range', pi, ev))
        if ev['par'] is not None and not (0 <= ev['par'] <= 255):
            problems.append(('param range', pi, ev))
        if ev['note'] is not None and not (1 <= ev['note'] <= 96):
            problems.append(('note range', pi, ev))
        if ev['ch'] not in SC.CH.values():
            problems.append(('channel', pi, ev))
        key = (ev['ch'], ev['row'])
        if key in seen:
            problems.append(('duplicate cell', pi, seen[key], ev))
        seen[key] = ev
    if len(p.ev) > 4000:
        problems.append(('too many events', pi, len(p.ev)))
print('positions:', len(order), 'patterns used:', sorted(set(order)))
print('total cells:', sum(len(p.ev) for p in P.values()))
print('problems:', len(problems))
for pr in problems[:25]:
    print('  ', pr)
# per-channel event counts across the song
from collections import Counter
c = Counter()
for pi, p in P.items():
    for ev in p.ev:
        c[ev['ch']] += 1
names = {v: k for k, v in SC.CH.items()}
print('events per channel:', [(names[k], v) for k, v in sorted(c.items())])
