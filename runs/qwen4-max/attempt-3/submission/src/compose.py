import numpy as np, sys, os
sys.path.insert(0,'work')
from xmwrite import make_xm
from samples import all_samples, SR, REL

BPM=138; SPEED=6; ROWS=64; CHANS=16
# channel map
LEAD=0; ECHO=1; ARP=2; BASS=3; SUB=4; PADL=5; PADM=6; PADR=7; BELL=8
KICK=9; SNARE=10; HAT=11; CRASH=12; TOM=13; FX=14; SPARK=15
# instruments
I_LEAD=1; I_LEADH=2; I_ARP=3; I_BASS=4; I_SUB=5; I_PAD=6; I_STAB=7; I_BELL=8
I_KICK=9; I_SNARE=10; I_HAT=11; I_CRASH=12; I_TOM=13; I_FX=14; I_SPARK=15; I_OHAT=16

def n(midi): return midi-11

CHORDS={
 'Dm':{'root':38,'pad':[50,53,57],'stab':[62,65,69],'arp':[62,69,74,77,81,77,74,69],'fifth':45},
 'Bb':{'root':34,'pad':[46,50,53],'stab':[58,62,65],'arp':[58,65,70,74,77,74,70,65],'fifth':41},
 'F' :{'root':29,'pad':[41,45,48],'stab':[53,57,60],'arp':[53,60,65,69,72,69,65,60],'fifth':36},
 'C' :{'root':36,'pad':[48,52,55],'stab':[60,64,67],'arp':[60,67,72,76,79,76,72,67],'fifth':43},
 'Gm':{'root':31,'pad':[43,46,50],'stab':[55,58,62],'arp':[55,62,67,70,74,70,67,62],'fifth':38},
 'A' :{'root':33,'pad':[45,49,52],'stab':[57,61,64],'arp':[57,64,69,73,76,73,69,64],'fifth':40},
}

class Pat:
    def __init__(self):
        self.cells={}
        self.events={c:[] for c in range(CHANS)}  # (row, dur, ins, looped)
    def set(self,r,c,note=0,ins=0,vol=0,eff=0,param=0):
        if r<0 or r>=ROWS: return
        self.cells[(r,c)]=(note,ins,vol,eff,param)
    def note(self,r,c,midi,ins,dur=2,vol=None,looped=True,eff=0,param=0):
        if r>=ROWS: return
        v=0 if vol is None else (0x10+int(vol*0.88))
        self.set(r,c,note=n(midi),ins=ins,vol=v,eff=eff,param=param)
        self.events[c].append((r,dur,ins,looped))
    def drum(self,r,c,ins,vol=None,midi=60,eff=0,param=0):
        if r>=ROWS: return
        v=0 if vol is None else (0x10+int(vol*0.88))
        self.set(r,c,note=n(midi),ins=ins,vol=v,eff=eff,param=param)
    def cut(self,r,c):
        if 0<=r<ROWS:
            # don't overwrite a note
            if (r,c) in self.cells and self.cells[(r,c)][0]!=0:
                return
            self.set(r,c,eff=14,param=0xC0)
    def finalize(self):
        for c,evs in self.events.items():
            evs.sort()
            for i,(r,dur,ins,looped) in enumerate(evs):
                if not looped: continue
                end=r+dur
                if end>=ROWS:
                    self.cut(ROWS-1,c)
                else:
                    # if next note starts at end, no cut needed
                    if i+1<len(evs) and evs[i+1][0]==end:
                        continue
                    self.cut(end,c)
        return self.cells

def add_arp(p,bar,chord,style='16th',vol=30):
    seq=CHORDS[chord]['arp']
    base=bar*16
    if style=='16th':
        for i in range(16):
            p.note(base+i,ARP,seq[i%len(seq)],I_ARP,dur=1,vol=vol)
    elif style=='8th':
        for i in range(8):
            p.note(base+i*2,ARP,seq[i%len(seq)],I_ARP,dur=2,vol=vol)
    elif style=='slow':
        for i in range(4):
            p.note(base+i*4,ARP,seq[i%len(seq)],I_ARP,dur=4,vol=vol)

