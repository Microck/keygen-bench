"""Harmonic sanity check: every melodic note should fit the bar's chord / scale."""
import sys; sys.path.insert(0,'/workspace/work')
import song

CHORD_BARS = {
    0: ['Dm','Dm','Bb','C'],
    1: ['Dm','Bb','F','C'],
    2: ['Dm','Bb','F','C'],
    3: ['Gm','Bb','C','A'],
    4: ['Gm','Bb','C','A'],
    5: ['Dm','Bb','F','A'],
    6: ['Dm','Bb','F','C'],
    7: ['Dm','Bb','C','A'],
}
PCS = {'Dm': {2,5,9}, 'Bb': {10,2,5}, 'F': {5,9,0}, 'C': {0,4,7}, 'Gm': {7,10,2}, 'A': {9,1,4}}
SCALE = {2,4,5,7,9,10,0}          # D natural minor
NAMES = ['C-','C#','D-','D#','E-','F-','F#','G-','G#','A-','A#','B-']

def pc(v): return (v-1) % 12

pats = song.make_score()
issues = 0
for pi, p in enumerate(pats):
    for r in range(p.rows):
        chord = CHORD_BARS[pi][r//16]
        allowed_chord = PCS[chord]
        allowed_scale = SCALE | ({1} if chord == 'A' else set())
        for c in range(10):
            cell = p.p.data[r][c]
            nv = cell[0]
            if nv in (0, 97):
                continue
            if c in (0,1,2,7):        # drum / fx channels: any note is just a trigger
                continue
            if c == 3:                # bass: must be chord tone (root/5th/octave)
                if pc(nv) not in allowed_chord:
                    print('pat%d row%d ch%d BASS %s not in %s'%(pi,r,c,NAMES[pc(nv)],chord)); issues+=1
            elif c == 8:              # stabs: chord tone
                if pc(nv) not in allowed_chord:
                    print('pat%d row%d ch%d STAB %s not in %s'%(pi,r,c,NAMES[pc(nv)],chord)); issues+=1
            else:                     # lead/arp/pad: chord tone or scale tone
                if pc(nv) not in allowed_scale:
                    print('pat%d row%d ch%d %s outside D-minor (chord %s)'%(pi,r,c,NAMES[pc(nv)],chord)); issues+=1
print('harmonic issues:', issues)
