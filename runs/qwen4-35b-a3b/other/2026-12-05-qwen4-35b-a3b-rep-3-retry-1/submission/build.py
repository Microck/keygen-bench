import sys, os, json, subprocess
sys.path.insert(0, '/workspace/work')
from bcall import run
from call import call
from an import load
import numpy as np

BPM = 150
SPEED = 6
BAR = 16

LET = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def N(name):
    return 49 + 12*(int(name[-1])-4) + LET[name[:-1]]

CH = {
 'Am': dict(root=N('A2'), type='min'),
 'F':  dict(root=N('F2'), type='maj'),
 'E':  dict(root=N('E2'), type='maj'),
 'G':  dict(root=N('G2'), type='maj'),
 'Dm': dict(root=N('D2'), type='min'),
 'C':  dict(root=N('C2'), type='maj'),
}

KICK,SNARE,HAT,OHAT,CLAP,CRASH,BASS,LEAD,ARP,PAD,STABM,STAB5,RISER,HARM = range(14)
CH_INSTR = {KICK:1, SNARE:2, HAT:3, OHAT:4, CLAP:5, CRASH:6, BASS:8, LEAD:9,
            ARP:10, PAD:11, STABM:12, STAB5:13, RISER:7, HARM:9}

AMP = dict(kick=0.62, snare=0.46, hat=0.26, ohat=0.24, clap=0.36, crash=0.30, bass=0.56,
           lead=0.42, arp=0.30, pad=0.26, stabm=0.40, stab5=0.36, riser=0.26, harm=0.28)
MIXSCALE = 0.64
MIX = {k: 16 + int(round(64*v*MIXSCALE)) for k, v in AMP.items()}
PAN = {1:128, 2:128, 3:104, 4:152, 5:128, 6:128, 7:128, 8:120, 9:112, 10:140, 11:128, 12:128, 13:128}
MIXSCALE = 1.0

BASS_PATS = {
 'a': [0,0,12,0, 0,0,12,0, 0,0,12,0, 0,12,7,12],
 'b': [0,12,0,12, 0,12,0,7, 0,12,0,12, 0,12,0,12],
 'c': [0,0,0,0, 12,0,0,7, 0,0,0,0, 12,0,7,12],
 'd': [0,0,7,0, 0,0,12,0, 0,0,7,0, 0,12,0,12],
}
ARP_MIN = [0,3,7,12, 15,12,7,3]
ARP_MAJ = [0,4,7,12, 16,12,7,4]

MOTIFS = {
 'm1': [(0,'A4',3),(3,'C5',1),(4,'E5',4),(8,'D5',2),(10,'C5',2),(12,'B4',2),(14,'A4',2),
        (16,'E5',3),(19,'D5',1),(20,'C5',4),(24,'A4',4),(28,'G4',2),(30,'A4',2)],
 'm2': [(0,'E5',2),(2,'D5',2),(4,'C5',3),(7,'D5',1),(8,'E5',4),(12,'G4',2),(14,'A4',2),
        (16,'C5',3),(19,'D5',1),(20,'E5',4),(24,'D5',2),(26,'C5',2),(28,'B4',4)],
 'm3': [(0,'A4',2),(2,'B4',2),(4,'C5',4),(8,'E5',3),(11,'D5',1),(12,'C5',4),
        (16,'D5',2),(18,'E5',2),(20,'G5',4),(24,'E5',4),(28,'D5',2),(30,'C5',2)],
 'm4': [(0,'E5',4),(4,'D5',2),(6,'C5',2),(8,'D5',4),(12,'E5',4),
        (16,'G5',4),(20,'E5',2),(22,'D5',2),(24,'C5',4),(28,'B4',4)],
 'm5': [(0,'C5',2),(2,'C5',2),(4,'D5',4),(8,'C5',2),(10,'A4',2),(12,'G4',4),
        (16,'A4',2),(18,'C5',2),(20,'D5',4),(24,'E5',4),(28,'D5',2),(30,'C5',2)],
}

class Pat:
    def __init__(self, rows):
        self.rows = rows
        self.cells = {}
    def put(self, row, ch, note=None, vol=None, inst=None, gain=1.0):
        if row < 0 or row >= self.rows: return
        if vol is not None and gain != 1.0:
            vol = 16 + int(round((vol - 16) * gain))
        self.cells[(row, ch)] = (note, vol, inst)
    def seq(self, ch, start, notes, vols=None, inst=None, step=1):
        for i, nt in enumerate(notes):
            if nt is None: continue
            v = vols[i] if vols else None
            self.put(start + i*step, ch, nt, v, inst)

