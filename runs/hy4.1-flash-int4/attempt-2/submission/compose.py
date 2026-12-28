import json, subprocess, os, sys, math

# ---- MIDI to FT2 note mapping (verified: note 49 = C4 = MIDI 60) ----
def nt(midi): return midi - 11

# Instruments (1-based)
I_LEAD, I_ARP, I_CHORD, I_BASS, I_KICK, I_SNARE, I_CLAP, I_HATC, I_HATO, I_CRASH, I_RISER, I_TOM = range(1,13)

# Channels (0-based)
C_LEAD, C_ARP, C_CH1, C_CH2, C_CH3, C_BASS, C_KICK, C_SNARE, C_CLAP, C_HATC, C_PERC, C_HARM = range(12)
PAN = {0:128, 1:56, 2:196, 3:76, 4:128, 5:128, 6:128, 7:120, 8:152, 9:176, 10:104, 11:128}

CHORDS = {
 'Am': [57,60,64], 'F': [53,57,60], 'G': [55,59,62], 'Em': [52,55,59],
 'Dm': [50,53,57], 'E7': [52,56,59,62],
}
BASSROOT = {'Am':45,'F':41,'G':43,'Em':40,'Dm':38,'E7':40}
ARPS = {
 'Am': [69,72,76,81,76,72], 'F': [65,69,72,77,72,69],
 'G': [67,71,74,79,74,71], 'Em': [64,67,71,76,71,67],
 'Dm': [62,65,69,74,69,65], 'E7': [64,68,71,74,76,74,71,68],
}
PROG_A = ['Am','F','G','Em']
PROG_B = ['Am','F','Dm','E7']

# Lead phrases: (row, MIDI note, length in rows)
LEAD_A = [
 (0,76,3),(3,81,3),(6,79,2),(8,76,4),(12,72,2),(14,74,2),
 (16,72,3),(19,77,3),(22,76,2),(24,72,4),(28,69,2),(30,72,2),
 (32,74,3),(35,79,3),(38,78,2),(40,74,4),(44,71,2),(46,74,2),
 (48,76,4),(52,79,2),(54,83,2),(56,81,2),(58,79,2),(60,76,4),
]
LEAD_B = [
 (0,81,4),(4,76,2),(6,72,2),(8,76,3),(11,81,3),(14,83,2),
 (16,84,4),(20,81,2),(22,77,2),(24,79,3),(27,77,3),(30,76,2),
 (32,74,3),(35,77,3),(38,81,2),(40,86,4),(44,84,2),(46,81,2),
 (48,80,2),(50,83,2),(52,86,4),(56,88,3),(59,86,2),(61,83,3),
]
# Ornamented A' (extra 16ths / trills)
LEAD_A2 = [
 (0,76,2),(2,79,1),(3,81,2),(5,83,1),(6,79,2),(8,76,3),(11,79,1),(12,72,2),(14,74,2),
 (16,72,2),(18,76,1),(19,77,2),(21,76,1),(22,76,2),(24,72,3),(27,76,1),(28,69,2),(30,72,2),
 (32,74,2),(34,78,1),(35,79,2),(37,79,1),(38,78,2),(40,74,3),(43,79,1),(44,71,2),(46,74,2),
 (48,76,2),(50,79,2),(52,83,2),(54,84,1),(56,81,2),(58,79,2),(60,76,4),
]

