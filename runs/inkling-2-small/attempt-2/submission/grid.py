import json
cells = json.load(open('/workspace/build/cells.json'))
PC = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def nm(n):
    if n == 0: return '---'
    return PC[(n-1)%12] + str((n-1)//12)
byp = {}
for p,r,c,d in cells:
    byp.setdefault(p, {}).setdefault(r, {})[c] = d.get('note', 0)
PNAME = ['INTRO1','INTRO2','A1','B1','CB','BD','A2','B2']
for p in sorted(byp):
    print('='*100)
    print('PATTERN', p, PNAME[p])
    rows = byp[p]
    for r in sorted(rows):
        line = '%3d | ' % r
        for c in range(14):
            n = rows[r].get(c, 0)
            line += '%-5s' % (nm(n) if n else '')
        print(line)
