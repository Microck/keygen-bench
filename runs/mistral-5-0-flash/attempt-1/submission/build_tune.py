"""Original tracker tune: NEON HANDSHAKE. Generates PCM and FT2 tool calls."""
import os, sys, json, base64, math, wave
from pathlib import Path
import numpy as np
sys.path.insert(0,'/opt/keygen')
from tools.ft2_transport import StdioMCP

ROOT=Path('/workspace')
WORK=ROOT/'work'/'neon'
WORK.mkdir(parents=True,exist_ok=True)
SR=22050                 # source sample rate; loader stores C-4 relative note
BPM=150
SPEED=6
ROWS=16                  # one bar, 16th notes
BARS=8

# ---------- DSP helpers ----------
def midi(n): return 440.0*2**((n-69)/12)
def note_name(n):
    names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    return f'{names[n%12]}-{n//12-1}'
def tracker_note(n): return n-11       # FT2 C-4 = 49; MIDI C4 = 60

def fade_edges(x, attack=0.002, release=0.008):
    x=x.copy().astype(np.float64)
    a=min(len(x),max(1,int(attack*SR))); r=min(len(x),max(1,int(release*SR)))
    x[:a]*=np.linspace(0,1,a,endpoint=False)
    x[-r:]*=np.linspace(1,0,r,endpoint=False)
    return x

def norm(x,peak=0.82):
    x=np.asarray(x,dtype=np.float64)
    m=np.max(np.abs(x)) or 1
    return x*(peak/m)

def save_wav(path,x,sr=SR):
    x=np.asarray(x,dtype=np.float64)
    x=x-np.mean(x)
    # Guarantee silent endpoints after DC removal (mean subtraction can otherwise
    # leave a small step at a one-shot boundary).
    edge=min(8,max(1,len(x)//1000))
    if len(x)>2*edge:
        x[:edge]*=np.linspace(0,1,edge,endpoint=False)
        x[-edge:]*=np.linspace(1,0,edge,endpoint=False)
    x=np.clip(x,-1,1)
    # introspection-friendly 16 bit PCM
    pcm=(x*32767).astype('<i2')
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,sr,0,'NONE','not compressed'))
        w.writeframes(pcm.tobytes())
    return pcm

def osc_phase(freq,t,phase=0): return 2*np.pi*freq*t+phase

def polyblep_saw(freq,t,phase=0):
    # PolyBLEP-corrected saw, mild aliasing control for bright leads
    dt=freq/SR
    ph=(freq*t+phase/(2*np.pi))%1.0
    y=2*ph-1
    m=ph<dt
    if np.any(m):
        u=ph[m]/dt; y[m]-=u+u-u*u-1
    m=ph>1-dt
    if np.any(m):
        u=(ph[m]-(1-dt))/dt; y[m]+=u*u+u+u+1
    return y

def square(freq,t,duty=.5,phase=0):
    return np.where(((freq*t+phase/(2*np.pi))%1)<duty,1.,-1.)

def noise(rng,n): return rng.uniform(-1,1,n)

def lowpass(x,cut):
    # one-pole, zero-phase-ish forward/backward for static timbres
    a=math.exp(-2*math.pi*cut/SR)
    y=np.empty_like(x); acc=0.
    for i,v in enumerate(x): acc=(1-a)*v+a*acc; y[i]=acc
    return y

def highpass(x,cut): return x-lowpass(x,cut)

def make_lead():
    # Short glass-chip lead with its complete envelope baked into the PCM.
    dur=.34; n=int(dur*SR); t=np.arange(n)/SR; f=midi(60)
    a=(np.sin(osc_phase(f,t))*.50 + polyblep_saw(f,t)*.22 +
       square(f,t,.5)*.16 + np.sin(osc_phase(f*2,t))*.12)
    # Fast attack, musical decay, and a guaranteed zero ending.
    env=(1-np.exp(-t*1100))*np.exp(-t*13.5)
    x=a*env
    x=fade_edges(x,.001,.035)
    x-=np.mean(x)
    return norm(x,.98),0,0

def make_pluck():
    dur=.28;n=int(dur*SR);t=np.arange(n)/SR;f=midi(60)
    # bright arpeggio: narrow pulse + a little inharmonic ping
    x=(square(f,t,.22)*.50+polyblep_saw(f,t)*.28+np.sin(osc_phase(f*2.005,t))*.16)
    env=(1-np.exp(-t*1400))*np.exp(-t*15)
    x=x*env
    x+=.10*np.sin(osc_phase(f*4.02,t))*np.exp(-t*35)
    return norm(fade_edges(x,.0007,.012),.78),0,0

