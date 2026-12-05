import numpy as np, wave, os, json, math, subprocess, sys
from pathlib import Path

SR = 44100
ROOT = Path('/workspace')
SMPL = ROOT/'scratch'/'samples'
SMPL.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(20250308)

def smooth(a, b, t):
    if b <= a: return (t >= b).astype(float)
    x = np.clip((t-a)/(b-a), 0, 1)
    return x*x*(3-2*x)

def norm(x, peak=0.9):
    x = np.asarray(x, dtype=np.float64)
    x -= np.mean(x)
    m = np.max(np.abs(x)) + 1e-12
    return x * (peak/m)

def save_wav(name, x):
    x = np.clip(x, -1, 1)
    # tiny de-click at the exact endpoints
    path = SMPL/name
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x*32767).astype('<i2').tobytes())
    return path

def adsr_baked(t, attack, hold, release, sustain=0.75):
    # Smooth attack, gentle decay to sustain, and a guaranteed silent endpoint.
    a = smooth(0, attack, t)
    r = 1-smooth(hold, hold+release, t)
    return a * (sustain + (1-sustain)*np.exp(-np.maximum(t-attack,0)*5)) * r

# ---- Original synthesized sound material ---------------------------------
samples = {}

# Kick: rounded pitch-drop thump with a short beater click.
t = np.arange(int(.42*SR))/SR
freq = 45 + 155*np.exp(-t/24)
tau = 0.028
phase = 2*np.pi*(45*t + 155*tau*(1-np.exp(-t/tau)))
body = np.sin(phase) + .22*np.sin(2*phase)*np.exp(-t*18)
env = np.minimum(t/.0015,1)*np.exp(-t*9.5)
click = rng.standard_normal(len(t))*np.exp(-t*240)*.22
kick = (body*env + click) * (1-smooth(.37,.42,t))
samples['kick'] = save_wav('01_kick.wav', norm(kick,.94))

# Snare: two resonant modes plus a bright noise wire.
t = np.arange(int(.30*SR))/SR
noise = rng.standard_normal(len(t))
noise = np.concatenate([[0],np.diff(noise)])
wire = noise*(.55*np.exp(-t*18)+.45*np.exp(-t*7))*(1-smooth(.25,.30,t))
tone = (np.sin(2*np.pi*185*t)+.45*np.sin(2*np.pi*332*t))*np.exp(-t*20)
snare = wire*.78 + tone*.55
samples['snare'] = save_wav('02_snare.wav', norm(snare,.80))

# Clap: three tiny room reflections into a short noise tail.
t = np.arange(int(.28*SR))/SR
noise = rng.standard_normal(len(t))
# simple band emphasis
bp = np.concatenate([[0],np.diff(noise)])
claps = np.zeros_like(t)
for start, amp in [(0,.8),(.011,.65),(.023,.75)]:
    u = np.maximum(t-start,0)
    claps += amp*np.exp(-np.maximum(t-start,0)*75)*(t>=start)
claps += .34*np.exp(-t*13)
clap = bp*claps*(1-smooth(.23,.28,t))
samples['clap'] = save_wav('03_clap.wav', norm(clap,.72))

# Closed hat: inharmonic metal plus a very short noise burst.
t = np.arange(int(.075*SR))/SR
n = rng.standard_normal(len(t)); n = np.concatenate([[0],np.diff(n)])
metal = sum(np.sin(2*np.pi*f*t + .3*i) for i,f in enumerate([4310,6170,8230,10900]))/4
hat = (n*.72 + metal*.55)*np.exp(-t*62)*(1-smooth(.058,.075,t))
samples['chh'] = save_wav('04_closed_hat.wav', norm(hat,.58))

