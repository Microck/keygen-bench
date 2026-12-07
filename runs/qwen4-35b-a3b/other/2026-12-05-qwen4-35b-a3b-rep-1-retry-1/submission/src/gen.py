import sys, json, random
sys.path.insert(0,'/workspace/proj')
from theory import third_below
from fk import ft

BPM=155; SPEED=6
ROW=2.5*SPEED/BPM
BAR=16
CH=dict(lead=0,harm=1,arp1=2,arp2=3,bass=4,bassl=5,padL=6,padR=7,kick=8,snare=9,hatc=10,hato=11,crash=12,riser=13,impact=14,stab=15)
IN=dict(lead=1,harm=2,arp1=3,arp2=4,bass=5,bassl=6,padL=7,padR=8,kick=9,snare=10,hatc=11,hato=12,crash=13,riser=14,impact=15,stab=16)
SMP={'lead':'lead.wav','harm':'leadsoft.wav','arp1':'arp.wav','arp2':'arpsoft.wav','bass':'bass16.wav','bassl':'basslong.wav',
     'padL':'pad.wav','padR':'pad.wav','kick':'kick.wav','snare':'snare.wav','hatc':'hatc.wav','hato':'hato.wav',
     'crash':'crash.wav','riser':'riser.wav','impact':'impact.wav','stab':'stab.wav'}
PAN=dict(lead=128,harm=118,arp1=114,arp2=142,bass=128,bassl=128,padL=98,padR=158,kick=128,snare=128,hatc=140,hato=112,crash=120,riser=128,impact=128,stab=142)

def nn(m): return m-20
def vc(loud):
    if loud<=0.03: return None
    v=int(round(80*(max(loud,0.05)**(1/1.35))))
    return max(16,min(80,v))

CHORDS={
 'Am':dict(root=33,arp=[57,60,64,69],pad=[57,60,64],stab=69),
 'F' :dict(root=29,arp=[53,57,60,65],pad=[57,60,65],stab=65),
 'C' :dict(root=36,arp=[55,60,64,67],pad=[55,60,64],stab=64),
 'G' :dict(root=31,arp=[55,59,62,67],pad=[55,59,62],stab=62),
 'E7':dict(root=40,arp=[56,59,62,64],pad=[56,59,62],stab=64),
 'Dm':dict(root=38,arp=[53,57,62,65],pad=[53,57,62],stab=65),
}
DRUMK=dict(four=[0,4,8,12],fourplus=[0,4,8,10,12],foursome=[0,4,6,8,12],half=[0,8],none=[])

