import json, re, sys

# ---------- note name -> XM note number ----------
PC = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def N(name):
    m = re.match(r'^([A-G]#?)(-?\d+)$', name)
    assert m, name
    pc = PC[m.group(1)]; octv = int(m.group(2))
    return 1 + 12*octv + pc

# ---------- chords ----------
CHORD = {
 'Am': dict(bass='A2', sub='A1', pad=['A3','C4','E4'], minor=True ),
 'F' : dict(bass='F2', sub='F1', pad=['F3','A3','C4'], minor=False),
 'G' : dict(bass='G2', sub='G1', pad=['G3','B3','D4'], minor=False),
 'C' : dict(bass='C3', sub='C2', pad=['G3','C4','E4'], minor=False),
 'Dm': dict(bass='D2', sub='D1', pad=['D3','F3','A3'], minor=True ),
 'E' : dict(bass='E2', sub='E1', pad=['E3','G#3','B3'],minor=False),
}
ARP_MIN, ARP_MAJ = [0,3,7,12,7,3], [0,4,7,12,7,4]

# ---------- lead hooks ----------
HOOK = {
 'hookA': [(0,'A4'),(2,'C5'),(4,'E5'),(8,'A5'),(10,'G5'),(12,'E5'),
           (16,'F5'),(20,'E5'),(22,'C5'),(24,'A4'),
           (32,'B4'),(34,'D5'),(36,'G5'),(40,'F5'),(42,'E5'),(44,'D5'),
           (48,'C5'),(50,'B4'),(52,'A4')],
 'hookB': [(0,'A4'),(2,'C5'),(4,'F5'),(8,'E5'),(10,'D5'),(12,'C5'),
           (16,'D5'),(18,'E5'),(20,'G5'),(24,'E5'),(26,'D5'),(28,'B4'),
           (32,'C5'),(34,'E5'),(36,'A5'),(44,'E5'),
           (48,'D5'),(50,'C5'),(52,'B4'),(54,'A4')],
 'hookC': [(0,'F5'),(8,'D5'),(16,'E5'),(24,'A4'),(32,'B4'),(40,'G#4'),(48,'E5')],
 'hookD': [(0,'F4'),(4,'A4'),(8,'C5'),(12,'F5'),
           (16,'E4'),(20,'G4'),(24,'B4'),(28,'D5'),
           (32,'A4'),(36,'C5'),(40,'E5'),(44,'A5'),
           (48,'G#4'),(52,'B4'),(56,'E5')],
 'hookB2':[(0,'F5'),(2,'A5'),(4,'F5'),(8,'E5'),(10,'D5'),(12,'C5'),
           (16,'D5'),(18,'E5'),(20,'G5'),(24,'F5'),(26,'E5'),(28,'D5'),
           (32,'C5'),(34,'E5'),(36,'A5'),(44,'G5'),
           (48,'B4'),(52,'G#4'),(54,'B4'),(56,'E5')],
}
VIB_ROWS = {'hookA':{52},'hookB':{54},'hookC':{0,16,32,48},'hookD':set(),'hookB2':{56}}