# Open hat.
t = np.arange(int(.40*SR))/SR
n = rng.standard_normal(len(t)); n = np.concatenate([[0],np.diff(n)])
metal = sum(np.sin(2*np.pi*f*t + .3*i) for i,f in enumerate([4310,6170,8230,10900]))/4
oh = (n*.70 + metal*.48)*(np.exp(-t*10)+.22*np.exp(-t*3))*(1-smooth(.33,.40,t))
samples['ohh'] = save_wav('05_open_hat.wav', norm(oh,.54))

# Ride: a clear ping with a metallic upper spectrum.
t = np.arange(int(.72*SR))/SR
ride = np.zeros_like(t)
for i,f in enumerate([510,1033,1711,2630,4120,5980]):
    ride += (1/(1+i*.35))*np.sin(2*np.pi*f*t+i*.7)*np.exp(-t*(5.5+i*.7))
n = rng.standard_normal(len(t)); n=np.concatenate([[0],np.diff(n)])
ride += n*.12*np.exp(-t*14)
ride *= 1-smooth(.62,.72,t)
samples['ride'] = save_wav('06_ride.wav', norm(ride,.48))

# Rim / digital wood block.
t = np.arange(int(.10*SR))/SR
rim = sum(np.sin(2*np.pi*f*t)*np.exp(-t*(45+i*7)) for i,f in enumerate([780,1330,2210]))
rim += rng.standard_normal(len(t))*np.exp(-t*140)*.4
rim *= 1-smooth(.075,.10,t)
samples['rim'] = save_wav('07_rim.wav', norm(rim,.58))

# Crash.
t = np.arange(int(1.5*SR))/SR
n = rng.standard_normal(len(t)); n=np.concatenate([[0],np.diff(n)])
metal = sum(np.sin(2*np.pi*f*t+i)*np.exp(-t*(2.0+i*.25)) for i,f in enumerate([3200,4700,6900,9100,12100]))/5
crash = (n*.45+metal*.8)*(1-np.exp(-t*180))*np.exp(-t*2.4)*(1-smooth(1.25,1.5,t))
samples['crash'] = save_wav('08_crash.wav', norm(crash,.64))

# Bass: saturated saw/pulse hybrid, baked articulation.
t = np.arange(int(1.05*SR))/SR
f0=261.625565
saw=np.zeros_like(t); square=np.zeros_like(t)
for k in range(1,22):
    saw += np.sin(2*np.pi*f0*k*t)/(k**1.03)
for k in range(1,20,2):
    square += np.sin(2*np.pi*f0*k*t)/k
bass = .70*saw + .30*square + .25*np.sin(2*np.pi*f0*t)
bass = np.tanh(bass*1.35)
bass *= adsr_baked(t,.004,.52,.48,.72)
bass *= 1-smooth(.96,1.05,t)
samples['bass'] = save_wav('09_bass.wav', norm(bass,.90))

# Arp: glassy pulse/triangle pluck.
t = np.arange(int(.52*SR))/SR
arp=np.zeros_like(t)
for k in range(1,16):
    amp = (1/k**1.35) if k%2 else (0.42/k**1.2)
    arp += amp*np.sin(2*np.pi*f0*k*t + .15*k)
arp += .3*np.sin(2*np.pi*f0*2*t)
arp = np.tanh(arp*1.25)
arp *= adsr_baked(t,.002,.055,.43,.48)
arp *= 1-smooth(.46,.52,t)
samples['arp'] = save_wav('10_arp.wav', norm(arp,.75))

# Main lead: hollow PWM-like additive pulse and saw.
t = np.arange(int(1.25*SR))/SR
pulse=np.zeros_like(t); saw=np.zeros_like(t)
for k in range(1,14):
    # 25% pulse spectrum
    pulse += (np.sin(k*np.pi*.25)/(k))*np.sin(2*np.pi*f0*k*t)
    saw += np.sin(2*np.pi*f0*k*t+ .08*k)/(k**1.08)
lead = .68*pulse + .40*saw + .18*np.sin(2*np.pi*f0*t)
lead = np.tanh(lead*1.35)
lead *= adsr_baked(t,.006,.48,.70,.74)
lead *= 1-smooth(1.15,1.25,t)
samples['lead'] = save_wav('11_lead.wav', norm(lead,.95))