class Pat:
    def __init__(self):
        self.cells = {}
    def note(self, ch, row, midi, inst, vol, eff=0, param=0, tail=True):
        if row < 0 or row >= 64: return
        self.cells[(row,ch)] = (nt(midi) if midi is not None else 0, inst, vol, eff, param)
    def put(self, ch, row, note, inst, vol, eff=0, param=0):
        if row < 0 or row >= 64: return
        self.cells[(row,ch)] = (note, inst, vol, eff, param)
    def off(self, ch, row):
        if row < 0 or row >= 64: return
        if (row,ch) not in self.cells:
            self.cells[(row,ch)] = (97,0,0,0,0)
    def vol(self, ch, row, v):
        """volume-column automation on an active note (does not overwrite notes)"""
        if row < 0 or row >= 64: return
        cur = self.cells.get((row,ch))
        if cur is not None and cur[0] not in (0,97):
            return
        self.cells[(row,ch)] = (0,0,int(max(0,min(64,v))),8,PAN[ch])
    def note_with_len(self, ch, row, midi, inst, vol, length):
        self.note(ch, row, midi, inst, vol)
        # amplitude shaping via volume column
        if inst in (I_LEAD,):
            step = 4 if length >= 3 else 5
            floor = 30
        elif inst in (I_BASS,):
            step = 4
            floor = 24
        elif inst in (I_CHORD,):
            step = 6
            floor = 16
        else:
            step, floor = 0, 0
        if step:
            for k in range(1, length):
                self.vol(ch, row+k, max(floor, vol - step*k))
        end = row + length
        if end < 64 and (end,ch) not in self.cells:
            self.off(ch, end)

def pan_note(p, ch, row, midi, inst, vol):
    p.note(ch, row, midi, inst, vol, eff=8, param=PAN[ch])

def put_pan(p, ch, row, note, inst, vol):
    p.put(ch, row, note, inst, vol, eff=8, param=PAN[ch])

def add_chords(p, prog, mode, vol=24, stab_rows=(2,7,10,14), stab_len=2):
    """mode: 'sustain' (whole bar) or 'stabs'"""
    for bar, chname in enumerate(prog):
        chord = CHORDS[chname][:3]
        base = bar*16
        if mode == 'sustain':
            for v, note in enumerate(chord):
                pan_note(p, C_CH1+v, base, note, I_CHORD, vol)
                for dr, dv in ((5,-3),(9,-6),(12,-10)):
                    p.vol(C_CH1+v, base+dr, vol+dv)
                p.off(C_CH1+v, base+14)
        elif mode == 'stabs':
            for sr in stab_rows:
                r = base + sr
                for v, note in enumerate(chord):
                    pan_note(p, C_CH1+v, r, note, I_CHORD, vol)
                    for k in range(1, stab_len):
                        p.vol(C_CH1+v, r+k, max(12, vol - 9*k))
                    p.off(C_CH1+v, r+stab_len)
        elif mode == 'half':
            for sr in (0,8):
                r = base + sr
                for v, note in enumerate(chord):
                    pan_note(p, C_CH1+v, r, note, I_CHORD, vol)
                    for dr, dv in ((2,-4),(4,-8)):
                        p.vol(C_CH1+v, r+dr, max(12,vol+dv))
                    p.off(C_CH1+v, r+6)

def add_bass(p, prog, vol=46, style='drive'):
    for bar, chname in enumerate(prog):
        root = BASSROOT[chname]
        b = bar*16
        if style == 'long':
            p.note(C_BASS, b, root, I_BASS, vol)
            for dr, dv in ((3,-3),(6,-6),(9,-9),(12,-12)):
                p.vol(C_BASS, b+dr, vol+dv)
            p.off(C_BASS, b+14)
        else:
            seq = [(0,root,3),(3,root,2),(5,root+12,1),(6,root+7,2),
                   (8,root,3),(11,root,2),(13,root+12,1),(14,root+7,2)]
            if chname == 'E7':
                seq[-1] = (14,45-1,2)  # G#2 -> A2 approach
            for dr, note, ln in seq:
                p.note_with_len(C_BASS, b+dr, note, I_BASS, vol, ln)