def make_bass():
    # Rounded but audible chiptune bass with a short pitched attack.
    dur=.34;n=int(dur*SR);t=np.arange(n)/SR;f=midi(60) # C4 reference; tracker transposition supplies the bass octave
    x=np.sin(osc_phase(f,t))*.30 + square(f,t,.5)*.25 + polyblep_saw(f,t)*.20 + np.sin(osc_phase(f*2,t))*.16
    # sub octave adds weight without excessive high end
    x+=.025*np.sin(osc_phase(f/2,t))
    env=(1-np.exp(-t*700))*np.exp(-t*7.5)
    x*=env
    # short pitch-independent click gives definition on small speakers
    x+=.05*noise(np.random.default_rng(11),n)*np.exp(-t*180)
    return norm(fade_edges(x,.001,.018),.78),0,0

def make_pad():
    # Warm detuned triangle pad, one-shot with a smooth baked release.
    dur=.92;n=int(dur*SR);t=np.arange(n)/SR;f=midi(60)
    x=np.zeros(n)
    for det,amp in [(-.003,.26),(0,.34),(.003,.26)]:
        ff=f*(1+det)
        x+=amp*(2/np.pi)*np.arcsin(np.sin(osc_phase(ff,t)))
    x+=.06*np.sin(osc_phase(f*2,t))
    env=(1-np.exp(-t*22))*np.exp(-t*3.8)
    x*=env
    x=fade_edges(x,.012,.16)
    x-=np.mean(x)
    return norm(x,.60),0,0

def make_kick():
    dur=.30;n=int(dur*SR);t=np.arange(n)/SR
    # exponential pitch drop 150 -> 48 Hz, integrated phase
    f=58+105*np.exp(-t*28)
    phase=2*np.pi*np.cumsum(f)/SR
    x=np.sin(phase)*np.exp(-t*22)
    x+=.08*np.sin(phase*.5)*np.exp(-t*28)
    x+=.18*noise(np.random.default_rng(21),n)*np.exp(-t*150)
    x*=1-np.exp(-t*1800)
    return norm(fade_edges(x,.0005,.018),.92),0,0

def make_snare():
    dur=.22;n=int(dur*SR);t=np.arange(n)/SR;rng=np.random.default_rng(22)
    x=noise(rng,n)
    x=highpass(x,900)*.72+lowpass(x,5000)*.28
    x+=.30*np.sin(osc_phase(185,t))*np.exp(-t*28)
    x+=.16*np.sin(osc_phase(330,t))*np.exp(-t*35)
    env=(1-np.exp(-t*2500))*np.exp(-t*20)
    return norm(fade_edges(x*env,.0004,.015),.72),0,0

def make_hat(open_=False):
    dur=.19 if open_ else .065;n=int(dur*SR);t=np.arange(n)/SR;rng=np.random.default_rng(23 if open_ else 24)
    x=highpass(noise(rng,n),5500)
    # metallic square cluster gives a crisp 808/keyboard hat character
    for f in [6137,7921,9137]:x+=.12*square(f,t,.37)
    env=(1-np.exp(-t*5000))*np.exp(-t*(24 if open_ else 70))
    return norm(fade_edges(x*env,.0002,.008),.40 if open_ else .34),0,0

def make_crash():
    dur=1.0;n=int(dur*SR);t=np.arange(n)/SR;rng=np.random.default_rng(25)
    x=highpass(noise(rng,n),3500)*.7
    for f in [4231,5777,7331,9101]:x+=.08*square(f,t,.43)
    env=(1-np.exp(-t*3000))*np.exp(-t*4.8)
    return norm(fade_edges(x*env,.0005,.04),.46),0,0

def make_tom():
    dur=.20;n=int(dur*SR);t=np.arange(n)/SR
    f=150+80*np.exp(-t*25);ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)*np.exp(-t*19)+.2*noise(np.random.default_rng(26),n)*np.exp(-t*45)
    return norm(fade_edges(x,.0005,.015),.62),0,0

def make_blip():
    dur=.12;n=int(dur*SR);t=np.arange(n)/SR
    f=1100+900*np.exp(-t*35);ph=2*np.pi*np.cumsum(f)/SR
    x=(np.sin(ph)+.25*square(f,t,.25))*np.exp(-t*35)
    return norm(fade_edges(x,.0005,.01),.38),0,0

