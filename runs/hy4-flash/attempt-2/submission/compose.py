import json

# note numbers: C-4 = 49
PC={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def n(p,oct): return 12*oct+PC[p]+1

# chords: root bass, pad root, pad instrument, arp notes
CH={
 'Am': dict(bass=n('A',2), pad=n('A',3), inst=9,
            arp=[n('A',4),n('C',5),n('E',5),n('A',5)]),
 'F':  dict(bass=n('F',2), pad=n('F',3), inst=10,
            arp=[n('F',4),n('A',4),n('C',5),n('F',5)]),
 'C':  dict(bass=n('C',3), pad=n('C',4), inst=10,
            arp=[n('C',5),n('E',5),n('G',5),n('C',6)]),
 'G':  dict(bass=n('G',2), pad=n('G',3), inst=10,
            arp=[n('G',4),n('B',4),n('D',5),n('G',5)]),
}
PROG=['Am','F','C','G']

# lead motifs, 8 eighth-note slots per bar (rows 0,2,...14)
A=[
 [n('A',4),n('C',5),n('E',5),n('A',5),n('G',5),n('E',5),n('C',5),n('B',4)],
 [n('A',4),n('C',5),n('F',5),n('E',5),n('C',5),n('A',4),n('C',5),n('E',5)],
 [n('G',4),n('E',4),n('G',4),n('C',5),n('D',5),n('E',5),n('G',5),n('E',5)],
 [n('D',5),n('B',4),n('G',4),n('B',4),n('D',5),n('F',5),n('E',5),n('D',5)],
]
B=[
 [n('E',5),n('A',5),n('G',5),n('E',5),n('C',5),n('E',5),n('A',5),n('C',6)],
 [n('F',5),n('C',5),n('A',4),n('C',5),n('F',5),n('A',5),n('G',5),n('F',5)],
 [n('C',6),n('G',5),n('E',5),n('G',5),n('C',6),n('B',5),n('G',5),n('E',5)],
 [n('G',5),n('F',5),n('D',5),n('F',5),n('G',5),n('B',5),n('A',5),n('G',5)],
]
INTRO=[
 [n('A',4),None,None,None,n('E',5),None,None,None],
 [n('F',4),None,None,None,n('C',5),None,None,None],
 [n('G',4),None,None,None,n('E',5),None,None,None],
 [n('D',5),None,None,None,n('B',4),None,None,None],
]
BREAK=[
 [n('A',4),None,None,None,n('C',5),None,None,None],
 [n('A',4),None,None,None,n('F',4),None,None,None],
 [n('G',4),None,None,None,n('E',5),None,None,None],
 [n('D',5),None,None,None,n('B',4),None,None,None],
]
OUT=[
 [n('A',5),n('G',5),n('E',5),n('C',5),n('B',4),None,n('A',4),None],
 [n('A',4),n('C',5),n('F',5),n('E',5),n('C',5),None,n('A',4),None],
 [n('G',4),n('E',4),n('C',5),n('G',5),n('E',5),None,n('C',5),None],
 [n('D',5),n('B',4),n('G',4),n('B',4),n('D',5),None,n('A',4),n('E',5)],
]

# build patterns are 16th arpeggio runs, split as 4 bars x 16 rows
BUILD=[
 [n('A',4),n('C',5),n('E',5),n('A',5),n('C',6),n('A',5),n('E',5),n('C',5)]*2,
 [n('F',4),n('A',4),n('C',5),n('F',5),n('A',5),n('F',5),n('C',5),n('A',4)]*2,
 [n('C',5),n('E',5),n('G',5),n('C',6),n('E',6),n('C',6),n('G',5),n('E',5)]*2,
 [n('G',4),n('B',4),n('D',5),n('G',5),n('B',5),n('G',5),n('D',5),n('B',4)]*2,
]

cells=[]
VOLFACTOR={1:1.10,2:1.35,3:1.35,4:0.80,6:1.15,7:1.40,8:1.40,9:1.50,10:1.50}
def put(pat,row,ch,note,inst,vol):
    if note is None: return
    vol=min(64,int(round(vol*VOLFACTOR.get(inst,1.0))))
    cells.append({"name":"pattern_set_cell","arguments":{
        "pattern":pat,"row":row,"channel":ch,"note":note+12,
        "instrument":inst,"volume":vol}})

def add_bass(pat,bar,style):
    root=CH[PROG[bar]]['bass']; fifth=root+7; third=root+3 if PROG[bar] in ('Am','C') else root+4
    if style=='normal':
        seq=[(0,root),(3,root),(6,fifth),(8,root),(11,third),(14,fifth)]
    elif style=='driving':
        seq=[(0,root),(2,root),(4,root),(6,fifth),(8,root),(10,root),(12,third),(14,fifth)]
    elif style=='sparse':
        seq=[(0,root),(8,root),(12,fifth)]
    else: # build
        seq=[(0,root),(2,root),(4,fifth),(6,root),(8,root),(10,third),(12,fifth),(14,root)]
    base=bar*16
    for i,(off,note) in enumerate(seq):
        vol=60 if off in (0,8) else 52
        put(pat,base+off,3,note,4,vol)

def add_arp(pat,bar,density='16'):
    notes=CH[PROG[bar]]['arp']; base=bar*16
    if density=='16':
        seq=[notes[0],notes[1],notes[2],notes[3],notes[2],notes[1],notes[0],notes[1],
             notes[2],notes[3],notes[2],notes[1],notes[0],notes[1],notes[2],notes[3]]
    elif density=='8':
        seq=[notes[0],None,notes[2],None,notes[1],None,notes[3],None]*2
    else: # sparse
        seq=[notes[0],None,None,None,notes[2],None,None,None,
             notes[1],None,None,None,notes[3],None,None,None]
    for r,note in enumerate(seq):
        if note is None: continue
        vol=40 if r%4==0 else 32
        put(pat,base+r,2,note,3,vol)

def add_pad(pat,bar,vol=38):
    put(pat,bar*16,4,CH[PROG[bar]]['pad'],CH[PROG[bar]]['inst'],vol)

def add_lead(pat,motif,vol=56,oct_shift=0):
    for bar,seq in enumerate(motif):
        for i,note in enumerate(seq):
            if note is None: continue
            v=vol if i%4==0 else vol-8
            put(pat,bar*16+i*2,0,note+oct_shift,1,v)

def add_bell(pat,motif,offset=1,vol=42):
    for bar,seq in enumerate(motif):
        for i,note in enumerate(seq):
            if i%2 or note is None: continue
            put(pat,bar*16+i*2+offset,1,note,2,vol)

def add_kick(pat,style='normal'):
    for bar in range(4):
        base=bar*16
        rows=[0,4,8,12]
        if style=='sparse': rows=[0,8]
        if style=='build': rows=[0,3,6,8,11,14]
        if style=='fill': rows=[0,4,8,11,13,15]
        for r in rows:
            put(pat,base+r,5,49,5,62 if r in (0,8) else 56)
        if style=='fill' and bar==3:
            for r in (10,12,14): put(pat,base+r,5,49,5,50)

def add_snare(pat,style='normal'):
    for bar in range(4):
        base=bar*16
        rows=[4,12]
        if style=='sparse': rows=[12] if bar%2==0 else []
        if style=='build': rows=[2,4,6,10,12,14]
        if style=='fill': rows=[4,12]
        for r in rows:
            put(pat,base+r,6,49,6,58 if r in (4,12) else 38)
        if style=='normal' and bar in (1,3):
            put(pat,base+15,6,49,6,34)
        if style=='fill' and bar==3:
            for r in (8,10,11,12,13,14,15):
                put(pat,base+r,6,49,6,36+(r%4)*6)

def add_hat(pat,style='normal'):
    for bar in range(4):
        base=bar*16
        if style=='sparse': rows=[0,8]
        elif style=='build': rows=list(range(16))
        elif style=='fill': rows=list(range(0,16,2))+([8,10,12,13,14,15] if bar==3 else [])
        else: rows=list(range(0,16,2))
        for r in rows:
            if r in (12,13,14,15) and style=='build' and r%2==1:
                inst=8; vol=34
            else:
                inst=8 if r==14 else 7
                vol=40 if r%4==0 else 28
            put(pat,base+r,7,60,7 if inst==7 else 8,vol)

# Pattern 0: intro
add_bass(0,0,'sparse'); add_bass(0,1,'sparse'); add_bass(0,2,'sparse'); add_bass(0,3,'sparse')
for bar in range(4): add_pad(0,bar,34)
add_arp(0,0,'sparse'); add_arp(0,1,'sparse'); add_arp(0,2,'sparse'); add_arp(0,3,'sparse')
add_lead(0,INTRO,50)
add_kick(0,'sparse'); add_snare(0,'sparse'); add_hat(0,'sparse')

# Pattern 1: main A
for bar in range(4):
    add_bass(1,bar,'normal'); add_pad(1,bar,36); add_arp(1,bar,'16')
add_lead(1,A,58)
add_bell(1,[ [n('E',5),n('C',5),n('A',4),n('C',5)]*2 for _ in range(4)],offset=1,vol=34)
add_kick(1,'normal'); add_snare(1,'normal'); add_hat(1,'normal')

# Pattern 2: variation B
for bar in range(4):
    add_bass(2,bar,'driving'); add_pad(2,bar,34); add_arp(2,bar,'16')
add_lead(2,B,56,0)
add_bell(2,[ [None,n('A',5),n('F',5),n('C',5)]*2 for _ in range(4)],offset=3,vol=32)
add_kick(2,'normal'); add_snare(2,'normal'); add_hat(2,'normal')

# Pattern 3: reprise A with extra harmony
for bar in range(4):
    add_bass(3,bar,'normal'); add_pad(3,bar,38); add_arp(3,bar,'16')
add_lead(3,A,58)
add_bell(3,[ [n('C',6),n('A',5),n('F',5),n('A',5)]*2 for _ in range(4)],offset=1,vol=38)
add_kick(3,'normal'); add_snare(3,'normal'); add_hat(3,'normal')

# Pattern 4: break
for bar in range(4):
    add_bass(4,bar,'sparse'); add_pad(4,bar,44); add_arp(4,bar,'8')
add_lead(4,BREAK,48)
add_bell(4,[ [n('E',5),None,None,None,n('A',5),None,None,None] for _ in range(4)],offset=1,vol=44)
add_kick(4,'sparse'); add_snare(4,'sparse'); add_hat(4,'sparse')

# Pattern 5: build
for bar in range(4):
    add_bass(5,bar,'build'); add_pad(5,bar,32); add_arp(5,bar,'16')
for bar,seq in enumerate(BUILD):
    for r,note in enumerate(seq):
        put(5,bar*16+r,0,note,3,52 if r%4==0 else 44)
add_bell(5,[ [n('A',5),n('E',5)]*4, [n('C',6),n('A',5)]*4, [n('E',6),n('C',6)]*4, [n('B',5),n('G',5)]*4],offset=2,vol=36)
add_kick(5,'build'); add_snare(5,'build'); add_hat(5,'build')

# Pattern 6: climax
for bar in range(4):
    add_bass(6,bar,'driving'); add_pad(6,bar,40); add_arp(6,bar,'16')
add_lead(6,B,62,0)
add_bell(6,[ [n('A',5),n('E',5),n('C',6),n('E',6)]*2,
             [n('F',5),n('C',6),n('A',5),n('C',6)]*2,
             [n('G',5),n('E',6),n('C',6),n('E',6)]*2,
             [n('D',5),n('B',5),n('G',5),n('B',5)]*2],offset=1,vol=42)
add_kick(6,'normal'); add_snare(6,'normal'); add_hat(6,'normal')

# Pattern 7: outro / loop return
for bar in range(4):
    add_bass(7,bar,'normal' if bar<3 else 'fill'); add_pad(7,bar,36); add_arp(7,bar,'8' if bar<3 else '16')
add_lead(7,OUT,52)
add_bell(7,[ [n('E',5),n('C',5)]*4, [n('C',5),n('A',4)]*4, [n('G',5),n('E',5)]*4, [n('B',4),n('G',4)]*4],offset=1,vol=34)
add_kick(7,'normal'); add_snare(7,'normal'); add_hat(7,'normal')
# last-bar fill
for r in (8,11,13,15): put(7,48+r,5,49,5,52)
for r in (10,12,14,15): put(7,48+r,6,49,6,46)
for r in (8,10,12,13,14,15): put(7,48+r,7,60,7 if r%2==0 else 8,34)

# sanity: duplicate cells in same pattern/channel/row kept last; remove earlier entries by dict
uniq={}
for c in cells:
    a=c['arguments']; key=(a['pattern'],a['row'],a['channel'])
    uniq[key]=c
cells=list(uniq.values())

batch=[]
for p in range(8):
    batch.append({"name":"pattern_clear","arguments":{"pattern":p}})
    batch.append({"name":"pattern_set_length","arguments":{"pattern":p,"rows":64}})
batch += cells
batch += [
 {"name":"song_set","arguments":{"name":"NEON CIPHER","bpm":150,"speed":3,"length":8,"loop_start":0,"channels":8}},
]
for i,p in enumerate(range(8)):
    batch.append({"name":"order_set","arguments":{"position":i,"pattern":p}})

with open('/workspace/compose_batch.json','w') as f:
    json.dump(batch,f,separators=(',',':'))
print('calls',len(batch),'cells',len(cells))