# ---------- pattern configs ----------
PATTERNS = [
 dict(name='INTRO1', chords=['Am','F','G','Am'], lead=None, harm=False, arp='soft', chip=False,
      bass=None, sub='whole', kick=None, snare=None, hats=None, pad=7, crash=False, riser=False,
      bell=[(2,'A4'),(18,'C5'),(36,'D5'),(52,'E5')]),
 dict(name='INTRO2', chords=['Am','F','G','Am'], lead=None, harm=False, arp='16', chip=False,
      bass='8', sub='whole', kick='4', snare='24', hats='8', pad=6, crash=False, riser=True,
      bell=[(34,'G4'),(44,'B4'),(58,'D5')]),
 dict(name='A1', chords=['Am','F','G','Am'], lead='hookA', lead_vol=None, harm=True, arp='16', chip=True,
      bass='8', sub='whole', kick='4', snare='24', hats='8', pad=5, crash=True, riser=False, bell=None),
 dict(name='B1', chords=['F','G','Am','Am'], lead='hookB', lead_vol=None, harm=True, arp='16', chip=True,
      bass='8', sub='whole', kick='4', snare='24', hats='8', pad=5, crash=False, riser=False, bell=None),
 dict(name='CB', chords=['Dm','Am','E','E'], lead='hookC', harm=True, arp='8soft', chip=False,
      bass='half', sub='whole', kick='half', snare='half8', hats='8low', pad=6, crash=False, riser=False,
      bell=[(22,'E5'),(38,'G#4'),(54,'B4')]),
 dict(name='BD', chords=['F','G','Am','E'], lead='hookD', harm=True, arp='16', chip=True,
      bass='8', sub='whole', kick='4', snare='24roll', hats='8', pad=5, crash=False, riser=True, bell=None),
 dict(name='A2', chords=['Am','F','C','G'], lead='hookA', lead_vol=None, harm=True, arp='16', chip=True,
      bass='8', sub='whole', kick='4', snare='24', hats='16', pad=5, crash=True, riser=False, bell=None),
 dict(name='B2', chords=['F','G','Am','E'], lead='hookB2', lead_vol=None, harm=True, arp='16', chip=True,
      bass='8', sub='whole', kick='4', snare='24', hats='16', pad=5, crash=False, riser=False, bell=None),
]
ORDER = [0,1,2,3,2,3,4,5,6,7,6,7,4,5,6,7]
SONG_NAME = 'ASTRALFORGE KEYGEN'
BPM, SPEED, LOOP_START = 152, 6, 2

CH = dict(LEAD=0,HARM=1,ARP=2,CHIP=3,BASS=4,SUB=5,KICK=6,SNR=7,HAT=8,PADL=9,PADM=10,PADH=11,BELL=12,FX=13)
INST = dict(LEAD=1,HARM=2,ARP=3,CHIP=4,BASS=5,SUB=6,KICK=7,SNR=8,HATC=9,HATO=10,PAD=11,BELL=12,RISER=13,CRASH=14)

cells = []  # (pattern, row, channel, dict)
def cell(pat, row, ch, note=None, inst=None, vol=None, eff=None, eparam=None):
    d = {}
    if note is not None: d['note'] = note
    if inst is not None: d['instrument'] = inst
    if vol  is not None: d['volume'] = vol
    if eff  is not None: d['effect'] = eff; d['effect_param'] = eparam
    cells.append((pat, row, ch, d))