# ---------- arrangement ----------
# MIDI note numbers. E minor: i - VI - III - VII, then i - VI - ii - V.
# Each bar has 16 sixteenth rows. Channels are intentionally dedicated.
CH = dict(lead=0, lead_harm=1, arp_a=2, arp_b=3, bass=4,
          pad_a=5, pad_b=6, pad_c=7, kick=8, snare=9, hat=10, perc=11, fx=12,
          echo=13)
pattern_notes={i:[] for i in range(BARS)}
def add(bar,ch,row,note,inst,vol=64,eff=0,param=0):
    # Percussion samples are triggered at their native rate with C-4.
    if ch in [CH['kick'],CH['snare'],CH['hat'],CH['perc'],CH['fx']] and note is not None:
        note = 60
    # FT2 volume column is 0..64; keep all musical dynamics in this range.
    vol = 0 if note is None else max(0,min(64,int(vol)))
    if ch == CH['echo']: inst=17
    elif ch == CH['arp_a']: inst=12
    elif ch == CH['arp_b']: inst=13
    elif ch == CH['pad_a']: inst=14
    elif ch == CH['pad_b']: inst=15
    elif ch == CH['pad_c']: inst=16
    pattern_notes[bar].append(dict(row=row,channel=ch,note=tracker_note(note) if note is not None else 97,
                                   instrument=inst,volume=vol,effect=eff,effect_param=param))

def add_cut(bar,ch,row,inst=0):
    # Effect 0x0C with parameter zero is a note cut at this row.
    pattern_notes[bar].append(dict(row=row,channel=ch,note=0,instrument=inst,
                                   volume=64,effect=12,effect_param=0))

# chord tones per bar (MIDI): root, third, fifth, seventh/color
chords=[(40,[52,55,59,62]),(36,[48,52,55,59]),(43,[55,59,62,67]),(38,[50,54,57,62]),
        (40,[52,55,59,62]),(36,[48,52,55,59]),(38,[50,53,57,60]),(47,[59,63,66,71])]