# Softer echo lead.
t = np.arange(int(1.05*SR))/SR
soft=np.zeros_like(t)
for k in range(1,11):
    soft += (1/k**1.55)*np.sin(2*np.pi*f0*k*t + .1*k)
soft += .35*np.sin(2*np.pi*f0*t)
soft *= adsr_baked(t,.014,.36,.62,.64)
soft *= 1-smooth(.96,1.05,t)
samples['soft'] = save_wav('12_soft_lead.wav', norm(soft,.66))

# Harmony bell.
t = np.arange(int(1.5*SR))/SR
bell = np.zeros_like(t)
for i,(ratio,amp) in enumerate([(1,1), (2.01,.42), (3.02,.20), (4.21,.12), (5.43,.07)]):
    bell += amp*np.sin(2*np.pi*f0*ratio*t)*np.exp(-t*(2.0+i*.42))
bell *= np.minimum(t/.003,1)*(1-smooth(1.30,1.5,t))
samples['bell'] = save_wav('13_bell.wav', norm(bell,.62))

# Pad: warm, slowly beating additive spectrum with baked ASR.
t = np.arange(int(2.4*SR))/SR
pad=np.zeros_like(t)
for k in range(1,11):
    pad += (1/k**1.35)*np.sin(2*np.pi*f0*k*t + .2*k)
    pad += .18*(1/k**1.2)*np.sin(2*np.pi*f0*k*1.0035*t + .4*k)
pad *= (1 + .08*np.sin(2*np.pi*4.2*t))
pad *= smooth(0,.18,t)*(1-smooth(1.78,2.4,t))
samples['pad'] = save_wav('14_pad.wav', norm(pad,.66))

# Full-build riser, exactly four bars at 150 BPM / speed 6.
def make_riser(seconds, name, peak):
    t=np.arange(int(seconds*SR))/SR
    n=rng.standard_normal(len(t)); n=np.concatenate([[0],np.diff(n)])
    fstart,fend=180,2800
    ph=2*np.pi*(fstart*t + (fend-fstart)*t*t/(2*seconds))
    sweep=np.sin(ph)+.4*np.sin(2*ph)
    env=np.clip(t/seconds,0,1)**1.7
    x=(n*.45+sweep*.32)*env
    x*=1-smooth(seconds-.035,seconds,t)
    return save_wav(name,norm(x,peak))
samples['riser'] = make_riser(6.4,'15_riser.wav',.55)
samples['riser_short'] = make_riser(1.6,'16_riser_short.wav',.42)

# Impact for the return of the main theme.
t=np.arange(int(1.8*SR))/SR
n=rng.standard_normal(len(t)); n=np.concatenate([[0],np.diff(n)])
impact=np.sin(2*np.pi*(48*t+22*t*t))*np.exp(-t*3.2)+n*.28*np.exp(-t*7)
impact*=1-smooth(1.5,1.8,t)
samples['impact']=save_wav('17_impact.wav',norm(impact,.82))

# ---- Tracker assembly -----------------------------------------------------
calls=[]
def call(name,args):
    calls.append({'name':name,'arguments':args})