def add_arp(p, prog, style='full', vol=30):
    for bar, chname in enumerate(prog):
        arp = ARPS[chname]
        b = bar*16
        if style == 'full':
            for r in range(16):
                note = arp[r % len(arp)]
                v = vol + (5 if r%4==0 else -4 if r%4==2 else 0)
                pan_note(p, C_ARP, b+r, note, I_ARP, v)
        elif style == 'half':
            for r in range(0,16,2):
                note = arp[(r//2) % len(arp)]
                pan_note(p, C_ARP, b+r, note, I_ARP, vol)
        elif style == 'rise':
            for r in range(16):
                note = arp[r % len(arp)] + (12 if r>=12 else 0)
                v = int(24 + 30*(bar*16+r)/63)
                pan_note(p, C_ARP, b+r, note, I_ARP, v)

def add_drums(p, style='full', fill=False, crash=False, start_snare=0, volscale=1.0):
    kv = int(50*volscale); sv = int(46*volscale); cv = int(30*volscale)
    hc = int(34*volscale); ho = int(28*volscale)
    for bar in range(4):
        b = bar*16
        # kick pattern
        if style in ('full','climax','build'):
            kicks = [0,6,8,14]
            if style=='build' and bar==3: kicks = [0,4,8,12,14]
        elif style == 'intro':
            kicks = [0,8] if bar<2 else [0,6,8,14]
        elif style == 'break':
            kicks = [0] if bar%2==0 else []
        for r in kicks:
            put_pan(p, C_KICK, b+r, 48, I_KICK, kv)
        # snare / clap
        if style not in ('break',):
            if b >= start_snare or style == 'full':
                for r in (4,12):
                    put_pan(p, C_SNARE, b+r, 48, I_SNARE, sv)
                    put_pan(p, C_CLAP, b+r, 48, I_CLAP, cv)
                if style=='climax':
                    put_pan(p, C_SNARE, b+15, 48, I_SNARE, int(sv*0.45))
        # hats
        if style == 'break':
            for r in (0,4,8,12):
                put_pan(p, C_HATC, b+r, 48, I_HATC, int(20*volscale))
        else:
            for r in range(0,16,2):
                put_pan(p, C_HATC, b+r, 48, I_HATC, hc if r%4==0 else int(hc*0.75))
            for r in (3,7,11,15):
                put_pan(p, C_HATC, b+r, 48, I_HATC, int(24*volscale))
            if style in ('full','climax') and bar in (1,3):
                p.put(C_PERC, b+14, 48, I_HATO, ho)
                p.off(C_HATC, b+14)
        if crash and bar==0:
            put_pan(p, C_PERC, 0, 48, I_CRASH, 38)
    if fill:
        # 16th tom roll across last bar
        notes = [48,48,46,46,44,44,42,42]
        for i, nn in enumerate(notes):
            r = 48 + i*2
            v = 31 + i*2
            put_pan(p, C_PERC, r, nn, I_TOM, v)
        put_pan(p, C_SNARE, 62, 48, I_SNARE, 42)
        put_pan(p, C_SNARE, 63, 48, I_SNARE, 50)
        put_pan(p, C_KICK, 60, 48, I_KICK, 50)
        put_pan(p, C_KICK, 62, 48, I_KICK, 50)

def add_lead(p, phrase, vol=50, transpose=0, harmony=False, hvol=28):
    for r, midi, ln in phrase:
        m = midi + transpose
        p.note_with_len(C_LEAD, r, m, I_LEAD, vol, ln)
        if harmony:
            p.note_with_len(C_HARM, r, m-12, I_LEAD, hvol, ln)

def build_patterns():
    pats = []
    # 0: Intro A
    p = Pat(); prog = PROG_A
    add_chords(p, prog, 'sustain', vol=24)
    add_arp(p, prog, 'half', vol=30)
    add_drums(p, 'intro', start_snare=16, volscale=0.82)
    add_bass(p, prog, vol=40, style='long')
    # lead teaser in bar 4
    for r, midi, ln in [(48,76,2),(50,79,2),(52,81,2),(54,79,2),(56,76,4),(60,74,4)]:
        p.note_with_len(C_LEAD, r, midi, I_LEAD, 42, ln)
    pats.append(p)

    # 1: Intro B
    p = Pat(); prog = PROG_B
    add_chords(p, prog, 'half', vol=24)
    add_arp(p, prog, 'full', vol=32)
    add_drums(p, 'full', volscale=0.9)
    add_bass(p, prog, vol=42)
    add_lead(p, LEAD_B, vol=44)
    pats.append(p)

    # 2: Main A
    p = Pat(); prog = PROG_A
    add_chords(p, prog, 'stabs', vol=26, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=34)
    add_drums(p, 'full', crash=True)
    add_bass(p, prog, vol=42)
    add_lead(p, LEAD_A, vol=56)
    pats.append(p)

    # 3: Main B
    p = Pat(); prog = PROG_B
    add_chords(p, prog, 'stabs', vol=26, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=34)
    add_drums(p, 'full', fill=True)
    add_bass(p, prog, vol=42)
    add_lead(p, LEAD_B, vol=56)
    pats.append(p)

    # 4: Main A' (ornamented)
    p = Pat(); prog = PROG_A
    add_chords(p, prog, 'stabs', vol=26, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=34)
    add_drums(p, 'full')
    add_bass(p, prog, vol=42)
    add_lead(p, LEAD_A2, vol=56)
    pats.append(p)

    # 5: Main B' (variation + fill)
    p = Pat(); prog = PROG_B
    add_chords(p, prog, 'stabs', vol=26, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=34)
    add_drums(p, 'full', fill=True)
    add_bass(p, prog, vol=42)
    lb2 = [(r, (m+12 if r>=32 else m), ln) for (r,m,ln) in LEAD_B]
    add_lead(p, lb2, vol=50)
    pats.append(p)

    # 6: Break
    p = Pat(); prog = PROG_A
    add_chords(p, prog, 'sustain', vol=26)
    add_arp(p, prog, 'half', vol=24)
    add_drums(p, 'break')
    add_bass(p, prog, vol=38, style='long')
    # sparse counter-melody on harmony channel
    for r, midi, ln in [(8,81,4),(12,79,4),(24,77,4),(28,72,4),(40,79,4),(44,74,4),(56,76,4),(60,83,4)]:
        p.note_with_len(C_HARM, r, midi, I_CHORD, 30, ln)
    pats.append(p)

    # 7: Build
    p = Pat(); prog = PROG_B
    add_chords(p, prog, 'stabs', vol=26, stab_rows=(0,6,12), stab_len=3)
    add_arp(p, prog, 'rise', vol=28)
    add_drums(p, 'build', volscale=0.92)
    add_bass(p, prog, vol=42)
    # snare roll 16ths with crescendo
    for r in range(32,64):
        v = int(20 + 36*(r-32)/31)
        put_pan(p, C_SNARE, r, 48, I_SNARE, v)
        if r%4==2: put_pan(p, C_CLAP, r, 48, I_CLAP, int(v*0.5))
    # riser FX
    p.note(C_PERC, 0, 48, I_RISER, 34)
    # lead pickup in bar 4
    for r, midi, ln in [(48,76,2),(50,79,2),(52,80,2),(54,83,2),(56,86,2),(58,88,2),(60,90,4)]:
        p.note_with_len(C_LEAD, r, midi, I_LEAD, 50, ln)
    pats.append(p)

    # 8: Climax A
    p = Pat(); prog = PROG_A
    add_chords(p, prog, 'stabs', vol=28, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=36)
    add_drums(p, 'climax', crash=True)
    add_bass(p, prog, vol=46)
    add_lead(p, LEAD_A, vol=60, harmony=True, hvol=32)
    pats.append(p)

    # 9: Climax B
    p = Pat(); prog = PROG_B
    add_chords(p, prog, 'stabs', vol=28, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=36)
    add_drums(p, 'climax', fill=True)
    add_bass(p, prog, vol=46)
    add_lead(p, LEAD_B, vol=60, harmony=True, hvol=32)
    pats.append(p)

    # 10: Reprise A
    p = Pat(); prog = PROG_A
    add_chords(p, prog, 'stabs', vol=26, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=34)
    add_drums(p, 'full')
    add_bass(p, prog, vol=42)
    add_lead(p, LEAD_A2, vol=56)
    pats.append(p)

    # 11: Outro / loop transition
    p = Pat(); prog = PROG_B
    add_chords(p, prog, 'stabs', vol=26, stab_rows=(2,7,10,14), stab_len=2)
    add_arp(p, prog, 'full', vol=34)
    add_drums(p, 'full', fill=True)
    add_bass(p, prog, vol=42)
    add_lead(p, LEAD_B, vol=56)
    # clean loop tail: stop all voices at row 62 (last rendered rows 62..63 are quiet)
    for key in list(p.cells.keys()):
        if key[0] >= 62:
            del p.cells[key]
    for ch in range(12):
        p.off(ch, 62)
    pats.append(p)
    return pats

def main():
    b64 = {name: open(f'/workspace/work/samples/{name}.b64').read() for name in
           ['lead','arp','chord','bass','kick','snare','clap','hat_c','hat_o','crash','riser','tom']}
    # Instrument config: (name, sample, relnote, loop_start, loop_len)
    insts = [
      ('LEAD',  'lead',  12, 2600, 2940),
      ('ARP',   'arp',   12, 0,    0),
      ('CHORD', 'chord', 12, 2000, 2940),
      ('BASS',  'bass',  24, 2200, 3707),
      ('KICK',  'kick',  24, 0,    0),
      ('SNARE', 'snare', 24, 0,    0),
      ('CLAP',  'clap',  24, 0,    0),
      ('HAT-C', 'hat_c', 24, 0,    0),
      ('HAT-O', 'hat_o', 24, 0,    0),
      ('CRASH', 'crash', 24, 0,    0),
      ('RISER', 'riser', 24, 0,    0),
      ('TOM',   'tom',   24, 0,    0),
    ]
    calls = [
      {"name":"module_new","arguments":{"channels":12,"name":"KEYGEN // A-MINOR"}},
      {"name":"song_set","arguments":{"bpm":148,"speed":6,"length":12,"loop_start":0}},
    ]
    for i in range(12):
        calls.append({"name":"order_set","arguments":{"position":i,"pattern":i}})
    for idx, (name, smp, rn, ls, ll) in enumerate(insts, start=1):
        calls.append({"name":"sample_create_from_pcm","arguments":{
            "instrument":idx,"sample":0,"pcm":b64[smp],"encoding":"int16","name":name}})
        flags = 17 if ll > 0 else 16
        calls.append({"name":"sample_set","arguments":{
            "instrument":idx,"sample":0,"name":name,"volume":64,"panning":128,
            "relative_note":rn,"flags":flags,"loop_start":ls,"loop_length":ll}})
        calls.append({"name":"instrument_set","arguments":{"instrument":idx,"name":name}})
    pats = build_patterns()
    ncells = 0
    for pi, pat in enumerate(pats):
        calls.append({"name":"pattern_set_length","arguments":{"pattern":pi,"rows":64}})
        for (row,ch),(note,inst,vol,eff,param) in sorted(pat.cells.items()):
            calls.append({"name":"pattern_set_cell","arguments":{
                "pattern":pi,"row":row,"channel":ch,"note":note,
                "instrument":inst,"volume":vol,"effect":eff,"effect_param":param}})
            ncells += 1
    calls.append({"name":"module_save","arguments":{"path":"/workspace/submission/tune.xm","format":"xm"}})
    calls.append({"name":"module_render","arguments":{"path":"/workspace/work/preview.wav","rate":44100,"bits":16,"loops":1}})
    print('total calls',len(calls),'cells',ncells)
    open('/workspace/work/assemble.json','w').write(json.dumps(calls))
    r = subprocess.run(['ft2','batch','/workspace/work/assemble.json'],capture_output=True,text=True)
    errs = [l for l in r.stdout.splitlines() if '"isError": true' in l]
    print('exit',r.returncode,'errors',len(errs))
    if errs: print('\n'.join(errs[:10]))
    print(r.stdout[-400:])

if __name__ == '__main__': main()