# Lead motif: syncopated, singable 2-bar phrase; notes are (row, midi, length in rows)
lead_a=[(0,76,2),(2,79,2),(4,83,3),(7,81,1),(8,79,2),(10,76,2),(12,74,2),(14,71,2)]
lead_b=[(0,72,2),(2,76,2),(4,79,3),(7,83,1),(8,81,2),(10,79,2),(12,76,2),(14,72,2)]
lead_c=[(0,79,2),(2,83,2),(4,86,3),(7,84,1),(8,83,2),(10,79,2),(12,74,2),(14,79,2)]
lead_d=[(0,74,2),(2,78,2),(4,81,3),(7,79,1),(8,78,2),(10,74,2),(12,69,2),(14,76,2)]
# D-minor break uses F natural; B-major cadence uses D#/F#/A# and resolves to E.
lead_break=[(0,77,2),(4,77,2),(8,76,4),(14,72,2)]
lead_cadence=[(0,75,2),(2,78,2),(4,83,3),(7,82,1),(8,78,2),(10,75,2),(12,71,2),(14,75,2)]
# Arpeggio patterns, chord-tone indexes; rests create space around lead
arp_patterns=[
    [0,1,2,3,2,1,0,2, 1,2,3,2,1,0,2,1],
    [0,2,1,3,2,0,1,2, 0,1,2,3,2,1,0,2],
    [0,1,2,3,1,2,0,2, 1,3,2,1,0,2,1,3],
    [0,2,3,1,2,0,1,2, 0,1,3,2,1,0,2,1],
]
for bar in range(BARS):
    root,tones=chords[bar]
    section=bar//4
    # Bass: driving eighth notes with octave pickup on row 14; lighter in break bar 6
    bass_rows=[0,2,4,6,8,10,12,14] if bar!=6 else [0,2,4,6,8,10,12,14]
    for j,r in enumerate(bass_rows):
        n=root + (12 if (j==7 and bar%2==1) else 0)
        if bar == 7 and r == 14:
            n = 46  # A#2 leading tone into the final dominant fifth
        # root is MIDI 35..43, tracker sample C4 => low bass
        add(bar,CH['bass'],r,n,3,vol=(34 if r%4==2 else 42) if bar==6 else 50)
        if bar in [3,7] and r==14:
            add(bar,CH['bass'],15,(42 if bar==7 else root+7),3,vol=48)
    # Pad on bar start, sustained via loop; retrigger halfway for movement
    for r in ([0,8] if bar in [0,4,6] else [0]):
        for k,n in enumerate(tones[:3]):
            add(bar,CH['pad_a']+k,r,n+12,4,vol=(20 if r==8 else 28) if bar==6 else 36)
    # Release pad voices at the barline; this prevents the dominant pad
    # from hanging over the E-minor downbeat when the song restarts.
    for k in range(3):
        add(bar,CH['pad_a']+k,15,None,4,vol=0)
    # Arp: continuous in chorus, sparser in second half / break
    pat=arp_patterns[bar%4]
    for r,ix in enumerate(pat):
        if bar==6 and r not in [0,2,4,7,8,10,12,14]:continue
        if bar==7 and r in [3,7,11,15]:continue
        n=tones[ix]+24  # bright register
        # alternating stereo arp channels, lower volume under lead
        ch=CH['arp_a'] if r%2==0 else CH['arp_b']
        add(bar,ch,r,n,2,vol=50 if bar<4 else 44)
    # Lead: bars 0-3 statement, 4-7 answer; leave bar 6 mostly open
    if bar==6:
        phrase=lead_break
    elif bar==7:
        phrase=lead_cadence
    else:
        phrase=[lead_a,lead_b,lead_c,lead_d][bar%4]
    for r,n,l in phrase:
        # harmony a third/sixth below on selected long notes, quiet
        add(bar,CH['lead'],r,n,1,vol=(54 if bar==6 else (64 if bar<4 else 60)))
        if l>=3 and bar not in [6] and (n-12)%12 in [t%12 for t in tones]:
            add(bar,CH['lead_harm'],r,n-12,1,vol=32)
        # note off after length; explicit offs make the pattern readable and prevent overlap
        if r+l<ROWS:add(bar,CH['lead'],r+l,None,1,vol=0)
    # A quiet dotted-eighth echo gives the lead space without a long sample tail.
    # It is written as ordinary tracker notes on its own channel.
    if bar != 7:
        for r,n,l in phrase:
            er=r+3
            if er < 15:
                add(bar,CH['echo'],er,n,1,vol=18 if bar!=6 else 14)
    if bar == 7:
        add(bar,CH['lead'],15,None,1,vol=0)
        add(bar,CH['lead_harm'],15,None,1,vol=0)
    # Drums
    for r in [0,8]:add(bar,CH['kick'],r,36,5,vol=58)
    if bar not in [6]:add(bar,CH['kick'],r if False else 11,36,5,vol=42)
    if bar in [3,7]:
        add(bar,CH['kick'],14,36,5,vol=46);add(bar,CH['kick'],15,36,5,vol=38)
    for r in [4,12]:add(bar,CH['snare'],r,38,6,vol=64 if bar!=6 else 44)
    # ghost snare and fills
    if bar in [3,7]:
        for r,v in [(13,30),(14,40),(15,52)]:add(bar,CH['snare'],r,38,6,vol=v)
    elif bar==6:
        add(bar,CH['snare'],15,38,6,vol=32)
    # hats: offbeat 8ths plus quiet 16ths in chorus
    for r in range(0,16,2):
        if bar==6 and r%4!=2:continue
        add(bar,CH['hat'],r,42,7 if r%4==2 else 8,vol=30 if r%4==0 else 40)
    if bar<4 or bar==7:
        for r in [3,7,11,15]:add(bar,CH['perc'],r,42,7,vol=20)
    # crash at section starts, tom fill at end
    if bar in [0,4]:add(bar,CH['fx'],0,49,9,vol=42)
    if bar in [3,7]:
        for r,n in [(12,50),(13,48),(14,46),(15,45)]:add(bar,CH['perc'],r,n,10,vol=38)
    # little terminal blip, answers the lead and leads back to bar 0
    if bar==7:
        for r,n,v in [(12,88,24),(13,91,26),(14,95,30),(15,98,34)]:
            add(bar,CH['fx'],r,n,11,vol=v)

# Final-bar articulation: end the bass and all fill voices before the restart.
# Keep a single short closed hat on the last sixteenth as a quiet pickup.
pattern_notes[7]=[c for c in pattern_notes[7] if not (c['row']==15 and c['channel'] in [4,8,9,11,12])]
add_cut(7,CH['bass'],15,3)
add(7,CH['hat'],15,60,8,vol=24)

# ---------- build module through persistent FT2 ----------
client=StdioMCP(['/usr/local/bin/ft2-clone','--mcp'],ROOT,timeout=120)
client.initialize()
def call(tool,**kw):
    result=client.call(tool,**kw)
    print(tool, result[:180],flush=True)
    return result

call('module_new',channels=16,name='NEON HANDSHAKE')
call('song_set',name='NEON HANDSHAKE',bpm=BPM,speed=SPEED,length=BARS,loop_start=0,channels=16)
for p in range(BARS):
    call('pattern_set_length',pattern=p,rows=ROWS)
    call('order_set',position=p,pattern=p)