call('module_new',{'channels':16,'name':'PHOSPHOR RUSH'})
inst_info = [
 (1,'Kick','kick',64,128), (2,'Snare','snare',50,128),
 (3,'Clap','clap',40,128), (4,'Closed Hat','chh',34,92),
 (5,'Open Hat','ohh',32,164), (6,'Ride','ride',28,184),
 (7,'Rim','rim',34,72), (8,'Crash','crash',32,128),
 (9,'Bass','bass',32,128), (10,'Glass Arp','arp',37,56),
 (11,'Pulse Lead','lead',48,128), (12,'Echo Lead','soft',32,196),
 (13,'Harmony Bell','bell',28,164), (14,'Neon Pad','pad',25,64),
 (15,'Build Riser','riser',26,128), (16,'Loop Riser','riser_short',23,128),
 (17,'Impact','impact',36,128), (18,'Neon Pad R','pad',25,192)
]
for idx,name,key,vol,pan in inst_info:
    call('sample_load',{'path':str(samples[key]),'instrument':idx})
    call('instrument_set',{'instrument':idx,'name':name})
    # All samples are 44.1 kHz and tuned so C-4 reproduces their natural pitch.
    call('sample_set',{'instrument':idx,'sample':0,'name':name,'volume':64,
                       'panning':pan,'finetune':100,'relative_note':40,
                       'loop_start':0,'loop_length':0,'flags':0})

call('song_set',{'name':'PHOSPHOR RUSH','bpm':150,'speed':6,'length':16,
                 'loop_start':0,'channels':16})
for p in range(16):
    call('pattern_set_length',{'pattern':p,'rows':64})
    call('order_set',{'position':p,'pattern':p})

# Note helpers: scientific MIDI, with C-4 = MIDI 60, matching our sample tuning.
NN=['C-','C#','D-','D#','E-','F-','F#','G-','G#','A-','A#','B-']
def nt(m):
    return f'{NN[m%12]}{m//12-1}'
def V(x):
    return max(16,min(80,16+int(round(64*x))))

# FT2's note volume column is the portable per-voice mixer here.  Sample
# volumes stay at unity; these trims set the balance in every XM renderer.
ITRIM = {
 1:.90, 2:.85, 3:.75, 4:.80, 5:.76, 6:.66, 7:.75, 8:.74,
 9:.62, 10:.90, 11:1.0, 12:.78, 13:.75, 14:.65, 15:.75,
 16:.68, 17:.78, 18:.65,
}
cells={}
def add(p,bar,step,ch,midi,inst,vel=1.0):
    row=bar*16+step
    vel = max(0.0, min(1.0, vel*ITRIM.get(inst,1.0)))
    key=(p,row,ch)
    cells[key]=(nt(midi) if midi is not None else 'C-4',inst,V(vel))
def drum(p,bar,step,ch,inst,vel=1.0):
    add(p,bar,step,ch,60,inst,vel)

# Harmony vocabulary.  Arp voicings deliberately sit above the bass.
CH = {
 'Dm':   {'arp':[62,65,69,72,76], 'bass':38, 'pad':[57,62], 'scale':[2,4,5,7,9,10,0]},
 'Bb':   {'arp':[58,62,65,69,72], 'bass':34, 'pad':[58,65], 'scale':[2,4,5,7,9,10,0]},
 'C':    {'arp':[60,64,67,74,76], 'bass':36, 'pad':[55,60], 'scale':[2,4,5,7,9,10,0]},
 'Gm':   {'arp':[58,62,65,69,74], 'bass':31, 'pad':[55,62], 'scale':[2,4,5,7,9,10,0]},
 'A':    {'arp':[61,64,67,69,73], 'bass':33, 'pad':[57,61], 'scale':[1,2,4,5,7,9,10]},
 'Asus': {'arp':[57,62,64,67,69], 'bass':33, 'pad':[57,62], 'scale':[2,4,5,7,9,10,0]},
 'F':    {'arp':[60,64,65,69,72], 'bass':29, 'pad':[53,60], 'scale':[2,4,5,7,9,10,0]},
 'Fa':   {'arp':[57,60,65,69,72], 'bass':29, 'pad':[53,60], 'scale':[2,4,5,7,9,10,0]},
 'Ce':   {'arp':[55,60,64,67,74], 'bass':28, 'pad':[55,60], 'scale':[2,4,5,7,9,10,0]},
 'Am':   {'arp':[57,60,64,67,72], 'bass':33, 'pad':[57,60], 'scale':[2,4,5,7,9,10,0]},
}
progs = {
 0:['Dm','Dm','Bb','C'],       1:['Dm','Dm','Bb','A'],
 2:['Dm','Dm','Bb','C'],       3:['Dm','Dm','Bb','A'],
 4:['Gm','Gm','Bb','C'],       5:['Gm','A','Dm','Dm'],
 6:['Bb','Fa','Ce','Dm'],      7:['Bb','C','Am','A'],
 8:['Dm','Bb','F','C'],        9:['Gm','Bb','Asus','A'],
 10:['Dm','Dm','Bb','C'],      11:['Dm','Dm','Bb','A'],
 12:['Bb','Fa','Ce','Dm'],     13:['Bb','C','Am','A'],
 14:['Dm','Dm','Bb','C'],      15:['Gm','A','Dm','A'],
}