# ---------------- arrangement ----------------
# each entry: (chords per bar, flags)
def build_section(name, chords, opts):
    """returns a Pat with rows = 16*len(chords)"""
    rows = BAR*len(chords)
    p = Pat(rows)
    G = opts.get('gain', 1.0)
    _put = p.put
    def put(row, ch, note=None, vol=None, inst=None):
        _put(row, ch, note, vol, inst, gain=G)
    dr = opts.get('drums', {})
    for bi, chname in enumerate(chords):
        base = bi*BAR
        c = CH[chname]
        root = c['root']
        # ---- bass ----
        bp = opts.get('bass')
        if bi % 2 == 1 and opts.get('bass_b'):
            bp = opts['bass_b']
        if bp:
            pat = BASS_PATS[bp]
            for i, off in enumerate(pat):
                if off is None: continue
                put(base+i, BASS, root+off, MIX['bass'])
        # ---- arp ----
        if opts.get('arp'):
            cyc = ARP_MIN if c['type'] == 'min' else ARP_MAJ
            aroot = root + 12
            for i in range(BAR):
                off = cyc[i % 8]
                v = MIX['arp'] + (6 if i % 4 == 0 else 0)
                put(base+i, ARP, aroot+off, v)
        # ---- stab ----
        if opts.get('stab'):
            kind = 'm' if c['type'] == 'min' else '5'
            ch = STABM if kind == 'm' else STAB5
            for i in opts['stab']:
                put(base+i, ch, root, MIX['stabm'] if kind == 'm' else MIX['stab5'])
        # ---- pad ----
        if opts.get('pad'):
            for i in opts['pad']:
                put(base+i, PAD, root+12, MIX['pad'])
        # ---- lead / harmony: 2-bar motif placed at the start of each 2-bar pair ----
        if opts.get('lead') and bi % 2 == 0:
            for (r, nt, ln) in MOTIFS[opts['lead']]:
                if base + r < rows:
                    put(base+r, LEAD, N(nt), MIX['lead'])
        if opts.get('harm') and bi % 2 == 0:
            for (r, nt, ln) in MOTIFS[opts['harm']]:
                if base + r < rows:
                    put(base+r, HARM, N(nt)-12, MIX['harm'])
        # ---- drums ----
        if bi % 2 == 1 and opts.get('drums_b'):
            dr = opts['drums_b']
        if opts.get('fill') and bi == len(chords)-1:
            dr = dict(dr)
            dr['snare'] = list(range(16))
            dr['hat'] = list(range(16))
        k = dr.get('kick', [])
        for i in k: put(base+i, KICK, 49, MIX['kick'])
        s = dr.get('snare', [])
        for i in s: put(base+i, SNARE, 49, MIX['snare'])
        h = dr.get('hat', [])
        for i in h: put(base+i, HAT, 49, MIX['hat'] + (8 if i % 4 == 0 else 0))
        o = dr.get('ohat', [])
        for i in o: put(base+i, OHAT, 49, MIX['ohat'])
        cl = dr.get('clap', [])
        for i in cl: put(base+i, CLAP, 49, MIX['clap'])
        cr = dr.get('crash', [])
        for i in cr: put(base+i, CRASH, 49, MIX['crash'])
        for i in opts.get('crash', []): put(i, CRASH, 49, MIX['crash'])
        rs = dr.get('riser', [])
        for i in rs: put(base+i, RISER, 49, MIX['riser'])
        if opts.get('riser_last') and bi == len(chords)-1:
            put(base, RISER, 49, MIX['riser'])
            for i in (0,4,8,12):
                put(base+i, KICK, 49, int(MIX['kick']*0.55))
            for i in range(0,16,2):
                put(base+i, HAT, 49, int(MIX['hat']*0.7))
    return p

FULL = dict(bass='a', arp=True, lead='m1',
            drums=dict(kick=[0,4,8,12], snare=[4,12], hat=list(range(0,16,2)),
                       ohat=[2,6,10,14], clap=[4,12]))
FULL2 = dict(bass='b', arp=True, lead='m2',
             drums=dict(kick=[0,4,8,12,14], snare=[4,12], hat=list(range(0,16,2)),
                        ohat=[2,6,10,14], clap=[4,12]))
BIG = dict(bass='a', arp=True, lead='m3', harm='m3',
           drums=dict(kick=[0,4,8,12], snare=[4,12], hat=list(range(16)),
                      ohat=[2,6,10,14], clap=[4,12]))
BREAK = dict(bass='c', arp=True, stab=[0,8], pad=[0,8],
             drums=dict(hat=list(range(0,16,4))))
INTRO = dict(arp=True, pad=[0,8], drums=dict(), riser_last=True)