def add_bass(p,bar,chord,style='drive',vol=48):
    root=CHORDS[chord]['root']; fifth=CHORDS[chord]['fifth']
    base=bar*16
    if style=='drive':
        seq=[(0,root,3),(3,root,3),(6,root,2),(8,root,2),(10,root,2),(12,root,2),(14,fifth,2)]
        for r,m,dur in seq:
            p.note(base+r,BASS,m,I_BASS,dur=dur,vol=vol)
        p.note(base,SUB,root,I_SUB,dur=8,vol=40)
        p.note(base+8,SUB,root,I_SUB,dur=8,vol=40)
    elif style=='half':
        p.note(base,BASS,root,I_BASS,dur=8,vol=vol)
        p.note(base+8,BASS,root,I_BASS,dur=8,vol=vol)
        p.note(base,SUB,root,I_SUB,dur=16,vol=42)
    elif style=='long':
        p.note(base,BASS,root,I_BASS,dur=16,vol=vol)
        p.note(base,SUB,root,I_SUB,dur=16,vol=44)

def add_stabs(p,bar,chord,vol=32):
    base=bar*16
    tri=CHORDS[chord]['stab']
    for off in [2,6,10,14]:
        pans=[70,128,190]
        for j,ch in enumerate([PADL,PADM,PADR]):
            p.note(base+off,ch,tri[j],I_STAB,dur=2,vol=vol,eff=8,param=pans[j])

def add_pads(p,bar,chord,vol=36,dur=16):
    base=bar*16
    tri=CHORDS[chord]['pad']
    pans=[70,128,190]
    for j,ch in enumerate([PADL,PADM,PADR]):
        p.note(base,ch,tri[j],I_PAD,dur=dur,vol=vol,eff=8,param=pans[j])

def add_drums(p,bar,style='full',vol=1.0):
    base=bar*16
    if style=='full':
        for r in [0,4,8,12]: p.drum(base+r,KICK,I_KICK,vol=int(60*vol))
        for r in [4,12]: p.drum(base+r,SNARE,I_SNARE,vol=int(55*vol))
        for i in range(8):
            v=int((32 if i%2==0 else 22)*vol)
            p.drum(base+i*2,HAT,I_HAT,vol=v)
        p.drum(base+14,HAT,I_HAT,vol=int(28*vol))
    elif style=='light':
        for r in [0,8]: p.drum(base+r,KICK,I_KICK,vol=int(50*vol))
        for i in range(8):
            v=int((26 if i%2==0 else 18)*vol)
            p.drum(base+i*2,HAT,I_HAT,vol=v)
    elif style=='break':
        for i in range(8):
            v=int((20 if i%2==0 else 14)*vol)
            p.drum(base+i*2,HAT,I_HAT,vol=v)
    elif style=='build':
        for r in [0,4,8,12]: p.drum(base+r,KICK,I_KICK,vol=int(55*vol))
        for r in [4,12]: p.drum(base+r,SNARE,I_SNARE,vol=int(50*vol))
        for i in range(16):
            v=int((20+i*2)*vol)
            p.drum(base+i,HAT,I_HAT,vol=v)

def add_lead_bar(p,bar,events,vol=48):
    base=bar*16
    for r,m,dur in events:
        ins=I_LEADH if m>=84 else I_LEAD
        p.note(base+r,LEAD,m,ins,dur=dur,vol=vol)

def add_echo(p,lead_events,bar,vol=18,delay=3):
    base=bar*16
    for r,m,dur in lead_events:
        rr=base+r+delay
        if rr<ROWS:
            ins=I_LEADH if m>=84 else I_LEAD
            p.note(rr,ECHO,m,ins,dur=dur,vol=vol,eff=8,param=170)