def build_pattern(sec,patidx):
    bars=sec['bars']; chords=[CHORDS[c] for c in sec['prog']]
    rows=bars*BAR
    cells=[]
    mul=SEC_MUL.get(sec.get('name',''),1.0)
    def put(row,ch,midi=None,vol=None,inst=None):
        if vol is not None: vol=vol*mul
        a={"pattern":patidx,"row":row,"channel":CH[ch]}
        if midi is not None: a["note"]=nn(midi)
        a["instrument"]=inst if inst else IN[ch]
        v=vc(vol) if vol is not None else None
        if v is not None: a["volume"]=v
        cells.append({"name":"pattern_set_cell","arguments":a})
    rnd=random.Random(sec.get('seed',patidx))
    # ---- drums ----
    dk=sec.get('drums')
    if dk:
        kicks=DRUMK[dk.get('kick','four')]
        kv=dk.get('kvols',0.9); kbars=dk.get('kbars',list(range(bars)))
        sbars=dk.get('sbars',list(range(bars)))
        snare=dk.get('snare',[(4,0.8),(12,0.8)])
        for b in range(bars):
            volk=kv[b] if isinstance(kv,list) else kv
            if b in kbars:
                for s in kicks: put(b*BAR+s,'kick',midi=49,vol=volk)
            if b in sbars:
                for (s,v) in snare: put(b*BAR+s,'snare',midi=49,vol=v)
            for (s,v) in dk.get('ghosts',[]): put(b*BAR+s,'snare',midi=49,vol=v)
            hm=dk.get('hatc','off'); hv=dk.get('hvols',(0.42,0.28))
            for s in range(16):
                if hm=='16': put(b*BAR+s,'hatc',midi=49,vol=hv[0] if s%2==0 else hv[1])
                elif hm=='8' and s%2==0: put(b*BAR+s,'hatc',midi=49,vol=hv[0] if s%4==0 else hv[1])
                elif hm=='off' and s%4==2: put(b*BAR+s,'hatc',midi=49,vol=hv[0])
                elif hm=='q' and s%4==0: put(b*BAR+s,'hatc',midi=49,vol=hv[1])
            for s in dk.get('hato',[]): put(b*BAR+s,'hato',midi=49,vol=dk.get('hovol',0.4))
        fl=sec.get('fill'); lb=(bars-1)*BAR
        if fl=='cresc':
            for i,s in enumerate(range(16)): put(lb+s,'snare',midi=49,vol=0.18+0.62*i/15)
        elif fl=='gat6':
            for s,v in [(2,.6),(6,.65),(10,.7),(12,.75),(14,.85),(15,.9)]: put(lb+s,'snare',midi=49,vol=v)
            put(lb+14,'hato',midi=49,vol=0.45)
        elif fl=='rollend':
            for i,s in enumerate([10,11,12,13,14,15]): put(lb+s,'snare',midi=49,vol=0.3+0.12*i)
        elif fl=='big':
            for i,s in enumerate(range(8,16)): put(lb+s,'snare',midi=49,vol=0.25+0.09*i)
            put(lb+12,'hato',midi=49,vol=0.5); put(lb+14,'hato',midi=49,vol=0.5)
    # ---- bass ----
    bm=sec.get('bass')
    if bm:
        mode=bm.get('mode','off8'); bv=bm.get('vol',0.8); walk=bm.get('walk',True); var=bm.get('var',0)
        for b in range(bars):
            r=chords[b]['root']; nr=chords[min(b+1,len(chords)-1)]['root']
            w14=nr+1 if nr<r else (nr-1 if nr>r else None)
            for s in range(16):
                off=None
                if mode=='off8':
                    if s%2==0: off=0 if s%4!=2 else 12
                elif mode=='drive16':
                    base=[0,0,12,0, 0,0,12,0, 0,0,12,0, 0,0,12,0]
                    alt =[0,0,0,12, 0,0,0,12, 0,0,0,12, 0,0,12,0]
                    flat=[0,0,12,7, 0,0,12,7, 0,0,12,7, 0,0,12,7]
                    off=[base,alt,flat][var%3][s]
                    if var==1 and s in (3,7,11) and rnd.random()<0.3: off=0
                elif mode=='pulse8':
                    if s%2==0: off=0 if (s//2)%2==0 else 12
                elif mode=='quarter':
                    if s%4==0: off=0 if (s//4)%2==0 else 12
                if off is None: continue
                vol=bv*(1.0 if s%4==0 else 0.82)
                put(b*BAR+s,'bass',midi=r+off,vol=vol)
            if walk:
                if w14 is not None and rnd.random()<bm.get('walkprob',0.8):
                    put(b*BAR+14,'bass',midi=w14,vol=bv*0.8)
                    put(b*BAR+15,'bass',midi=nr,vol=bv*0.9)
                elif rnd.random()<0.4:
                    put(b*BAR+15,'bass',midi=r+12,vol=bv*0.85)
        for (b,midioff,v) in bm.get('holds',[]):
            put(b*BAR,'bassl',midi=chords[b]['root']+midioff,vol=v)
    # ---- arp ----
    am=sec.get('arp')
    if am:
        aname=am.get('inst','arp1'); av=am.get('vol',0.5); mode=am.get('mode','ud'); rise=am.get('rise',0)
        barmul=am.get('dyn',None)
        for b in range(bars):
            mul=(barmul.get(b,0.0) if barmul is not None else 1.0)
            if mul<=0.04: continue
            ch=chords[b]
            arp=list(ch['arp'])
            if rise: arp=[a+12*min(rise,b) for a in arp]
            if mode=='ud': L=arp+arp[-2:0:-1]
            elif mode=='up': L=arp+[a+12 for a in arp]
            elif mode=='down': L=list(reversed(arp*2))
            else: L=arp
            n=len(L)
            start=0 if mode!='ud' else (0 if b%2==0 else n//2)
            for s in range(16):
                idx=(start+s)%n
                vol=av*mul*(1.0 if s%4==0 else (0.72 if s%2==0 else 0.55))
                put(b*BAR+s,aname,midi=L[idx],vol=vol)
    # ---- pad ----
    pm=sec.get('pad')
    if pm is not None:
        pv=pm.get('vol',0.4) if isinstance(pm,dict) else pm
        pbars=pm.get('bars',list(range(bars))) if isinstance(pm,dict) else list(range(bars))
        for b in pbars:
            for m in chords[b]['pad']:
                put(b*BAR,'padL',midi=m,vol=pv); put(b*BAR,'padR',midi=m,vol=pv)
    # ---- lead ----
    ev=sec.get('lead')
    if ev:
        events=ev if isinstance(ev,list) else gen_lead(ev,chords,sec,patidx)
        lv=sec.get('leadvol',0.85)
        for (b,s,dur,midi) in events:
            put(b*BAR+s,'lead',midi=midi,vol=lv*(1.0 if dur>=4 else 0.9))
        hm=sec.get('harm')
        if hm=='thirds':
            for (b,s,dur,midi) in events:
                if dur<2: continue
                t=third_below(midi)
                if t and t>=52: put(b*BAR+s,'harm',midi=t,vol=lv*0.5)
        elif hm=='echo':
            for (b,s,dur,midi) in events:
                ns=s+2; b2=b
                if ns>=16: ns-=16; b2=b+1
                if b2<bars: put(b2*BAR+ns,'harm',midi=midi,vol=lv*0.32)
    # ---- stabs/fx/raw ----
    for (b,s,v) in sec.get('stabhits',[]):
        put(b*BAR+s,'stab',midi=chords[b]['stab'],vol=v)
    for (b,s,typ,v) in sec.get('fx',[]):
        put(b*BAR+s,typ,midi=49,vol=v)
    for c in sec.get('raw',[]): cells.append(c)
    return rows,cells

def gen_lead(spec,chords,sec,patidx):
    rnd=random.Random(spec.get('seed',patidx*7+13))
    regs=spec.get('reg',76)
    events=[]
    templates=[
      [(0,2),(2,2),(4,2),(6,2),(8,4),(12,2),(14,2)],
      [(0,4),(4,2),(6,2),(8,2),(10,2),(12,4)],
      [(0,1),(1,1),(2,1),(3,1),(4,4),(8,2),(10,2),(12,4)],
      [(0,6),(6,2),(8,2),(10,2),(12,4)],
      [(0,2),(2,1),(3,1),(4,2),(6,2),(8,2),(10,2),(12,2),(14,2)],
      [(0,8),(8,2),(10,2),(12,4)],
      [(0,2),(2,2),(4,4),(8,1),(9,1),(10,1),(11,1),(12,4)],
      [(0,4),(4,4),(8,2),(10,2),(12,2),(14,2)],
    ]
    last_t=-1
    for b in range(len(chords)):
        ch=chords[b]
        pool=sorted(set(ch['arp']))
        ext=pool+[p+12 for p in pool]
        if b==len(chords)-1 and spec.get('cadence',True):
            cand=[m for m in ext if abs(m-regs)<=8]
            tgt=min(cand,key=lambda x:abs(x-regs))
            others=[m for m in ext if m!=tgt and abs(m-regs)<=10]
            o1=min(others,key=lambda x:abs(x-(regs+3))) if others else tgt+4
            events+=[(b,0,6,tgt),(b,6,2,o1),(b,8,2,tgt),(b,10,2,o1 if o1<tgt else tgt),(b,12,4,tgt)]
            continue
        ti=rnd.randrange(len(templates))
        while ti==last_t: ti=rnd.randrange(len(templates))
        last_t=ti
        tpl=templates[ti]
        ptr=len(ext)//2
        for i,(s,dur) in enumerate(tpl):
            mv=rnd.choice([-2,-1,-1,0,1,1,2,3,-3])
            ptr=max(0,min(len(ext)-1,ptr+mv))
            if s%4==0:
                safes=list(range(len(ext)))
                best=min(safes,key=lambda j:abs(j-ptr))
                if abs(best-ptr)<=2: ptr=best
            m=ext[ptr]
            while m<regs-14: m+=12
            while m>regs+14: m-=12
            events.append((b,s,dur,m))
    return events

SEC_MUL={'DROP':0.78,'RIFF_FULL2':0.78,'RIFF_FULL3':0.78,'CLIMAX_A1':0.80,'CLIMAX_A2':0.80,
         'CLIMAX_B1':0.82,'CLIMAX_B2':0.80,'CLIMAX_C':0.80,'MEL_B2':0.93,'MEL_C1':0.95,'MEL_C2':0.95,'MEL_C3':0.95,'OUTRO_A':0.9}
SECS=[]
def S(**kw): SECS.append(kw)

S(name='INTRO_A',bars=4,prog=['Am','F','C','G'],seed=1,
  drums=dict(kick='four',kvols=0.9,snare=[(4,0.72),(12,0.72)],hatc='off',hvols=(0.65,0.45)),
  bass=dict(mode='off8',vol=0.66,walk=False),
  arp=dict(inst='arp1',vol=0.55,mode='ud',dyn={2:0.55,3:0.75}))
S(name='INTRO_B',bars=4,prog=['Am','F','C','G'],seed=2,
  drums=dict(kick='four',kvols=0.9,snare=[(4,0.75),(12,0.75)],hatc='off',hvols=(0.4,0.28),hato=[14],hovol=0.3),
  bass=dict(mode='off8',vol=0.72,walk=True,walkprob=0.6),
  arp=dict(inst='arp1',vol=0.45,mode='ud'),
  pad=dict(vol=0.36))
S(name='RIFF_1',bars=4,prog=['Am','F','C','G'],seed=3,fill='gat6',
  drums=dict(kick='fourplus',kvols=0.95,snare=[(4,0.8),(12,0.8)],ghosts=[(7,0.3)],hatc='16',hvols=(0.44,0.3)),
  bass=dict(mode='drive16',vol=0.8,var=0),
  arp=dict(inst='arp1',vol=0.5,mode='ud'))
S(name='RIFF_2',bars=4,prog=['Am','F','C','G'],seed=4,fill='rollend',
  drums=dict(kick='foursome',kvols=0.95,snare=[(4,0.8),(12,0.8)],ghosts=[(7,0.3),(15,0.35)],hatc='16',hvols=(0.46,0.3)),
  bass=dict(mode='drive16',vol=0.82,var=1),
  arp=dict(inst='arp1',vol=0.52,mode='ud'),
  stabhits=[(0,0,0.4),(1,6,0.35),(2,0,0.4),(3,10,0.4)])
S(name='MEL_A1',bars=4,prog=['Am','G','F','E7'],seed=5,
  drums=dict(kick='four',kvols=0.92,snare=[(4,0.78),(12,0.78)],hatc='16',hvols=(0.42,0.28)),
  bass=dict(mode='drive16',vol=0.78,var=2),
  arp=dict(inst='arp1',vol=0.42,mode='down'),
  lead=dict(seed=11,reg=76),leadvol=0.85,harm='echo')
S(name='MEL_A2',bars=4,prog=['Am','G','F','E7'],seed=6,fill='gat6',
  drums=dict(kick='fourplus',kvols=0.95,snare=[(4,0.8),(12,0.8)],ghosts=[(15,0.3)],hatc='16',hvols=(0.44,0.3)),
  bass=dict(mode='drive16',vol=0.8,var=0),
  arp=dict(inst='arp1',vol=0.45,mode='ud'),
  lead=dict(seed=22,reg=76),leadvol=0.88,harm='thirds')
S(name='MEL_B1',bars=4,prog=['Am','C','Dm','E7'],seed=7,
  drums=dict(kick='four',kvols=0.95,snare=[(4,0.8),(12,0.8)],hatc='16',hvols=(0.45,0.3)),
  bass=dict(mode='drive16',vol=0.82,var=1),
  arp=dict(inst='arp1',vol=0.48,mode='up'),
  lead=dict(seed=33,reg=74),leadvol=0.88,harm='echo')
S(name='MEL_B2',bars=4,prog=['Am','C','Dm','E7'],seed=8,fill='big',
  drums=dict(kick='foursome',kvols=0.95,snare=[(4,0.8),(12,0.8)],hatc='16',hvols=(0.46,0.32)),
  bass=dict(mode='drive16',vol=0.84,var=2),
  arp=dict(inst='arp1',vol=0.5,mode='ud'),
  lead=dict(seed=44,reg=79),leadvol=0.9,harm='thirds')
S(name='BREAK_A',bars=4,prog=['Am','F','C','G'],seed=9,
  pad=dict(vol=0.5),
  arp=dict(inst='arp2',vol=0.34,mode='ud'),
  bass=dict(mode='pulse8',vol=0.5,walk=False),
  fx=[(0,0,'crash',0.35)])
S(name='BREAK_B',bars=4,prog=['F','E7','Am','Am'],seed=10,
  pad=dict(vol=0.52),
  arp=dict(inst='arp2',vol=0.36,mode='up',rise=1),
  bass=dict(mode='quarter',vol=0.55,walk=False),
  fx=[(2,14,'riser',0.55)],
  drums=dict(kick='half',kvols=[0.5,0.5,0.7,0.8],snare=[],hatc='q',hvols=(0.3,0.2)))
_bb=SECS[-1]; _raw=[]
for b in (2,3):
    for i,s in enumerate(range(16)):
        pr=(b*16+s)/31.0
        _raw.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":b*BAR+s,"channel":CH['snare'],"note":nn(49),"instrument":IN['snare'],"volume":vc(0.15+0.75*pr)}})
_bb['raw']=_raw
S(name='DROP',bars=4,prog=['Am','F','C','G'],seed=12,fill='gat6',
  drums=dict(kick='fourplus',kvols=1.0,snare=[(4,0.85),(12,0.85)],ghosts=[(7,0.32),(15,0.3)],hatc='16',hvols=(0.48,0.32)),
  bass=dict(mode='drive16',vol=0.88,var=0),
  arp=dict(inst='arp1',vol=0.55,mode='ud'),
  lead=[(0,0,1,76),(0,1,1,76),(0,2,1,76),(0,4,4,81),(0,8,2,79),(0,10,2,76),(0,12,4,72),
        (1,0,4,77),(1,4,2,72),(1,6,2,69),(1,8,4,65),(1,12,4,69),
        (2,0,4,72),(2,4,2,67),(2,6,2,64),(2,8,4,67),(2,12,4,72),
        (3,0,4,71),(3,4,2,67),(3,6,2,62),(3,8,2,67),(3,10,2,71),(3,12,4,74)],
  leadvol=0.92,harm='echo',
  fx=[(0,0,'impact',0.9),(0,0,'crash',0.55)])
S(name='RIFF_FULL2',bars=4,prog=['Am','F','C','G'],seed=13,fill='rollend',
  drums=dict(kick='fourplus',kvols=0.98,snare=[(4,0.82),(12,0.82)],ghosts=[(7,0.3)],hatc='16',hvols=(0.46,0.32),hato=[6,14],hovol=0.34),
  bass=dict(mode='drive16',vol=0.86,var=1),
  arp=dict(inst='arp1',vol=0.52,mode='ud'),
  stabhits=[(0,0,0.42),(2,6,0.38),(3,10,0.42)])
S(name='RIFF_FULL3',bars=4,prog=['Am','F','C','G'],seed=14,fill='big',
  drums=dict(kick='foursome',kvols=0.98,snare=[(4,0.85),(12,0.85)],ghosts=[(7,0.32),(14,0.3)],hatc='16',hvols=(0.48,0.34)),
  bass=dict(mode='drive16',vol=0.88,var=2),
  arp=dict(inst='arp1',vol=0.54,mode='up'),
  stabhits=[(0,6,0.4),(1,0,0.4),(2,6,0.4),(3,0,0.4),(3,6,0.42),(3,10,0.45)])
S(name='MEL_C1',bars=4,prog=['Am','G','F','E7'],seed=15,
  drums=dict(kick='four',kvols=0.95,snare=[(4,0.8),(12,0.8)],hatc='16',hvols=(0.46,0.3)),
  bass=dict(mode='drive16',vol=0.84,var=0),
  arp=dict(inst='arp1',vol=0.46,mode='down'),
  lead=dict(seed=55,reg=81),leadvol=0.9,harm='thirds')
S(name='MEL_C2',bars=4,prog=['Am','G','F','E7'],seed=16,fill='gat6',
  drums=dict(kick='fourplus',kvols=0.96,snare=[(4,0.82),(12,0.82)],hatc='16',hvols=(0.47,0.32)),
  bass=dict(mode='drive16',vol=0.85,var=1),
  arp=dict(inst='arp1',vol=0.48,mode='ud'),
  lead=dict(seed=66,reg=81),leadvol=0.92,harm='echo')
S(name='MEL_C3',bars=4,prog=['Am','G','F','E7'],seed=17,
  drums=dict(kick='four',kvols=0.95,snare=[(4,0.82),(12,0.82)],hatc='16',hvols=(0.46,0.32),hato=[14],hovol=0.36),
  bass=dict(mode='drive16',vol=0.85,var=2),
  arp=dict(inst='arp1',vol=0.48,mode='up'),
  lead=dict(seed=77,reg=81),leadvol=0.92,harm='thirds')
S(name='INTER',bars=4,prog=['Am','Am','F','F'],seed=18,
  drums=dict(kick='none',snare=[],hatc='16',hvols=(0.4,0.3)),
  bass=dict(mode='quarter',vol=0.7,walk=False),
  arp=dict(inst='arp1',vol=0.5,mode='up',rise=1),
  fx=[(3,13,'riser',0.4)])
S(name='BUILD',bars=2,prog=['E7','E7'],seed=19,
  drums=dict(kick='four',kvols=0.72,snare=[],hatc='q',hvols=(0.34,0.24)),
  bass=dict(mode='quarter',vol=0.68,walk=False),
  fx=[(0,13,'riser',0.85)])
_bl=SECS[-1]; _crawl=[]
for i in range(32):
    pr=i/31.0
    _crawl.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":i,"channel":CH['snare'],"note":nn(49),"instrument":IN['snare'],"volume":vc(0.12+0.8*pr)}})
for i in range(8,32):
    m=56+(i-8)
    _crawl.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":i,"channel":CH['arp1'],"note":nn(m),"instrument":IN['arp1'],"volume":vc(0.5+0.3*((i-8)/24))}})
_bl['raw']=_crawl
S(name='CLIMAX_A1',bars=4,prog=['Am','F','C','G'],seed=20,fill='gat6',
  drums=dict(kick='fourplus',kvols=1.0,snare=[(4,0.85),(12,0.85)],ghosts=[(7,0.34),(15,0.3)],hatc='16',hvols=(0.5,0.34),hato=[2,6,10,14],hovol=0.4),
  bass=dict(mode='drive16',vol=0.9,var=0),
  arp=dict(inst='arp1',vol=0.56,mode='ud'),
  lead=dict(seed=88,reg=81),leadvol=0.95,harm='thirds',
  fx=[(0,0,'crash',0.5)])
S(name='CLIMAX_A2',bars=4,prog=['Am','F','C','G'],seed=21,fill='rollend',
  drums=dict(kick='foursome',kvols=1.0,snare=[(4,0.85),(12,0.85)],ghosts=[(7,0.34)],hatc='16',hvols=(0.5,0.36),hato=[6,14],hovol=0.42),
  bass=dict(mode='drive16',vol=0.9,var=1),
  arp=dict(inst='arp1',vol=0.56,mode='up'),
  lead=dict(seed=99,reg=84),leadvol=0.95,harm='echo',
  fx=[(2,0,'crash',0.4)])
S(name='CLIMAX_B1',bars=4,prog=['Am','F','Dm','E7'],seed=22,
  drums=dict(kick='fourplus',kvols=1.0,snare=[(4,0.85),(12,0.85)],hatc='16',hvols=(0.5,0.34)),
  bass=dict(mode='drive16',vol=0.9,var=2),
  arp=dict(inst='arp1',vol=0.55,mode='down'),
  lead=[(0,0,4,81),(0,4,2,79),(0,6,2,76),(0,8,4,72),(0,12,4,76),
        (1,0,4,77),(1,4,4,81),(1,8,2,77),(1,10,2,72),(1,12,4,77),
        (2,0,4,81),(2,4,2,79),(2,6,2,77),(2,8,4,74),(2,12,4,77),
        (3,0,2,80),(3,2,2,83),(3,4,4,80),(3,8,2,76),(3,10,2,74),(3,12,4,71)],
  leadvol=0.95,harm='thirds')
S(name='CLIMAX_B2',bars=4,prog=['Am','F','Dm','E7'],seed=23,fill='big',
  drums=dict(kick='foursome',kvols=1.0,snare=[(4,0.88),(12,0.88)],ghosts=[(7,0.35),(14,0.32)],hatc='16',hvols=(0.52,0.36),hato=[2,10],hovol=0.42),
  bass=dict(mode='drive16',vol=0.92,var=0),
  arp=dict(inst='arp1',vol=0.56,mode='ud'),
  lead=[(0,0,2,84),(0,2,2,83),(0,4,4,81),(0,8,2,79),(0,10,2,81),(0,12,4,84),
        (1,0,4,84),(1,4,2,81),(1,6,2,77),(1,8,4,72),(1,12,4,77),
        (2,0,4,84),(2,4,2,81),(2,6,2,79),(2,8,4,77),(2,12,4,74),
        (3,0,2,80),(3,2,2,81),(3,4,4,83),(3,8,4,80),(3,12,4,76)],
  leadvol=0.96,harm='echo')
S(name='CLIMAX_C',bars=4,prog=['Am','F','C','G'],seed=24,fill='big',
  drums=dict(kick='fourplus',kvols=1.0,snare=[(4,0.88),(12,0.88)],ghosts=[(7,0.35)],hatc='16',hvols=(0.52,0.36),hato=[2,6,10,14],hovol=0.44),
  bass=dict(mode='drive16',vol=0.92,var=1),
  arp=dict(inst='arp1',vol=0.56,mode='up'),
  lead=[(0,0,1,81),(0,1,1,81),(0,2,1,81),(0,4,4,88),(0,8,2,84),(0,10,2,81),(0,12,4,76),
        (1,0,4,84),(1,4,2,81),(1,6,2,77),(1,8,4,72),(1,12,4,77),
        (2,0,4,79),(2,4,2,76),(2,6,2,72),(2,8,4,76),(2,12,4,79),
        (3,0,4,83),(3,4,2,79),(3,6,2,74),(3,8,4,71),(3,12,4,74)],
  leadvol=0.96,harm='thirds',
  fx=[(0,0,'crash',0.5),(2,0,'crash',0.35)])
S(name='OUTRO_A',bars=4,prog=['Am','F','C','G'],seed=25,
  drums=dict(kick='four',kvols=0.9,snare=[(4,0.7),(12,0.7)],kbars=[0,1,2],sbars=[0],hatc='off',hvols=(0.3,0.22)),
  bass=dict(mode='off8',vol=0.55,walk=False),
  arp=dict(inst='arp2',vol=0.26,mode='ud'),
  pad=dict(vol=0.4))
S(name='OUTRO_B',bars=4,prog=['F','E7','Am','Am'],seed=26,
  drums=dict(kick='half',kvols=[0.8,0.7,0.6,0.5],snare=[],hatc='q',hvols=(0.3,0.2)),
  bass=dict(mode='pulse8',vol=0.55,walk=False),
  arp=dict(inst='arp2',vol=0.26,mode='down'),
  pad=dict(vol=0.46))
S(name='OUTRO_C',bars=2,prog=['Am','E7'],seed=27,
  pad=dict(vol=0.5),
  arp=dict(inst='arp2',vol=0.24,mode='ud'),
  bass=dict(mode='quarter',vol=0.5,walk=False),
  fx=[(0,13,'riser',0.6)])
S(name='FINALE',bars=2,prog=['Am','Am'],seed=28,
  drums=dict(kick='none',snare=[],hatc='none'),
  raw=[],fx=[])
_fl=SECS[-1]; _rawf=[]
for i in range(16):
    _rawf.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":i,"channel":CH['snare'],"note":nn(49),"instrument":IN['snare'],"volume":vc(0.2+0.7*i/15)}})
_rawf.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":16,"channel":CH['impact'],"note":nn(49),"instrument":IN['impact'],"volume":vc(0.95)}})
_rawf.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":16,"channel":CH['crash'],"note":nn(49),"instrument":IN['crash'],"volume":vc(0.6)}})
_rawf.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":16,"channel":CH['stab'],"note":nn(69),"instrument":IN['stab'],"volume":vc(0.6)}})
_rawf.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":16,"channel":CH['bassl'],"note":nn(33),"instrument":IN['bassl'],"volume":vc(0.8)}})
_rawf.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":16,"channel":CH['padL'],"note":nn(57),"instrument":IN['padL'],"volume":vc(0.4)}})
_rawf.append({"name":"pattern_set_cell","arguments":{"pattern":0,"row":16,"channel":CH['padR'],"note":nn(57),"instrument":IN['padR'],"volume":vc(0.4)}})
_fl['raw']=_rawf

# ================= BUILD MODULE =================
def main():
    print("sections:",len(SECS),"bars:",sum(s['bars'] for s in SECS),
          "seconds:",round(sum(s['bars'] for s in SECS)*BAR*ROW,1))
    # dry validation pass
    allcells=[]
    patmeta=[]
    for i,sec in enumerate(SECS):
        rows,cells=build_pattern(sec,i)
        # fix pattern index in raw + regular cells
        for c in cells:
            c["arguments"]["pattern"]=i
        for c in cells:
            a=c["arguments"]
            assert 0<=a["row"]<rows,(sec['name'],a)
            assert 0<=a["channel"]<16,a
            if "note" in a: assert 0<=a["note"]<=95,(sec['name'],a)
        allcells+=cells
        patmeta.append((i,sec['name'],rows,len(cells)))
    for m in patmeta: print("  pat %2d %-10s rows=%2d cells=%3d"%m)
    print("total cells:",len(allcells))
    if '--dry' in sys.argv: return
    ft({"name":"module_new","arguments":{"channels":16,"name":"PHANTOM GRID"}})
    ft({"name":"song_set","arguments":{"name":"PHANTOM GRID","bpm":BPM,"speed":SPEED,"length":len(SECS),"loop_start":0}})
    # instruments & samples
    for key in IN:
        inst=IN[key]
        nm=key.upper()
        ft({"name":"instrument_set","arguments":{"instrument":inst,"name":nm}})
        ft({"name":"sample_load","arguments":{"path":"/workspace/proj/smp/"+SMP[key],"instrument":inst,"sample":0}})
        ft({"name":"sample_set","arguments":{"instrument":inst,"sample":0,"name":nm,"volume":64,"panning":PAN[key],"finetune":0,"relative_note":0,"loop_start":0,"loop_length":0,"flags":0}})
    # patterns
    B=400
    for i,sec in enumerate(SECS):
        rows,cells=build_pattern(sec,i)
        for c in cells: c["arguments"]["pattern"]=i
        ft({"name":"pattern_set_length","arguments":{"pattern":i,"rows":rows}})
        for j in range(0,len(cells),B):
            ft(cells[j:j+B])
        ft({"name":"order_set","arguments":{"position":i,"pattern":i}})
        print("built",sec['name'],len(cells),"cells")
    ft({"name":"module_save","arguments":{"path":"/workspace/proj/tune.xm","format":"xm"}})
    print("saved")

if __name__=='__main__':
    main()