SECTIONS = [
    ('hook',   ['Am','F'], dict(arp=True, pad=[0,8], gain=1.0, crash=[0],
             drums=dict(kick=[0,4,8,12], hat=list(range(0,16,2)), riser=[16]))),
    ('mainA',  ['Am','Am','F','G'], dict(FULL, crash=[0], fill=True, bass_b='d')),
    ('mainB',  ['Am','Am','F','G'], dict(FULL2, fill=True, bass_b='c')),
    ('mainC',  ['Am','Am','F','G'], dict(FULL, stab=[0,8], lead='m4', bass_b='b')),
    ('break',  ['Dm','Am','F','E'], dict(BREAK, crash=[0], gain=0.5)),
    ('build',  ['E','E'], dict(bass='c', arp=True, crash=[0], gain=0.85,
             drums=dict(snare=list(range(0,16,2)), hat=list(range(16)), riser=[0]))),
    ('climax1',['Am','Am','F','E'], dict(BIG, crash=[0], gain=1.12)),
    ('climax2',['Am','Am','F','G'], dict(BIG, bass='b', lead='m5', gain=1.12)),
    ('climax3',['Am','Am','F','E'], dict(BIG, lead='m1', gain=1.15)),
    ('mid',    ['Am','Am','F','G'], dict(FULL, stab=[0,4,8,12], lead='m2', fill=True, gain=0.88, bass_b='d')),
    ('mid2',   ['Am','Am','F','G'], dict(FULL2, stab=[0,8], lead='m5', gain=0.9)),
    ('break2', ['Dm','Am','F','E'], dict(BREAK, pad=[0,4,8,12], stab=[0,8], crash=[0], gain=0.5)),
    ('build2', ['E','E'], dict(bass='c', arp=True, crash=[0], gain=0.9,
             drums=dict(snare=list(range(0,16,2)), hat=list(range(16)), riser=[0]),
             drums_b=dict(snare=list(range(16)), hat=list(range(16)), clap=[0,4,8,12]))),
    ('final',  ['Am','Am','F','E'], dict(BIG, lead='m4', harm='m4', crash=[0], gain=1.10)),
    ('outro',  ['Am','Am'], dict(bass='c', arp=True, stab=[0], crash=[0],
             drums=dict(kick=[0,4,8,12], snare=[4,12], hat=list(range(0,16,2)),
                        ohat=[2,6,10,14]),
             drums_b=dict(kick=[0,8], snare=list(range(16)), hat=list(range(16)),
                          ohat=[2,6,10,14], crash=[12]))),
]

def main():
    calls = [{"name":"module_new","arguments":{"channels":14,"name":"KEYGEN TUNE"}}]
    instr_names = {1:'Kick',2:'Snare',3:'Hat',4:'OpenHat',5:'Clap',6:'Crash',7:'Riser',
                   8:'Bass',9:'Lead',10:'Arp',11:'Pad',12:'StabMin',13:'StabPow'}
    sample_files = {1:'kick',2:'snare',3:'hat',4:'ohat',5:'clap',6:'crash',7:'riser',
                    8:'bass',9:'lead',10:'arp',11:'pad',12:'stabm',13:'stab5'}
    for i in range(1, 14):
        calls.append({"name":"instrument_set","arguments":{"instrument":i,"name":instr_names[i]}})
        calls.append({"name":"sample_load","arguments":{"path":"/workspace/tune/samples/%s.wav"%sample_files[i],"instrument":i,"sample":0}})
        calls.append({"name":"sample_set","arguments":{"instrument":i,"sample":0,"panning":PAN[i]}})
    calls.append({"name":"song_set","arguments":{"name":"NEON CIRCUIT","bpm":BPM,"speed":SPEED,
                   "length":len(SECTIONS),"loop_start":0,"channels":14}})
    pat_index = []
    for si,(nm, chords, opts) in enumerate(SECTIONS):
        p = build_section(nm, chords, opts)
        rows = p.rows
        calls.append({"name":"pattern_set_length","arguments":{"pattern":si,"rows":rows}})
        calls.append({"name":"order_set","arguments":{"position":si,"pattern":si}})
        for (r,ch),(nt,vol,inst) in sorted(p.cells.items()):
            calls.append({"name":"pattern_set_cell","arguments":{"pattern":si,"row":r,"channel":ch,
                          "note":nt,"instrument":CH_INSTR[ch],"volume":max(1,min(80,int(round(vol*MIXSCALE))))}})
        pat_index.append((nm, rows))
    calls.append({"name":"module_save","arguments":{"path":"/workspace/tune/tune.xm","format":"xm"}})
    rc, errs = run(calls)
    print('build rc', rc, 'errors', errs[:5])
    for nm, rows in pat_index:
        print('  %-8s %d rows (%.1f bars)' % (nm, rows, rows/16))
    total = sum(r for _, r in pat_index)
    print('total rows', total, '=> %.1f s at %.1f ms/row' % (total*0.1, 1000*SPEED*2.5/BPM/1000))

if __name__ == '__main__':
    main()