# Melodies: list of (row, midi, dur)
M_A1=[
 [(0,81,3),(3,86,3),(6,84,2),(8,81,4),(12,77,2),(14,79,2)],
 [(0,77,3),(3,74,3),(6,77,2),(8,79,4),(12,81,2),(14,79,2)],
 [(0,81,3),(3,84,3),(6,81,2),(8,77,4),(12,79,2),(14,81,2)],
 [(0,79,3),(3,76,3),(6,72,2),(8,74,4),(12,76,2),(14,79,2)],
]
M_A2=[
 [(0,86,3),(3,84,3),(6,81,2),(8,77,4),(12,79,2),(14,81,2)],
 [(0,82,3),(3,81,3),(6,77,2),(8,74,4),(12,77,2),(14,79,2)],
 [(0,84,3),(3,81,3),(6,77,2),(8,79,4),(12,81,2),(14,84,2)],
 [(0,88,3),(3,86,3),(6,84,2),(8,79,4),(12,76,2),(14,79,2)],
]
M_A_END=[
 [(0,81,2),(2,86,2),(4,89,2),(6,88,2),(8,86,2),(10,84,2),(12,81,2),(14,79,2)],
 [(0,77,2),(2,82,2),(4,86,2),(6,84,2),(8,82,2),(10,81,2),(12,79,2),(14,77,2)],
 [(0,81,2),(2,84,2),(4,89,2),(6,88,2),(8,84,2),(10,81,2),(12,79,2),(14,77,2)],
 [(0,76,2),(2,79,2),(4,84,2),(6,88,2),(8,86,2),(10,84,2),(12,79,2),(14,76,2)],
]
M_B1=[
 [(0,74,6),(6,82,4),(10,79,4),(14,81,2)],
 [(0,73,6),(6,76,4),(10,81,4),(14,79,2)],
 [(0,77,6),(6,81,4),(10,86,4),(14,84,2)],
 [(0,81,8),(8,77,4),(12,79,2),(14,81,2)],
]
M_B2=[
 [(0,82,6),(6,81,4),(10,77,4),(14,79,2)],
 [(0,84,6),(6,79,4),(10,76,4),(14,79,2)],
 [(0,81,6),(6,76,4),(10,73,4),(14,76,2)],
 [(0,81,8),(8,79,4),(12,76,2),(14,73,2)],
]
# Bell counter phrases (row, midi, dur)
BELL_A=[
 [(4,74,2),(10,77,2),(14,81,2)],
 [(4,70,2),(10,74,2),(14,77,2)],
 [(4,72,2),(10,77,2),(14,81,2)],
 [(4,76,2),(10,79,2),(14,84,2)],
]
BELL_B=[
 [(2,79,4),(8,74,4),(14,70,2)],
 [(2,76,4),(8,73,4),(14,69,2)],
 [(2,81,4),(8,77,4),(14,74,2)],
 [(2,81,4),(8,79,4),(14,76,2)],
]