# Arpeggios and pads.
arp_order=[0,1,2,3,4,3,2,1]
for p in range(16):
    for bar,chname in enumerate(progs[p]):
        c=CH[chname]
        # Pads articulate each harmony; thinner in the busiest climaxes.
        padvel = .90 if p in (0,8) else (.64 if p in (9,14,15) else .48)
        add(p,bar,0,13,c['pad'][0],14,padvel)
        add(p,bar,0,14,c['pad'][1],18,padvel*.86)
        # Main arp: eighth notes, alternating hands on the offbeat sixteenths.
        for j,step in enumerate(range(0,16,2)):
            note=c['arp'][arp_order[j]]
            v=.70 if p in (0,8) else .61
            if step in (0,8): v+=.09
            add(p,bar,step,9,note,10,v)
        if p not in (8,):
            for j,step in enumerate([3,7,11,15]):
                note=c['arp'][[1,2,3,4][j]]+12
                add(p,bar,step,10,note,12,.34 if p not in (0,9) else .25)
        else:
            # In the breakdown the right hand answers only twice per bar.
            for step,idx in [(6,3),(14,4)]:
                add(p,bar,step,10,c['arp'][idx]+12,13,.32)

# Bass figures.
def bass_bar(p,bar,chname,style='main'):
    c=CH[chname]; r=c['bass']
    if style=='sparse':
        events=[(0,r,1.0),(8,r+7,.72)]
    elif style=='drive':
        events=[(0,r,1.0),(2,r,.70),(4,r+12,.76),(6,r,.68),
                (8,r,1.0),(10,r+7,.72),(12,r+12,.78),(14,r+7,.72)]
    else:
        events=[(0,r,1.0),(3,r,.72),(6,r+12,.80),(8,r,.96),
                (11,r+7,.72),(14,r+12,.78)]
    for step,note,v in events:
        # Keep the low bass in a solid D2-A2 region.
        while note>50: note-=12
        add(p,bar,step,8,note,9,v)
for p in range(16):
    if p in (0,8):
        continue
    for bar,chname in enumerate(progs[p]):
        style='drive' if p in (6,7,12,13) else 'main'
        if p==1 and bar<2: style='sparse'
        if p==9 and bar<1: style='sparse'
        if p in (14,15) and bar>=2: style='sparse'
        bass_bar(p,bar,chname,style)
# Intro: a single warm root, then the bass enters in bar four.
bass_bar(0,3,'C','main')
# Breakdown roots enter halfway through.
bass_bar(8,2,'F','sparse'); bass_bar(8,3,'C','main')