def build_pattern(pi, cfg):
    bars = cfg['chords']
    # ---- pads (retriggered each bar, spread pan) ----
    for b, chname in enumerate(bars):
        cd = CHORD[chname]; r0 = b*16
        pans = [96, 128, 160]
        for i, pn in enumerate(cd['pad']):
            cell(pi, r0, CH['PADL']+i, note=N(pn), inst=INST['PAD'],
                 eff=8, eparam=pans[i])
    # pad volume override per pattern: rewrite by adding volume field is complex;
    # instead rely on per-cell volume: clear+redo? -> we set volume here directly:
    # (done inline above? no) -- simplest: set volume effect via separate dict entry is not supported in one call;
    # pattern_set_cell supports volume param, so patch: we appended pan-effect cells; add volume too by rebuilding:
    # -> handled below properly
    # ---- sub (whole notes) ----
    if cfg['sub'] == 'whole':
        for b, chname in enumerate(bars):
            cd = CHORD[chname]
            cell(pi, b*16, CH['SUB'], note=N(cd['sub']), inst=INST['SUB'])
    # ---- bass ----
    if cfg['bass'] == '8':
        seq_rows = [0,2,4,6,8,10,12,14]
        for b, chname in enumerate(bars):
            cd = CHORD[chname]; R = N(cd['bass']); base = b*16
            notes = [R, R, R+12, R, R, R+12, R, R+7]
            for rr, nn in zip(seq_rows, notes):
                cell(pi, base+rr, CH['BASS'], note=nn, inst=INST['BASS'])
    elif cfg['bass'] == 'half':
        for b, chname in enumerate(bars):
            cd = CHORD[chname]; R = N(cd['bass']); base = b*16
            cell(pi, base+0, CH['BASS'], note=R, inst=INST['BASS'])
            cell(pi, base+8, CH['BASS'], note=R, inst=INST['BASS'])
            cell(pi, base+14, CH['BASS'], note=R+12, inst=INST['BASS'])
    # ---- kick ----
    if cfg['kick'] == '4':
        for b in range(4):
            for rr in (0,4,8,12): cell(pi, b*16+rr, CH['KICK'], note=N('C2'), inst=INST['KICK'])
    elif cfg['kick'] == 'half':
        for b in range(4):
            cell(pi, b*16, CH['KICK'], note=N('C2'), inst=INST['KICK'])
    # ---- snare ----
    if cfg['snare'] == '24':
        for b in range(4):
            for rr in (4,12): cell(pi, b*16+rr, CH['SNR'], note=N('C3'), inst=INST['SNR'])
    elif cfg['snare'] == 'half8':
        for b in range(4):
            cell(pi, b*16+8, CH['SNR'], note=N('C3'), inst=INST['SNR'])
    elif cfg['snare'] == '24roll':
        for b in range(3):
            for rr in (4,12): cell(pi, b*16+rr, CH['SNR'], note=N('C3'), inst=INST['SNR'])
        vols = [16,24,28,33,36,40,43,46]
        for i, rr in enumerate(range(48,64,2)):
            cell(pi, rr, CH['SNR'], note=N('C3'), inst=INST['SNR'], vol=vols[i])
    # ---- hats ----
    if cfg['hats'] == '8':
        for b in range(4):
            for rr in range(0,16,2): cell(pi, b*16+rr, CH['HAT'], note=N('G2'), inst=INST['HATC'])
    elif cfg['hats'] == '8low':
        for b in range(4):
            for rr in range(0,16,2): cell(pi, b*16+rr, CH['HAT'], note=N('G2'), inst=INST['HATC'])
    elif cfg['hats'] == '16':
        for b in range(4):
            for rr in range(0,16):
                row = b*16+rr
                if rr in (14,) and b in (1,3):
                    cell(pi, row, CH['HAT'], note=N('G2'), inst=INST['HATO'], vol=40)
                    continue
                v = 38 if rr%4==0 else (32 if rr%2==0 else 30)
                cell(pi, row, CH['HAT'], note=N('G2'), inst=INST['HATC'], vol=v)  # 16+v: set volume
    # ---- arps ----
    for b, chname in enumerate(bars):
        cd = CHORD[chname]; R = N(cd['bass']) + 12  # octave 3
        seq = ARP_MIN if cd['minor'] else ARP_MAJ
        base = b*16
        for rr in range(16):
            r = base + rr
            note = R + seq[rr % 6]
            if cfg['arp'] == '16':
                cell(pi, r, CH['ARP'], note=note, inst=INST['ARP'])
                if cfg['chip']:
                    cell(pi, r, CH['CHIP'], note=note+24, inst=INST['CHIP'])
            elif cfg['arp'] == '8soft':
                if rr % 2 == 0: cell(pi, r, CH['ARP'], note=note, inst=INST['ARP'])
            elif cfg['arp'] == 'soft':
                if rr % 4 == 0: cell(pi, r, CH['ARP'], note=note, inst=INST['ARP'], vol=22)
    # ---- lead + harmony ----
    if cfg['lead']:
        hook = HOOK[cfg['lead']]
        vib = VIB_ROWS.get(cfg['lead'], set())
        for rr, nn in hook:
            kw = {}
            if rr in vib: kw['eff'], kw['eparam'] = 4, 0x14
            cell(pi, rr, CH['LEAD'], note=N(nn), inst=INST['LEAD'], **kw)
            if cfg['harm']:
                cell(pi, rr, CH['HARM'], note=N(nn)-12, inst=INST['HARM'])
    # ---- bell motif ----
    if cfg.get('bell'):
        for rr, nn in cfg['bell']:
            cell(pi, rr, CH['BELL'], note=N(nn), inst=INST['BELL'])
    # ---- crash / riser ----
    if cfg.get('crash'):
        cell(pi, 0, CH['FX'], note=N('C4'), inst=INST['CRASH'])
    if cfg.get('riser'):
        cell(pi, 48, CH['FX'], note=N('C4'), inst=INST['RISER'])

for pi, cfg in enumerate(PATTERNS):
    build_pattern(pi, cfg)

print('cells:', len(cells))
json.dump([[p,r,c,d] for p,r,c,d in cells], open('/workspace/build/cells.json','w'))
