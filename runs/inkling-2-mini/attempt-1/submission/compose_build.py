#!/usr/bin/env python3
import json, subprocess

PC = {'c':0,'c#':1,'d':2,'d#':3,'e':4,'f':5,'f#':6,'g':7,'g#':8,'a':9,'a#':10,'b':11}
import re
def N(name):
    m = re.match(r'([a-g]#?)(-?\d+)', name)
    nm, octave = m.group(1), int(m.group(2))
    return 49 + (octave - 4)*12 + PC[nm]

# chord data per bar: (bass_root, pad_note, chord tones for arp: [third, fifth, octave_root, root+12])
CHORDS = [
    dict(name='Am', bass_root=N('a2'), bass_fifth=N('e2'), bass_oct=N('a3'),
         pad=N('a3'), third=N('c5'), fifth=N('e5'), octave=N('a5'), root12=N('a4'),
         bassvals=[N('a2'), N('a2'), N('e3'), N('a3')]),   # rows 0,2,4,6
    dict(name='F',  bass_root=N('f2'), bass_fifth=N('c3'), bass_oct=N('f3'),
         pad=N('f3'), third=N('a4'), fifth=N('c5'), octave=N('f5'), root12=N('f4'),
         bassvals=[N('f2'), N('f2'), N('c3'), N('f3')]),
    dict(name='C',  bass_root=N('c2'), bass_fifth=N('g3'), bass_oct=N('c3'),
         pad=N('c3'), third=N('e5'), fifth=N('g5'), octave=N('c6'), root12=N('c5'),
         bassvals=[N('c2'), N('c2'), N('g2'), N('c3')]),
    dict(name='G',  bass_root=N('g2'), bass_fifth=N('d3'), bass_oct=N('g3'),
         pad=N('g3'), third=N('b4'), fifth=N('d5'), octave=N('g5'), root12=N('g4'),
         bassvals=[N('g2'), N('g2'), N('d3'), N('g3')]),
]

# pattern definitions
P0_LEAD = {
    0:N('a4'), 2:N('b4'), 4:N('c5'), 6:N('d5'),
    8:N('f4'), 10:N('a4'), 12:N('c5'), 14:N('d5'),
    16:N('g4'), 18:N('b4'), 20:N('d5'), 22:N('e5'),
    24:N('b4'), 26:N('g5'), 28:N('d5'), 30:N('a4'),
}
P1_LEAD = {
    0:N('e5'), 4:N('a5'),
    8:N('c5'), 12:N('a4'),
    16:N('b4'), 20:N('d5'),
    24:N('g4'), 28:N('b4'), 30:N('d5'),
}

P0_LEAD_VOL = 56
P1_LEAD_VOL = 56

# lead volumes on the render side are ignored (preview), keep small map param
cells = []  # (pattern, row, channel, note, inst, volume)

def add(p, row, ch, note, inst, vol):
    assert isinstance(note, int)
    cells.append({'pattern':p,'row':row,'channel':ch,'note':note,'instrument':inst,'volume':vol})

def pad_cells(p, vol):
    for bar in range(4):
        add(p, bar*8, 3, CHORDS[bar]['pad'], 9, vol)

def kick_cells(p, vol=56, mode='four'):
    for r in range(0, 32, 2):
        add(p, r, 4, 58, 1, vol)   # note 0 -> kick (ignore note)

def snare_cells(p, vol=48, mode='backbeat'):
    for bar in range(4):
        for r in (bar*8+2, bar*8+6):
            add(p, r, 5, 58, 2, vol)

def hat_cells(p, mode='offbeat'):
    for r in range(32):
        if r % 2 == 1:
            # open hat on each bar's row 7
            if r % 8 == 7:
                add(p, r, 6, 58, 4, 36)  # open hat
            else:
                add(p, r, 6, 58, 3, 32)  # closed hat

def perc_cells(p, rows, vol=28):
    for r in rows:
        add(p, r, 7, 58, 6, vol)

def crash_cells(p, rows, vol=64):
    for r in rows:
        add(p, r, 7, 58, 5, vol)

def bass_cells(p, vol=48):
    for bar in range(4):
        for idx, r in enumerate((0,2,4,6)):
            add(p, bar*8+r, 1, CHORDS[bar]['bassvals'][idx], 7, vol)

def arp_cells(p, vol=38, mode='every_row'):
    for bar in range(4):
        c = CHORDS[bar]
        pattern = [c['fifth'], c['third'], c['fifth'], c['octave'],
                   c['root12'], c['third'], c['fifth'], c['octave']]
        for r in range(8):
            if mode == 'every_row' or (r % 2 == 0):
                add(p, bar*8+r, 2, pattern[r] if mode=='every_row' else pattern[(r//2)*2], 8, vol)

def lead_cells(p, leadmap, vol=60):
    for r, note in leadmap.items():
        add(p, r, 0, note, 10, vol)

def build():
    # P0
    kick_cells(0)
    snare_cells(0)
    hat_cells(0)
    bass_cells(0)
    arp_cells(0, mode='every_row')
    pad_cells(0, 32)
    lead_cells(0, P0_LEAD, 56)
    # P1
    kick_cells(1)
    snare_cells(1)
    hat_cells(1)
    bass_cells(1)
    arp_cells(1, mode='half_rows')
    pad_cells(1, 32)
    lead_cells(1, P1_LEAD, 56)
    # P2 break
    # sparse kick rows
    for r in [0, 16, 24, 28, 30]:
        add(2, r, 4, 58, 1, 56)
    # snare sparse
    for r in [4, 12, 20, 26]:
        add(2, r, 5, 58, 2, 48)
    # pad full
    for bar in range(4):
        add(2, bar*8, 3, CHORDS[bar]['pad'], 9, 32)
    # arp sparse in bar 3
    for r in [20, 24, 28, 30]:
        add(2, r, 2, 58, 8, 34)
    # perc texture
    perc_cells(2, [11, 27], 22)
    # crash at the end leading to P0
    crash_cells(2, [31], 56)


build()

with open('/workspace/work/batch.json', 'w') as f:
    batch = []
    for pattern in (0,1,2):
        batch.append({'name':'pattern_clear','arguments':{'pattern':pattern}})
    for pattern in (0,1,2):
        batch.append({'name':'pattern_set_length','arguments':{'pattern':pattern,'rows':32}})
    for c in cells:
        args = {'pattern':c['pattern'],'row':c['row'],'channel':c['channel']}
        # zero-note cells for drums: note 0 means "no note"? we need note? let's see
        args['note'] = c['note']
        args['instrument'] = c['instrument']
        args['volume'] = c['volume']
        batch.append({'name':'pattern_set_cell','arguments':args})
    # order
    for pos in range(3):
        batch.append({'name':'order_set','arguments':{'position':pos,'pattern':pos}})
    batch.append({'name':'song_set','arguments':{'loop_start':0}})
    json.dump(batch, f, indent=1)
print('cells:', len(cells), 'order entries: 3')