# Drums.
def drums(p,bar,energy=2,fill=False):
    for st in (0,4,8,12):
        drum(p,bar,st,0,1,.98 if st in (0,8) else .90)
    if energy>=3 and bar%2==1:
        drum(p,bar,14,0,1,.66)
    drum(p,bar,4,1,2,.84); drum(p,bar,12,1,2,.90)
    if energy>=2:
        drum(p,bar,4,2,3,.63); drum(p,bar,12,2,3,.68)
    if energy==1:
        steps=range(0,16,2)
        for st in steps: drum(p,bar,st,3,4,.43 if st%4==0 else .33)
    else:
        for st in range(16):
            v=(.53 if st%4==0 else .42 if st%2==0 else .29)
            if energy>=3 and st%2: v+=.04
            drum(p,bar,st,3,4,v)
    if energy>=2:
        drum(p,bar,14,4,5,.40 if bar%2==0 else .50)
    if energy>=3:
        for st in range(0,16,2):
            drum(p,bar,st,5,6,.25 if st%4 else .34)
    if fill and bar==3:
        for st,v in [(12,.45),(13,.57),(14,.72),(15,.88)]:
            drum(p,bar,st,1,2,v)
        drum(p,bar,15,6,7,.55)

for p,e in [(1,1),(2,2),(3,2),(4,3),(5,2),(6,2),(7,3),(10,3),(11,3),(12,3),(13,3)]:
    for bar in range(4):
        drums(p,bar,e,fill=(p in (5,13) and bar==3))
# Intro: downbeat, negative space, then a gathering beat.
drum(0,0,0,0,1,.82); drum(0,0,0,7,8,.32)
for st in (0,4,8,12): drum(0,2,st,0,1,.74)
for st in range(0,16,2): drum(0,2,st,3,4,.26)
for bar in (2,3):
    if bar==3:
        for st in (0,4,8,12): drum(0,bar,st,0,1,.88)
        drum(0,bar,12,1,2,.68)
        for st in range(16): drum(0,bar,st,3,4,.25 if st%2 else .40)
        for st,v in [(13,.36),(14,.50),(15,.66)]:
            drum(0,bar,st,1,2,v)
# Breakdown and build are custom.
for st in (0,8): drum(8,2,st,0,1,.66)
for st in range(0,16,2): drum(8,2,st,3,4,.22)
for st in (0,4,8,12): drum(8,3,st,0,1,.78)
drum(8,3,12,1,2,.58)
for st in range(16): drum(8,3,st,3,4,.22 if st%2 else .34)
# Build: one bar sparse, one full, then an accelerating snare roll.
drums(9,0,1)
drums(9,1,2)
drums(9,2,2)
for st in (0,4,8,12): drum(9,3,st,0,1,.94)
for st in range(8,16):
    drum(9,3,st,1,2,.38+(st-8)*.065)
    drum(9,3,st,2,3,.22+(st-8)*.035)
for st in range(16): drum(9,3,st,3,4,.30 if st%2 else .46)
drum(9,0,0,7,8,.36)
# Outro and turnaround strip the kit back in stages.
for bar in range(4):
    if bar<2: drums(14,bar,2)
    elif bar==2:
        for st in (0,4,8,12): drum(14,bar,st,0,1,.80)
        for st in range(0,16,2): drum(14,bar,st,3,4,.30)
    else:
        for st in (0,8): drum(14,bar,st,0,1,.68)
        for st in (0,4,8,12): drum(14,bar,st,3,4,.28)
for bar in range(4):
    if bar<2: drums(15,bar,2)
    elif bar==2:
        for st in (0,4,8,12): drum(15,bar,st,0,1,.84)
        drum(15,bar,12,1,2,.68)
        for st in range(0,16,2): drum(15,bar,st,3,4,.32)
    else:
        for st in (0,8): drum(15,bar,st,0,1,.86)
        for st in range(16): drum(15,bar,st,3,4,.25 if st%2 else .38)
        for st in range(8,16):
            drum(15,bar,st,1,2,.34+(st-8)*.07)
        drum(15,bar,15,6,7,.58)
# Section markers.
for p in (2,6,10,12,14):
    drum(p,0,0,7,8,.48 if p!=10 else .62)
drum(10,0,0,15,17,.70)
drum(0,0,0,15,17,.25)

# FX automation by sample triggers (the build riser is exactly one pattern).
add(9,0,0,15,60,15,.76)
add(15,3,0,15,60,16,.48)