def build_patterns():
    pats=[]
    # progression per pattern (4 chords)
    progs=[
 ['Dm','Dm','Bb','C'],  #0 intro sparse
 ['Dm','Bb','F','C'],   #1 intro full
 ['Dm','Bb','F','C'],   #2 A1
 ['Dm','Bb','F','C'],   #3 A2
 ['Dm','Bb','F','C'],   #4 A1+bell
 ['Dm','Bb','F','C'],   #5 A end
 ['Gm','A','Dm','Dm'],  #6 B1
 ['Bb','C','A','A'],    #7 B2
 ['Dm','Bb','F','C'],   #8 break pads
 ['Gm','A','Dm','Dm'],  #9 break build
 ['Dm','Bb','F','C'],   #10 A'1
 ['Dm','Bb','F','C'],   #11 A'2
 ['Dm','Bb','F','C'],   #12 A'1 high
 ['Dm','Bb','F','C'],   #13 A' end
 ['Bb','C','Dm','Dm'],  #14 outro
 ['Bb','C','A','A'],    #15 turnaround
    ]
    for pi,prog in enumerate(progs):
        p=Pat()
        section=pi
        for bar,chord in enumerate(prog):
            # ARP
            if pi==0:
                add_arp(p,bar,chord,'16th',vol=30)
            elif pi==1:
                add_arp(p,bar,chord,'16th',vol=30)
            elif pi in (2,3,4,5,10,11,12,13):
                add_arp(p,bar,chord,'16th',vol=28)
            elif pi in (6,7):
                add_arp(p,bar,chord,'8th',vol=26)
            elif pi==8:
                add_arp(p,bar,chord,'slow',vol=14)
            elif pi==9:
                add_arp(p,bar,chord,'8th',vol=26 if bar<2 else 30)
            elif pi in (14,15):
                if pi==15 and bar==3:
                    add_arp(p,bar,chord,'8th',vol=26)
                else:
                    add_arp(p,bar,chord,'16th',vol=26)
            # BASS
            if pi==0:
                add_bass(p,bar,chord,'drive',vol=46)
            elif pi==1:
                add_bass(p,bar,chord,'drive',vol=48)
            elif pi in (2,3,4,5,10,11,12,13):
                add_bass(p,bar,chord,'drive',vol=48)
            elif pi in (6,7):
                add_bass(p,bar,chord,'drive',vol=46)
            elif pi==8:
                add_bass(p,bar,chord,'long',vol=26)
            elif pi==9:
                add_bass(p,bar,chord,'half' if bar<2 else 'drive',vol=44)
            elif pi in (14,15):
                add_bass(p,bar,chord,'drive',vol=46)
            # STABS / PADS
            if pi in (2,3,4,5,10,11,12,13):
                add_stabs(p,bar,chord,vol=30)
            elif pi in (6,7):
                add_stabs(p,bar,chord,vol=28)
            elif pi==8:
                add_pads(p,bar,chord,vol=22,dur=16)
            elif pi==9:
                if bar<2: add_pads(p,bar,chord,vol=34,dur=16)
                else: add_stabs(p,bar,chord,vol=30)
            elif pi in (14,15):
                add_stabs(p,bar,chord,vol=28)
            elif pi==1:
                add_stabs(p,bar,chord,vol=26)
            elif pi==0:
                if bar>=2: add_stabs(p,bar,chord,vol=26)
            # DRUMS
            if pi==0:
                add_drums(p,bar,'full',vol=0.9)
            elif pi==1:
                add_drums(p,bar,'full')
            elif pi in (2,3,4,5,10,11,12,13):
                add_drums(p,bar,'full')
            elif pi in (6,7):
                add_drums(p,bar,'full')
            elif pi==8:
                add_drums(p,bar,'break',vol=0.5)
            elif pi==9:
                add_drums(p,bar,'break' if bar<2 else 'build')
            elif pi in (14,15):
                add_drums(p,bar,'full')
            # LEAD
            lead_events=None
            if pi==0:
                if bar==3:
                    lead_events=[(8,81,4),(12,79,2),(14,77,2)]
                    add_lead_bar(p,bar,lead_events,vol=40)
            elif pi==1:
                lead_events=M_A1[bar]
                add_lead_bar(p,bar,lead_events,vol=46)
            elif pi==2:
                lead_events=M_A1[bar]
                add_lead_bar(p,bar,lead_events,vol=48)
            elif pi==3:
                lead_events=M_A2[bar]
                add_lead_bar(p,bar,lead_events,vol=48)
            elif pi==4:
                lead_events=M_A1[bar]
                add_lead_bar(p,bar,lead_events,vol=48)
                for r,m,dur in BELL_A[bar]:
                    p.note(bar*16+r,BELL,m,I_BELL,dur=dur,vol=38,looped=False)
            elif pi==5:
                lead_events=M_A_END[bar]
                add_lead_bar(p,bar,lead_events,vol=50)
            elif pi==6:
                lead_events=M_B1[bar]
                add_lead_bar(p,bar,lead_events,vol=46)
                for r,m,dur in BELL_B[bar]:
                    p.note(bar*16+r,BELL,m,I_BELL,dur=dur,vol=36,looped=False)
            elif pi==7:
                lead_events=M_B2[bar]
                add_lead_bar(p,bar,lead_events,vol=46)
            elif pi==8:
                # sustained lead melody, quiet
                mel=[[(0,74,8),(8,77,8)],[(0,70,8),(8,74,8)],[(0,72,8),(8,77,8)],[(0,76,8),(8,79,8)]]
                add_lead_bar(p,bar,mel[bar],vol=24)
                lead_events=mel[bar]
            elif pi==9:
                if bar==3:
                    lead_events=[(8,81,2),(10,84,2),(12,86,2),(14,88,2)]
                    add_lead_bar(p,bar,lead_events,vol=44)
            elif pi==10:
                lead_events=M_A1[bar]
                add_lead_bar(p,bar,lead_events,vol=50)
                for r,m,dur in BELL_A[bar]:
                    p.note(bar*16+r,BELL,m-12,I_BELL,dur=dur,vol=34,looped=False)
            elif pi==11:
                lead_events=M_A2[bar]
                add_lead_bar(p,bar,lead_events,vol=50)
                for r,m,dur in BELL_A[bar]:
                    p.note(bar*16+r,BELL,m-12,I_BELL,dur=dur,vol=34,looped=False)
            elif pi==12:
                lead_events=[(r,m-12,dur) for r,m,dur in M_A1[bar]]
                add_lead_bar(p,bar,lead_events,vol=46)
            elif pi==13:
                lead_events=M_A_END[bar]
                add_lead_bar(p,bar,lead_events,vol=50)
            elif pi==14:
                lead_events=[(0,82,4),(4,81,4),(8,79,4),(12,77,4)]
                add_lead_bar(p,bar,lead_events,vol=44)
            elif pi==15:
                if bar<2:
                    lead_events=[(0,82,4),(4,84,4),(8,86,4),(12,88,4)]
                    add_lead_bar(p,bar,lead_events,vol=46)
                elif bar==2:
                    lead_events=[(0,81,8),(8,76,4),(12,73,4)]
                    add_lead_bar(p,bar,lead_events,vol=46)
                else:
                    # final A: snare roll, no lead
                    pass
            # ECHO
            if lead_events is not None and pi not in (8,):
                add_echo(p,lead_events,bar,vol=16 if pi in (0,9) else 18)
        # section extras
        if pi in (2,6,10,14):
            p.drum(0,CRASH,I_CRASH,vol=40)
        if pi==0:
            p.drum(0,CRASH,I_CRASH,vol=30)
        if pi==5:
            # tom fill last bar
            for i,r in enumerate([48,50,52,54,56,58,60,62]):
                p.drum(r,TOM,I_TOM,vol=40+i*2,midi=60+i)
        if pi==9:
            # snare roll build last 2 bars
            for r in range(32,63):
                v=20+(r-32)
                p.drum(r,SNARE,I_SNARE,vol=min(v,55))
            p.drum(62,FX,I_FX,vol=35)
        if pi==13:
            for i,r in enumerate([48,50,52,54,56,58,60,62]):
                p.drum(r,TOM,I_TOM,vol=40+i*2,midi=60+i)
        if pi==15:
            # final snare roll + fx
            for r in range(52,63):
                v=25+(r-52)*2
                p.drum(r,SNARE,I_SNARE,vol=min(v,55))
            p.drum(48,FX,I_FX,vol=40)
            p.drum(0,CRASH,I_CRASH,vol=45)
            # sparkle on last row
            p.drum(62,SPARK,I_SPARK,vol=30,midi=84)
        pats.append(p.finalize())
    return pats

if __name__=='__main__':
    pats=build_patterns()
    samples=all_samples()
    instruments=[]
    names=['Lead','LeadHigh','Arp','Bass','Sub','Pad','Stab','Bell','Kick','Snare','Hat','Crash','Tom','FX','Sparkle','OHat']
    for i,s in enumerate(samples):
        instruments.append({'name':names[i],'samples':[s]})
    orders=list(range(16))
    make_xm('submission/tune.xm','Keygen Aura',CHANS,BPM,SPEED,orders,[(ROWS,c) for c in pats],instruments)
    print('written submission/tune.xm',os.path.getsize('submission/tune.xm'))