samples=[]
def install(inst,name,maker,pan=128,vol=64,loop=False,tune=(104,16)):
    x,ls,ll=maker()
    pcm=save_wav(WORK/f'{inst:02d}_{name}.wav',x)
    # sample_load is robust for larger PCM and preserves source rate via relative note.
    call('sample_load',path=str(WORK/f'{inst:02d}_{name}.wav'),instrument=inst,sample=0)
    call('instrument_set',instrument=inst,name=name)
    # flags 16 = 16-bit; 17 adds forward loop. Keep 16-bit explicitly.
    flags=17 if loop else 16
    # Keep the loader's automatic C4 tuning (relative note + finetune).
    # Only change mix/loop fields; overriding tuning here would detune the sample.
    kw=dict(instrument=inst,sample=0,name=name[:22],volume=vol,panning=pan,
            loop_start=ls,loop_length=ll,flags=flags)
    if tune is not None:
        kw.update(finetune=tune[0],relative_note=tune[1])
    call('sample_set',**kw)
    samples.append((inst,name,len(pcm),ls,ll,flags))

install(1,'GLASS LEAD',make_lead,pan=112,vol=64,loop=False)
install(2,'PULSE ARPEGGIO',make_pluck,pan=144,vol=64)
install(3,'SUB BASS',make_bass,pan=128,vol=32)
install(4,'SOFT PAD',make_pad,pan=128,vol=46,loop=False)
install(5,'KICK',make_kick,pan=128,vol=34)
install(6,'SNARE',make_snare,pan=136,vol=64)
install(7,'OPEN HAT',lambda:make_hat(True),pan=160,vol=44)
install(8,'CLOSED HAT',lambda:make_hat(False),pan=104,vol=42)
install(9,'CRASH',make_crash,pan=152,vol=44)
install(10,'TOM',make_tom,pan=120,vol=56)
install(11,'BLIP',make_blip,pan=176,vol=40)
# Duplicated timbres provide stable instrument-level stereo after XM reload.
install(12,'ARP LEFT',make_pluck,pan=72,vol=64)
install(13,'ARP RIGHT',make_pluck,pan=184,vol=64)
install(14,'PAD LEFT',make_pad,pan=96,vol=46)
install(15,'PAD CENTER',make_pad,pan=128,vol=46)
install(16,'PAD RIGHT',make_pad,pan=160,vol=46)
install(17,'LEAD ECHO',make_lead,pan=190,vol=32)

# Write all cells in batches to keep transport overhead low.
for bar,cells in pattern_notes.items():
    # Resolve same-row collisions explicitly. A new note naturally retriggers a
    # voice, so an older off in that cell is redundant; otherwise preserve offs.
    grouped={}
    for c in cells: grouped.setdefault((c['row'],c['channel']),[]).append(c)
    resolved=[]
    for (row,ch),group in grouped.items():
        real=[c for c in group if c['note'] not in [0,97]]
        offs=[c for c in group if c['note']==97]
        cuts=[c for c in group if c['note']==0]
        if real:
            # Keep the last real note (the intended retrigger), discard redundant off.
            resolved.append(real[-1])
            # If there are multiple distinct real notes, retain all in row order only
            # when they are on different instruments; current score has no such case.
        else:
            resolved.extend(offs[-1:])
            resolved.extend(cuts[-1:])
    for c in sorted(resolved,key=lambda z:(z['row'],z['channel'])):
        kw=dict(pattern=bar,row=c['row'],channel=c['channel'],instrument=c['instrument'],
                volume=c['volume'],effect=c['effect'],effect_param=c['effect_param'])
        if c['note']==97:kw['note']='==='
        elif c['note']!=0:kw['note']=c['note']
        call('pattern_set_cell',**kw)

out=ROOT/'submission'/'tune.xm'
out.parent.mkdir(exist_ok=True)
call('module_save',path=str(out),format='xm')
call('module_render',path=str(WORK/'neon_raw.wav'),rate=44100,bits=16,amp=26,loops=1)
# Save a second render with more headroom for analysis if needed.
call('module_render',path=str(WORK/'neon_loops.wav'),rate=44100,bits=16,amp=26,loops=2)
client.close()
# Save source score in a readable sidecar (not needed by renderer).
with open(WORK/'score.json','w') as f:json.dump({'bpm':BPM,'speed':SPEED,'rows':ROWS,'bars':BARS,'chords':chords,'patterns':pattern_notes,'samples':samples},f,indent=2)
print('WROTE',out, out.stat().st_size)