# ---- Melody ---------------------------------------------------------------
# Tuple: (step, MIDI note, conceptual length in 16ths, velocity)
A1 = [
 [(0,69,2,.92),(2,74,2,.90),(4,77,1,.93),(5,76,1,.77),(6,74,2,.88),(8,72,2,.82),(10,69,2,.82),(12,76,2,.88),(14,77,2,.90)],
 [(0,81,3,.99),(3,79,1,.80),(4,77,2,.91),(6,76,2,.84),(8,74,4,.93),(12,72,2,.78),(14,74,2,.86)],
 [(0,74,2,.90),(2,77,2,.92),(4,81,2,.98),(6,79,2,.85),(8,77,2,.89),(10,74,2,.82),(12,72,2,.79),(14,69,2,.80)],
 [(0,67,2,.79),(2,69,2,.83),(4,72,2,.88),(6,74,2,.91),(8,76,4,.96),(12,74,2,.82),(14,72,2,.80)],
]
A2 = [
 A1[0],
 [(0,81,3,1.0),(3,79,1,.82),(4,77,2,.93),(6,76,2,.86),(8,74,4,.94),(12,76,2,.84),(14,77,2,.90)],
 [(0,74,2,.90),(2,77,2,.93),(4,81,2,.99),(6,84,2,1.0),(8,81,2,.94),(10,79,2,.84),(12,77,2,.85),(14,74,2,.82)],
 [(0,73,2,.88),(2,76,2,.90),(4,81,2,.96),(6,79,2,.85),(8,76,2,.90),(10,73,2,.80),(12,69,2,.78),(14,73,2,.86)],
]
A3 = [
 [(0,74,2,.90),(2,79,2,.93),(4,82,2,.98),(6,81,2,.86),(8,79,2,.90),(10,77,2,.84),(12,74,2,.83),(14,76,2,.85)],
 [(0,77,3,.92),(3,74,1,.78),(4,72,2,.82),(6,74,2,.86),(8,77,4,.94),(12,76,2,.80),(14,74,2,.80)],
 [(0,77,2,.92),(2,81,2,.96),(4,84,2,1.0),(6,82,2,.90),(8,81,2,.94),(10,77,2,.85),(12,74,2,.80),(14,77,2,.85)],
 [(0,76,2,.88),(2,79,2,.92),(4,84,2,.99),(6,83,2,.88),(8,81,4,.96),(12,79,2,.84),(14,76,2,.84)],
]
A4 = [
 [(0,82,2,.96),(2,81,2,.88),(4,79,2,.90),(6,77,2,.84),(8,74,2,.85),(10,77,2,.84),(12,79,2,.90),(14,81,2,.92)],
 [(0,76,2,.88),(2,73,2,.82),(4,76,2,.90),(6,79,2,.93),(8,81,4,.99),(12,79,2,.84),(14,76,2,.84)],
 [(0,74,2,.88),(2,77,2,.93),(4,81,3,1.0),(6,79,1,.80),(8,77,2,.90),(10,76,2,.84),(12,74,4,.90)],
 [(0,72,2,.78),(2,74,2,.84),(4,76,2,.88),(6,77,2,.90),(8,76,2,.84),(10,74,2,.82),(12,76,2,.86)],
]
B1 = [
 [(0,77,4,.96),(4,81,2,1.0),(6,84,2,1.0),(8,82,4,.97),(12,81,4,.93)],
 [(0,81,2,.94),(2,79,2,.86),(4,77,4,.94),(8,76,2,.84),(10,77,2,.88),(12,81,4,.98)],
 [(0,79,4,.95),(4,76,2,.85),(6,74,2,.82),(8,72,4,.90),(12,74,2,.84),(14,76,2,.90)],
 [(0,77,4,.96),(4,76,2,.84),(6,74,2,.86),(8,69,4,.84),(12,72,2,.82),(14,74,2,.90)],
]
B2 = [
 [(0,86,4,1.0),(4,84,2,.96),(6,82,2,.94),(8,81,4,.97),(12,77,4,.90)],
 [(0,79,4,.94),(4,81,2,.96),(6,79,2,.88),(8,76,4,.92),(12,74,4,.84)],
 [(0,76,2,.88),(2,81,2,.96),(4,84,4,1.0),(8,83,2,.94),(10,81,2,.90),(12,79,4,.93)],
 [(0,81,2,.96),(2,79,2,.88),(4,76,2,.88),(6,73,2,.85),(8,74,2,.86),(10,76,2,.90),(12,77,2,.92),(14,79,2,.96)],
]
BREAK = [
 [(0,74,4,.70),(8,81,4,.72)],
 [(0,77,4,.70),(8,74,4,.66)],
 [(0,69,4,.63),(8,72,4,.67)],
 [(0,76,4,.70),(8,79,4,.74)],
]
BUILD = [
 [(0,74,2,.75),(4,77,2,.80),(8,79,2,.84),(12,82,2,.90)],
 [(0,77,2,.82),(4,79,2,.86),(8,81,2,.90),(12,84,2,.96)],
 [(0,76,2,.82),(4,79,2,.87),(8,81,2,.92),(12,85,2,.98)],
 [(0,86,2,1.0),(4,85,2,.94),(8,81,2,.91),(12,73,2,.84)],
]
OUTRO = [
 [(0,74,4,.80),(4,77,2,.82),(8,81,4,.88)],
 [(0,77,4,.80),(4,76,2,.74),(8,74,4,.78)],
 [(0,74,4,.77),(8,77,4,.82)],
 [(0,76,4,.80),(4,74,2,.73),(8,72,4,.75)],
]
TURN = [
 [(0,74,4,.81),(4,79,2,.84),(8,82,4,.90)],
 [(0,81,4,.92),(4,79,2,.82),(8,76,2,.82),(12,73,2,.80)],
 [(0,74,4,.84),(4,77,2,.86),(8,81,4,.94),(12,86,2,.98)],
 [(0,85,4,.96),(4,81,2,.87),(8,76,2,.82),(12,69,2,.82)],
]
melodies={2:A1,3:A2,4:A3,5:A4,6:B1,7:B2,8:BREAK,9:BUILD,10:A1,11:A2,12:B1,13:B2,14:OUTRO,15:TURN}

