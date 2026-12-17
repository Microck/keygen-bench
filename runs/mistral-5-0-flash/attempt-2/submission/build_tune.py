import json, subprocess, os, sys
import os
W=os.path.join(os.path.dirname(os.path.abspath(__file__)),'samples')+os.sep
OUT_XM=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tune.xm')

def batch(calls, tag='b'):
    data=[{"name":t,"arguments":a} for t,a in calls]
    p=W+f'batch_{tag}.json'
    with open(p,'w') as f: json.dump(data,f)
    r=subprocess.run(['ft2','batch',p],capture_output=True,text=True)
    if r.returncode!=0:
        print('BATCH FAIL',tag,r.stdout[-4000:],r.stderr[-4000:]); sys.exit(1)
    out=r.stdout
    if '"isError": true' in out:
        import re
        errs=re.findall(r'\{"content\": \[\{"type": "text", "text": "(.*?)"\}\], "isError": true\}', out)
        errs2=re.findall(r'"text": "([^"]{0,120})"\}\], "isError": true', out)
        print('BATCH ERROR',tag,'errors:',errs2[:5])
        # find index of failing call
        idx=out.find('"isError": true')
        print('context:',out[max(0,idx-300):idx+50])
        sys.exit(1)
    return out

NAMES={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
def note(name):
    name=name.replace('-','')
    if len(name)>2 and name[1]=='#':
        p=name[:2]; octv=int(name[2:])
    else:
        p=name[:1]; octv=int(name[1:])
    return 12*(octv+1)+NAMES[p]+1   # engine note = MIDI+1 (verified: engine 70 = 440 Hz)
assert note('C4')==61 and note('A4')==70 and note('C2')==37 and note('A2')==46, [note('C4'),note('A4'),note('C2'),note('A2')]

# ---------------- composition ----------------
BPM=140; SPEED=6; ROWS=32; NCH=12
# sections: list of (pattern_index, name)
# We'll build 12 patterns of 32 rows = 12 bars of 4/4 at 140bpm (1 bar = 32 rows * 6 ticks * 2.5/140 = 3.4286s? no)
# row duration = speed*2.5/bpm = 6*2.5/140 = 0.10714 s ; 32 rows = 3.4286 s per pattern (that's 2 bars of 4/4 at 140)
# Actually a 4/4 bar at 140bpm = 4*60/140 = 1.714s = 16 rows. So 32 rows = 2 bars.

CH = dict(kick=0, snare=1, hat=2, ohat=3, clap=3, bass=4, sub=5, lead=6, arp=7, pad0=8, pad1=9, pad2=10, stab=8, fx=11)

# instrument numbers
I = dict(kick=1, snare=2, hat=3, ohat=4, clap=5, bass=6, sub=7, lead=8, pluck=9, pad=10, stab=11, bell=12, riser=13, impact=14)

def build():
    calls=[("module_new",{"channels":NCH,"name":"NEON KEYGEN"})]
    calls.append(("song_set",{"name":"NEON KEYGEN","bpm":BPM,"speed":SPEED,"length":1,"loop_start":0,"channels":NCH}))
    # samples
    sample_files=[('m_kick.wav',I['kick'],'Kick'),('m_snare.wav',I['snare'],'Snare'),('m_hat.wav',I['hat'],'Hat'),
                  ('m_openhat.wav',I['ohat'],'OpenHat'),('m_clap.wav',I['clap'],'Clap'),('n_bass.wav',I['bass'],'Bass'),
                  ('n_sub.wav',I['sub'],'Sub'),('n_lead.wav',I['lead'],'Lead'),('n_pluck.wav',I['pluck'],'Pluck'),
                  ('n_pad.wav',I['pad'],'Pad'),('n_stab.wav',I['stab'],'Stab'),('n_bell.wav',I['bell'],'Bell'),
                  ('m_riser.wav',I['riser'],'Riser'),('m_impact.wav',I['impact'],'Impact')]
    for fn,ins,nm in sample_files:
        calls.append(("sample_load",{"path":W+fn,"instrument":ins,"sample":0}))
        calls.append(("instrument_set",{"instrument":ins,"name":nm}))
    # sample settings: drums one-shot, tonal looped where useful
    looped={I['bass'],I['sub'],I['lead'],I['pluck'],I['pad'],I['stab'],I['bell']}
    pans={I['kick']:128,I['snare']:128,I['hat']:176,I['ohat']:196,I['clap']:104,I['bass']:128,I['sub']:128,
          I['lead']:140,I['pluck']:80,I['pad']:128,I['stab']:128,I['bell']:180,I['riser']:128,I['impact']:128}
    vols={I['kick']:60,I['snare']:54,I['hat']:32,I['ohat']:28,I['clap']:44,I['bass']:62,I['sub']:46,
          I['lead']:50,I['pluck']:32,I['pad']:28,I['stab']:42,I['bell']:36,I['riser']:38,I['impact']:40}
    rel={}
    for fn,ins,nm in sample_files:
        rn=rel.get(ins,0)
        if ins in looped:
            calls.append(("sample_set",{"instrument":ins,"sample":0,"name":nm,"volume":vols[ins],"panning":pans[ins],
                                        "flags":1,"loop_start":0,"loop_length":8192,"relative_note":rn,"finetune":0}))
        else:
            calls.append(("sample_set",{"instrument":ins,"sample":0,"name":nm,"volume":vols[ins],"panning":pans[ins],
                                        "flags":0,"relative_note":rn,"finetune":0}))
    for p in range(14):
        calls.append(("pattern_set_length",{"pattern":p,"rows":ROWS}))
        calls.append(("pattern_clear",{"pattern":p}))
    batch(calls,'init')
    return

if __name__=='__main__':
    build()
    print('init ok')

# ---------------- music data ----------------
# Key: A minor.  Chord progression (2 bars each = 32 rows):
#   Am | F | C | G  (i - VI - III - VII)  classic keygen drive
# Sections (each pattern = 32 rows = 2 bars):
#  0 INTRO A   (pad + arp, no drums)
#  1 INTRO B   (+ hats, bass enters)
#  2 VERSE A   (full drums, bass, arp)
#  3 VERSE B   (+ lead melody)
#  4 CHORUS A  (lead + stabs, open hats)
#  5 CHORUS B  (variation)
#  6 BREAK     (pad + bell, drums out)
#  7 BUILD     (riser, snare roll)
#  8 DROP A    (everything)
#  9 DROP B    (variation, lead octave up)
# 10 OUTRO A   (thin out)
# 11 OUTRO B   (loop back to intro)
# Chord per pattern (root, quality)
PROG = {
 0:('A','min'), 1:('F','maj'), 2:('C','maj'), 3:('G','maj'),
 4:('A','min'), 5:('F','maj'), 6:('C','maj'), 7:('G','maj'),
 8:('A','min'), 9:('F','maj'),10:('C','maj'),11:('G','maj'),
}
# triad intervals
QUAL={'min':[0,3,7],'maj':[0,4,7],'min7':[0,3,7,10],'maj7':[0,4,7,11],'sus':[0,5,7]}
ROOTPC={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
PCNAME={v:k for k,v in ROOTPC.items()}

def chord_notes(root, qual, octv):
    base=12*(octv+1)+ROOTPC[root]+1
    return [base+i for i in QUAL[qual]]

# ---------- pattern content generators ----------
def put(calls, pat, row, ch, nt=None, ins=None, vol=None, fx=None, fxp=None):
    a={"pattern":pat,"row":row,"channel":ch}
    if nt is not None: a["note"]=max(1,min(96,int(nt)))
    if ins is not None: a["instrument"]=ins
    if vol is not None: a["volume"]=vol
    if fx is not None: a["effect"]=fx
    if fxp is not None: a["effect_param"]=fxp
    calls.append(("pattern_set_cell",a))

def gen_pattern(pat, section):
    """Return list of calls for one pattern."""
    calls=[]
    root,qual=PROG[pat]
    # ---- drums ----
    if section in ('introA',):
        pass
    elif section in ('introB',):
        for r in range(0,ROWS,4):
            put(calls,pat,r,CH['hat'],49,I['hat'],vol=40)
        for r in (0,16):
            put(calls,pat,r,CH['kick'],49,I['kick'])
    elif section in ('verseA','verseB','chorusA','chorusB','dropA','dropB','outroA'):
        # kick: four-on-floor with syncopation
        kicks=[0,6,8,14,16,22,24,30] if section in ('chorusA','chorusB','dropA','dropB') else [0,8,16,24]
        if section in ('dropA','dropB'):
            kicks=[0,3,8,11,16,19,24,27]
        for r in kicks:
            put(calls,pat,r,CH['kick'],49,I['kick'])
        # snare on 8 and 24 (backbeat), plus ghost notes
        for r in (8,24):
            put(calls,pat,r,CH['snare'],49,I['snare'])
        if section in ('chorusA','chorusB','dropA','dropB'):
            for r in (14,30):
                put(calls,pat,r,CH['snare'],49,I['snare'],vol=52)
            put(calls,pat,31,CH['snare'],49,I['snare'],vol=44)
        if section in ('verseB','chorusB','dropB'):
            put(calls,pat,12,CH['clap'],49,I['clap'])
            put(calls,pat,28,CH['clap'],49,I['clap'])
        # hats: 8ths, with accents
        for r in range(0,ROWS,2):
            v=44 if r%4==0 else 32
            put(calls,pat,r,CH['hat'],49,I['hat'],vol=v)
        # open hat offbeats in choruses
        if section in ('chorusA','chorusB','dropA','dropB'):
            for r in (6,14,22,30):
                put(calls,pat,r,CH['ohat'],49,I['ohat'],vol=40)
    elif section=='break':
        for r in (0,16):
            put(calls,pat,r,CH['kick'],49,I['kick'],vol=52)
        for r in range(0,ROWS,8):
            put(calls,pat,r,CH['hat'],49,I['hat'],vol=28)
    elif section=='build':
        # snare roll accelerating
        roll=[(0,1),(8,1),(12,1),(16,2),(20,2),(22,2),(24,1),(25,1),(26,1),(27,1),(28,1),(29,1),(30,1),(31,1)]
        for r,step in roll:
            rr=r
            while rr<ROWS and rr<r+ (4 if step==2 else 1):
                put(calls,pat,rr,CH['snare'],49,I['snare'],vol=40+ (rr-r)*4)
                rr+=step
        for r in range(0,ROWS,4):
            put(calls,pat,r,CH['kick'],49,I['kick'],vol=56)
    elif section=='outroB':
        for r in (0,16):
            put(calls,pat,r,CH['kick'],49,I['kick'],vol=46)
        for r in (8,24):
            put(calls,pat,r,CH['snare'],49,I['snare'],vol=40)
        for r in range(0,ROWS,8):
            put(calls,pat,r,CH['hat'],49,I['hat'],vol=24)
    # ---- bass ----
    if section not in ('introA','break'):
        broot=chord_notes(root,qual,2)[0]-12
        # keep bass fundamental in a musical 40-75 Hz window
        while broot < 30: broot+=12
        while broot > 41: broot-=12
        if section in ('introB',):
            pat_bass=[(0,0),(8,0),(16,0),(24,0)]
        elif section in ('verseA','verseB'):
            pat_bass=[(0,0),(6,0),(8,7),(12,0),(16,0),(22,0),(24,7),(28,0)]
        elif section in ('chorusA','chorusB'):
            pat_bass=[(0,0),(4,0),(6,12),(8,0),(12,7),(14,0),(16,0),(20,0),(22,12),(24,0),(28,7),(30,0)]
        elif section in ('dropA','dropB'):
            pat_bass=[(0,0),(2,0),(4,12),(6,0),(8,0),(10,7),(12,0),(14,12),(16,0),(18,0),(20,12),(22,0),(24,0),(26,7),(28,0),(30,12)]
        elif section=='build':
            pat_bass=[(0,0),(8,0),(16,0),(24,0)]
        elif section=='outroB':
            pat_bass=[(0,0),(16,0)]
        else:
            pat_bass=[(0,0),(16,0)]
        rows_sorted=sorted(r for r,_ in pat_bass)
        for idx,(r,iv) in enumerate(pat_bass):
            put(calls,pat,r,CH['bass'],broot+iv,I['bass'],vol=64)
            nxt=rows_sorted[idx+1] if idx+1<len(rows_sorted) else ROWS
            off=min(ROWS-1, nxt-1)
            if off>r:
                put(calls,pat,off,CH['bass'],97,None,None,12,0)
        # sub reinforcement on downbeats in drops
        if section in ('dropA','dropB','chorusA','chorusB'):
            for r in (0,16):
                put(calls,pat,r,CH['sub'],broot,I['sub'],vol=56)
    # ---- pad / chords ----
    if section in ('introA','introB','verseA','verseB','break','build','outroA','outroB'):
        cn=chord_notes(root,qual,4)
        padchs=[CH['pad0'],CH['pad1'],CH['pad2']]
        pvol={'introA':30,'introB':34,'break':36,'build':34,'outroA':30,'outroB':28}.get(section,22)
        padpan=[70,128,186]
        for i,nt in enumerate(cn):
            put(calls,pat,0,padchs[i%3],nt,I['pad'],vol=pvol,fx=8,fxp=padpan[i%3])
        if section in ('break','build'):
            for i,nt in enumerate(cn):
                put(calls,pat,16,padchs[i%3],nt,I['pad'],vol=34)
    elif section in ('chorusA','chorusB','dropA','dropB'):
        # sustained mid pad layer under the stabs for harmonic glue
        cnmid=chord_notes(root,qual,4)
        padchs0=[CH['pad0'],CH['pad1'],CH['pad2']]
        for i,nt in enumerate(cnmid):
            put(calls,pat,2,padchs0[i%3],nt,I['pad'],vol=26,fx=8,fxp=[96,128,160][i%3])
            put(calls,pat,18,padchs0[i%3],nt,I['pad'],vol=22,fx=8,fxp=[96,128,160][i%3])
        cn=chord_notes(root,qual,5)
        padchs=[CH['pad0'],CH['pad1'],CH['pad2']]
        stabpan=[84,128,172]
        for r in (0,8,16,24):
            for i,nt in enumerate(cn):
                put(calls,pat,r,padchs[i%3],nt,I['stab'],vol=52,fx=8,fxp=stabpan[i%3])
    if section in ('chorusA','chorusB','dropA','dropB'):
        cn=chord_notes(root,qual,5)
        padchs=[CH['pad0'],CH['pad1'],CH['pad2']]
        for r in (4,12,20,28):
            for i,nt in enumerate(cn):
                put(calls,pat,r,padchs[i%3],nt,I['stab'],vol=34,fx=8,fxp=stabpan[i%3])
    # ---- arp ----
    if section in ('introB','verseA','verseB','chorusA','chorusB','dropA','dropB','outroA','break'):
        aoct=5 if section in ('chorusA','chorusB','dropA','dropB') else 4
        cn=chord_notes(root,qual,aoct)
        seq=cn+[cn[0]+12]
        step=2 if section in ('chorusA','chorusB','dropA','dropB') else 4
        idx=0
        r=0
        while r<ROWS:
            nt=seq[idx%len(seq)]
            if section in ('dropA','dropB') and (r//step)%2==1:
                nt+=12
            put(calls,pat,r,CH['arp'],nt,I['pluck'],vol=40 if step==2 else 44)
            idx+=1; r+=step
    # ---- mid-pattern chord re-articulation for verse/drop sections ----
    stabpan=[84,128,172]
    if section in ('verseA','verseB','dropA','dropB'):
        cn=chord_notes(root,qual,5)
        padchs=[CH['pad0'],CH['pad1'],CH['pad2']]
        for i,nt in enumerate(cn):
            put(calls,pat,16,padchs[i%3],nt,I['stab'],vol=44,fx=8,fxp=stabpan[i%3])
    # ---- lead melody ----
    MEL = {
      'verseB':[('A4',0,4),('C5',4,4),('E5',8,6),('D5',14,2),('C5',16,4),('A4',20,4),('G4',24,8)],
      'chorusA':[('E5',0,4),('A5',4,4),('G5',8,4),('E5',12,4),('D5',16,4),('C5',20,4),('A4',24,8)],
      'chorusB':[('A5',0,4),('G5',4,4),('E5',8,4),('D5',12,4),('C5',16,4),('D5',20,4),('E5',24,8)],
      'dropA':[('A5',0,2),('C6',2,2),('E6',4,4),('D6',8,2),('C6',10,2),('A5',12,4),('G5',16,4),('E5',20,4),('A5',24,8)],
      'dropB':[('E6',0,2),('D6',2,2),('C6',4,4),('A5',8,4),('G5',12,4),('E5',16,4),('D5',20,4),('C5',24,4),('A4',28,4)],
      'outroA':[('A4',0,8),('C5',8,8),('E5',16,8),('D5',24,8)],
    }
    if section in MEL:
        for nm,r,dur in MEL[section]:
            put(calls,pat,r,CH['lead'],note(nm),I['lead'],vol=58)
            # note off at end of duration
            put(calls,pat,min(ROWS-1,r+dur),CH['lead'],97,None,None,12,0)
    # ---- lead echo (adds space) ----
    if section in ('chorusA','chorusB','dropA','dropB','verseB') and section in MEL:
        for nm,r,dur in MEL[section]:
            er=r+3
            if er<ROWS:
                put(calls,pat,er,CH['fx'],note(nm),I['lead'],vol=26,fx=8,fxp=190)
    # ---- crash at section starts ----
    if section in ('verseA','chorusA','dropA','dropB','outroA'):
        put(calls,pat,0,CH['ohat'],49,I['impact'],vol=34,fx=8,fxp=200)
    # ---- drum fill at end of patterns 3,5,7,9 ----
    if pat in (3,5,7,9):
        for i,r in enumerate((26,27,28,29,30,31)):
            put(calls,pat,r,CH['snare'],49,I['snare'],vol=34+i*5)
        put(calls,pat,31,CH['kick'],49,I['kick'],vol=60)
    # ---- fx ----
    if section=='break':
        put(calls,pat,0,CH['fx'],note('C5'),I['bell'],vol=46)
        put(calls,pat,16,CH['fx'],note('E5'),I['bell'],vol=40)
    if section=='build':
        put(calls,pat,0,CH['fx'],49,I['riser'],vol=46)
    if section=='break':
        put(calls,pat,16,CH['fx'],49,I['riser'],vol=30)
    if section in ('dropA','dropB','chorusA'):
        put(calls,pat,0,CH['fx'],37,I['impact'],vol=54)
    if section=='introA':
        put(calls,pat,0,CH['fx'],note('A4'),I['bell'],vol=40)
    if section=='outroB':
        put(calls,pat,0,CH['fx'],note('G4'),I['bell'],vol=32)
        put(calls,pat,28,CH['fx'],note('B4'),I['bell'],vol=30,fx=8,fxp=170)
        put(calls,pat,24,CH['lead'],note('E5'),I['lead'],vol=40)
        put(calls,pat,28,CH['lead'],note('A4'),I['lead'],vol=36)
        put(calls,pat,31,CH['lead'],97,None,None,12,0)
    return calls

SECTIONS=['introA','introB','verseA','verseB','chorusA','chorusB','break','build','dropA','dropB','outroA','outroB']

def compose():
    allcalls=[]
    for pat,sec in enumerate(SECTIONS):
        allcalls+=gen_pattern(pat,sec)
    # order list
    for i in range(len(SECTIONS)):
        allcalls.append(("order_set",{"position":i,"pattern":i}))
    allcalls.append(("song_set",{"name":"NEON KEYGEN","bpm":BPM,"speed":SPEED,"length":len(SECTIONS),"loop_start":0,"channels":NCH}))
    # write in chunks
    for i in range(0,len(allcalls),400):
        batch(allcalls[i:i+400],f'c{i//400}')
    print('cells written',len(allcalls))