def add_melody(p,data,harmony=False):
    for bar,notes in enumerate(data):
        for step,note,length,vel in notes:
            inst=12 if p==8 else 11
            add(p,bar,step,11,note,inst,vel)
            if harmony and length>=2:
                scale=CH[progs[p][bar]]['scale']
                candidates=[]
                for interval in (3,4):
                    h=note-interval
                    if h%12 in scale:
                        candidates.append(h)
                if candidates:
                    # Prefer the closest diatonic third below.
                    h=max(candidates)
                    add(p,bar,step,12,h,12,vel*.48)
for p,data in melodies.items():
    add_melody(p,data,harmony=(p in (10,11,12,13)))
# Intro teaser and tiny startup signature.
for step,note,length,vel in A1[0][:6]:
    add(1,0,step,11,note,12,vel*.75)
for step,note,length,vel in A1[1][:4]:
    add(1,1,step,11,note,12,vel*.70)
for bar,note in [(0,86),(1,81),(2,84)]:
    add(0,bar,0,12,note,13,.34)

# Emit note cells in deterministic order.
for (p,row,ch),(note,inst,vol) in sorted(cells.items()):
    call('pattern_set_cell',{'pattern':p,'row':row,'channel':ch,'note':note,
                             'instrument':inst,'volume':vol})
call('module_save',{'path':str(ROOT/'submission'/'tune.xm'),'format':'xm'})

batch=ROOT/'scratch'/'build_calls.json'
batch.write_text(json.dumps(calls))
print(f'Wrote {len(calls)} tracker calls and {len(samples)} samples')
