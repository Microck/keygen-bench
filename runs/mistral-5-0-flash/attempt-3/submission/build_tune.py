"""NEON CIPHER -- original tracker composition and PCM instrument foundry.
Writes a standard XM 1.04 module; all music is in patterns and instruments.
"""
from pathlib import Path
import struct, math, json
import numpy as np

OUT=Path('/workspace/work')
SR=8363  # FT2's default C-4 sample rate; pitch is handled by tracker notes
NCH=12
BPM=150
SPEED=3
ROWS=16

# ---------- utilities ----------
def xs(s,n,pad=b' '):
    return str(s).encode('ascii','replace')[:n].ljust(n,pad)

def midi_name(m):
    names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    return f'{names[m%12]}-{m//12-1}'

def note_byte(m):
    if m==97:return 97  # key off
    # XM note 49 is C-4 (MIDI 60), the reference pitch of our PCM.
    return int(m-12+1)

def delta_encode(q,bits=16):
    q=np.asarray(q)
    if bits==16:
        z=q.astype(np.int32)
        d=np.diff(np.r_[0,z]).astype(np.int32)
        return ((d+32768)%65536-32768).astype('<i2').tobytes()
    z=q.astype(np.int16)
    d=np.diff(np.r_[0,z]).astype(np.int16)
    return ((d+128)%256-128).astype(np.int8).tobytes()

def fade_edges(x,attack=32,release=64):
    x=np.array(x,dtype=np.float64,copy=True)
    a=min(attack,len(x)//4); r=min(release,len(x)//4)
    if a>0:x[:a]*=np.linspace(0,1,a,endpoint=False)
    if r>0:x[-r:]*=np.linspace(1,0,r,endpoint=False)
    return x

def normalize(x,peak=.85):
    x=np.asarray(x,dtype=np.float64)
    m=np.max(np.abs(x))
    return x*(peak/m) if m>1e-12 else x

def osc_phase(freq,n,sr=SR,phase=0.):
    return 2*np.pi*(freq*np.arange(n)/sr+phase)

def polyblep_saw(freq,n,sr=SR,phase=0.):
    # Band-limited-ish saw with polynomial edge correction, original synthesis.
    dt=freq/sr
    t=(np.arange(n)*dt+phase)%1.0
    y=2*t-1
    # polyblep at wrap and at the discontinuity
    def blep(t,dt):
        z=np.zeros_like(t)
        m=t<dt
        if np.any(m):
            u=t[m]/dt;z[m]=u+u-u*u-1
        m=t>1-dt
        if np.any(m):
            u=(t[m]-1)/dt;z[m]=u*u+u+u+1
        return z
    return y-blep(t,dt)

def polyblep_square(freq,n,sr=SR,phase=0.,duty=.5):
    dt=freq/sr
    t=(np.arange(n)*dt+phase)%1.0
    y=np.where(t<duty,1.,-1.)
    def blep(t,dt):
        z=np.zeros_like(t)
        m=t<dt
        if np.any(m):
            u=t[m]/dt;z[m]=u+u-u*u-1
        m=t>1-dt
        if np.any(m):
            u=(t[m]-1)/dt;z[m]=u*u+u+u+1
        return z
    return y+blep(t,dt)-blep((t+1-duty)%1.,dt)

def onepole_lp(x,cutoff,sr=SR):
    # simple original one-pole low pass; cutoff can be scalar
    a=math.exp(-2*math.pi*cutoff/sr)
    y=np.empty_like(x);prev=0.
    for i,v in enumerate(x):
        prev=(1-a)*v+a*prev;y[i]=prev
    return y

def noise(n,seed):
    return np.random.default_rng(seed).uniform(-1,1,n)

# ---------- instrument PCM ----------
# Each instrument has one sample, with C-4 as its reference pitch.
# Sustained melodic samples use an integer number of cycles in their loop.
instruments=[]

def add_inst(name,q,loop=None,pan=128,volume=64,bits=16,relative=0,finetune=0):
    """q is floating PCM in [-1,1]; loop=(start,length) in sample frames."""
    q=np.asarray(q,dtype=np.float64)
    if bits==16:
        pcm=np.round(np.clip(q,-.999,.999)*32767).astype(np.int16)
        typ=16
        length=len(pcm)*2
    else:
        pcm=np.round(np.clip(q,-.999,.999)*127).astype(np.int8)
        typ=0
        length=len(pcm)
    if loop is None:
        ls=ll=0;flags=0
    else:
        ls,ll=loop
        ls=int(ls)*(2 if bits==16 else 1);ll=int(ll)*(2 if bits==16 else 1)
        flags=1
    instruments.append(dict(name=name,pcm=pcm,bits=bits,typ=typ,length=length,
                            loop_start=ls,loop_length=ll,flags=flags,pan=pan,
                            volume=volume,relative=relative,finetune=finetune))
    return len(instruments) # XM instrument number, 1-based

# Melodic loop lengths are exact periods at C-4 (261.625565 Hz), with a
# short crossfade-free integer-cycle loop. The tracker transposes these.
C4=261.6255653005986

def periodic_sample(kind,cycles=16,amp=.7,phase=0.,duty=.5,bright=1.):
    # Choose an integer number of samples per cycle close to SR/C4, then
    # set the sample's relative tuning through finetune if needed. Using a
    # rational period keeps loop joins click-free.
    period=SR/C4
    nper=round(period)
    n=nper*cycles
    # Use exact C4 phase increment, and make loop length an integer number
    # of *sampled* cycles by adjusting the generated frequency minutely.
    f=SR*cycles/n
    t=np.arange(n)/SR
    ph=2*np.pi*f*t+phase
    if kind=='sine':
        x=np.sin(ph)
        x+=.16*np.sin(2*ph+.2)+.07*np.sin(3*ph+.4)
    elif kind=='glass':
        x=np.sin(ph)+.32*np.sin(2*ph)+.17*np.sin(3*ph)+.08*np.sin(5*ph)
        x+=.05*np.sin(7*ph)
    elif kind=='square':
        x=polyblep_square(f,n,duty=duty,phase=phase/(2*np.pi))
        # soften the very top without destroying the chiptune edge
        x=onepole_lp(x,5000*bright)
    elif kind=='saw':
        x=polyblep_saw(f,n,phase=phase/(2*np.pi))
        x=onepole_lp(x,4200*bright)
    elif kind=='triangle':
        # bandlimited-ish triangle from odd harmonics
        x=np.zeros(n)
        for k in range(1,12,2):
            x+=((-1)**((k-1)//2))*np.sin(k*ph)/(k*k)
        x*=8/(np.pi*np.pi)
    else:raise ValueError(kind)
    x=normalize(x,amp)
    # loop whole buffer; all components are periodic over it (apart from
    # tiny filter state at the first few samples, faded into the loop).
    return x,n

# One-shot melodic PCM: the envelope is part of the sample data. This
# avoids indefinitely accumulating looped voices on the limited channels.
def oneshot_sample(kind,duration,amp=.6,attack=.006,decay=5.,release=.06,duty=.5,bright=1.):
    """A pitched C-4 one-shot with a tracker-friendly amplitude contour.

    The contour is deliberately normalized to its sustain level: tracker
    transposition changes duration, not the intended note-to-note balance.
    """
    n=max(32,int(SR*duration));t=np.arange(n)/SR
    ph=2*np.pi*C4*t
    if kind=='sine':
        x=np.sin(ph)+.16*np.sin(2*ph+.2)+.07*np.sin(3*ph+.4)
    elif kind=='glass':
        x=np.sin(ph)+.32*np.sin(2*ph)+.17*np.sin(3*ph)+.08*np.sin(5*ph)+.05*np.sin(7*ph)
    elif kind=='square':
        x=polyblep_square(C4,n,duty=duty)
        x=onepole_lp(x,5000*bright);x-=np.mean(x)
    elif kind=='saw':
        x=polyblep_saw(C4,n)
        x=onepole_lp(x,4200*bright);x-=np.mean(x)
    elif kind=='triangle':
        x=np.zeros(n)
        for k in range(1,12,2):x+=((-1)**((k-1)//2))*np.sin(k*ph)/(k*k)
        x*=8/(np.pi*np.pi)
    else:raise ValueError(kind)
    # 8 ms attack, a broad sustain plateau, then an exponential release.
    # The last 12% is always faded fully to zero for clean retriggering.
    a=max(2,int(attack*SR));r=max(8,int(max(release,.035)*SR))
    sustain_start=a
    release_start=max(sustain_start+1,n-r)
    env=np.ones(n)
    env[:a]=np.linspace(0,1,a,endpoint=False)
    if release_start<n:
        u=np.linspace(0,1,n-release_start)
        env[release_start:]=(1-u)**1.7
    # A gentle decay keeps plucks alive without making them disappear.
    env*=np.exp(-decay*t*.12)
    x=normalize(x*env,amp)
    return fade_edges(x,max(2,a//2),max(4,min(r//2,64)))


# Octave-specific one-shots keep every register at a useful duration.
# Low samples are shorter in source frames; high samples are longer, so the
# tracker's pitch-dependent playback produces a consistent musical envelope.
def pitched_set(prefix,kind,amp,attack,decay,release,duty=.5,bright=1.,pan=128,vol=58,specs=None):
    ids=[]
    if specs is None:
        specs=[('low',36,.30),('mid',48,.48),('high',60,.72),('top',72,1.05)]
    for label,mid,dur in specs:
        q=oneshot_sample(kind,dur,amp,attack,decay,release,duty,bright)
        ids.append(add_inst(f'{prefix} {label}',q,pan=pan,volume=vol,relative=0))
    return ids


# Instead of relying on relative-note maps (which are unavailable through
# the API), each register gets its own instrument and the score selects it.
BASS_SET=pitched_set('01 SUB', 'sine',.82,.006,5.,.12,pan=128,vol=58,
    specs=[('low',36,.20),('mid',48,.34),('high',60,.52),('top',72,.78)])
BASS2_SET=pitched_set('02 SAW', 'saw',.60,.006,6.,.10,bright=.8,pan=128,vol=48,
    specs=[('low',36,.18),('mid',48,.30),('high',60,.46),('top',72,.68)])
ARP_SET=pitched_set('03 GLASS', 'glass',.52,.003,10.,.09,pan=232,vol=54,
    specs=[('low',36,.22),('mid',48,.34),('high',60,.52),('top',72,.78)])
LEAD_SET=pitched_set('04 PULSE', 'square',.48,.008,3.5,.16,duty=.5,bright=.8,pan=128,vol=62,
    specs=[('low',36,.32),('mid',48,.48),('high',60,.72),('top',72,1.05)])
PAD_SET=pitched_set('05 TRI', 'triangle',.42,.035,2.5,.24,pan=24,vol=44,
    specs=[('low',36,.40),('mid',48,.62),('high',60,.90),('top',72,1.20)])
SPARK_SET=pitched_set('06 SPARK', 'sine',.32,.006,6.,.14,pan=248,vol=40,
    specs=[('low',36,.28),('mid',48,.44),('high',60,.68),('top',72,.96)])
# Aliases used by the score; register-aware helpers below choose the set.
BASS=BASS_SET[1];BASS2=BASS2_SET[1];ARP=ARP_SET[1];LEAD=LEAD_SET[1];PAD=PAD_SET[1];SPARK=SPARK_SET[1]

# One-shot drums and effects. These are intentionally short, with the
# envelope shaped into the PCM because this FT2 API has no envelope editor.
def drum_kick():
    n=int(SR*.20);t=np.arange(n)/SR
    f=48+125*np.exp(-t*42)
    ph=2*np.pi*np.cumsum(f)/SR
    env=np.exp(-t*24)
    x=np.sin(ph)*env
    x+=.20*noise(n,11)*np.exp(-t*180)
    x+=.15*np.sin(2*np.pi*78*t)*np.exp(-t*30)
    return fade_edges(normalize(x,.92),8,60)

def drum_snare():
    n=int(SR*.16);t=np.arange(n)/SR
    x=.80*noise(n,22)*np.exp(-t*30)
    x+=.25*np.sin(2*np.pi*190*t)*np.exp(-t*32)
    x+=.16*np.sin(2*np.pi*340*t)*np.exp(-t*40)
    x=np.r_[0,np.diff(x)]*.85+x*.25
    return fade_edges(normalize(x,.82),4,60)

def drum_hat(open_=False):
    n=int(SR*(.12 if open_ else .045));t=np.arange(n)/SR
    z=noise(n,33 if open_ else 34)
    x=np.r_[0,np.diff(z)]*.85
    for f in [4137,5271,6933,8411]:x+=.08*np.sign(np.sin(2*np.pi*f*t))
    x*=np.exp(-t*(38 if open_ else 95))
    return fade_edges(normalize(x,.48 if open_ else .40),2,24)

def drum_clap():
    n=int(SR*.14);t=np.arange(n)/SR
    z=noise(n,44);env=np.zeros(n)
    for delay,amp in [(0,.8),(.012,.65),(.025,.5),(.042,1.)]:
        env+=amp*np.exp(-np.maximum(0,t-delay)*60)*(t>=delay)
    x=np.r_[0,np.diff(z)]*env*.8
    return fade_edges(normalize(x,.68),2,50)

def fx_riser():
    n=int(SR*.55);t=np.arange(n)/SR
    z=noise(n,55);f=240+2200*(t/t[-1])**2
    ph=2*np.pi*np.cumsum(f)/SR
    env=np.sin(np.pi*np.clip(t/t[-1],0,1))**1.5
    x=(.32*np.sin(ph)+.22*np.r_[0,np.diff(z)])*env
    return fade_edges(normalize(x,.36),12,70)

def fx_zap():
    n=int(SR*.18);t=np.arange(n)/SR
    f=2200*np.exp(-t*14)+120
    ph=2*np.pi*np.cumsum(f)/SR
    x=(np.sign(np.sin(ph))*.35+np.sin(ph)*.65)*np.exp(-t*22)
    return fade_edges(normalize(x,.48),4,50)

KICK=add_inst('07  KICK / pitch drop',drum_kick(),pan=128,volume=64)
SNARE=add_inst('08  SNARE / noise + body',drum_snare(),pan=128,volume=62)
HAT=add_inst('09  HAT / closed',drum_hat(False),pan=192,volume=52)
OHAT=add_inst('10  HAT / open',drum_hat(True),pan=224,volume=44)
CLAP=add_inst('11  CLAP / multi tap',drum_clap(),pan=160,volume=52)
RISER=add_inst('12  FX / riser',fx_riser(),pan=128,volume=40)
ZAP=add_inst('13  FX / zap',fx_zap(),pan=128,volume=40)

# Select the instrument whose source envelope is appropriate for a note.
# Sets are ordered low/mid/high/top with relative-note metadata retained for
# readability; selection is explicit so the module remains portable.
def reg_inst(note,kind):
    sets={'bass':BASS_SET,'bass2':BASS2_SET,'arp':ARP_SET,'lead':LEAD_SET,'pad':PAD_SET,'spark':SPARK_SET}
    arr=sets[kind]
    if note<43:return arr[0]
    if note<55:return arr[1]
    if note<67:return arr[2]
    return arr[3]

# ---------- score ----------
# One pattern = one 4/4 bar = 16 rows. At speed 6 / 150 BPM a row is
# 0.05 s, so a bar is 0.8 s and the 32-bar loop is 25.6 s. For a longer
# keygen loop the order list repeats the 32-bar form twice (51.2 s).
patterns=[]
def new_pattern(name,rows=ROWS):
    patterns.append({'name':name,'rows':rows,'events':[]})
    return len(patterns)-1

def ev(p,row,ch,note=None,inst=None,vol=None,fx=None,fp=None):
    if 0<=row<patterns[p]['rows']:
        patterns[p]['events'].append((row,ch,note,inst,vol,fx,fp))

def release(p,row,ch):
    # XM key-off (note 97) ends the current voice; one-shot PCM also has
    # its own zero-ended release, so this is a score-level articulation.
    ev(p,row,ch,97,None,None,None,None)

CHORDS={
 'Am':[57,60,64,69], 'F':[53,57,60,65], 'C':[55,60,64,67],
 'G':[55,59,62,67], 'Dm':[50,53,57,62], 'E':[52,56,59,64],
 'Em':[52,55,59,64],
}
ROOT={'Am':45,'F':41,'C':48,'G':43,'Dm':38,'E':40,'Em':40}

def reg_inst(note,kind):
    sets={'bass':BASS_SET,'bass2':BASS2_SET,'arp':ARP_SET,'lead':LEAD_SET,'pad':PAD_SET,'spark':SPARK_SET}
    arr=sets[kind]
    if note<43:return arr[0]
    if note<55:return arr[1]
    if note<67:return arr[2]
    return arr[3]

# All drum one-shots are triggered at C-4, their native sample pitch.
def drums(p,style='main',fill=False,intro=False):
    if intro:
        kicks=[0,8];snares=[];hats=list(range(0,16,2))
    elif style=='break':
        kicks=[0,5,8,12];snares=[4,12];hats=list(range(0,16,1))
    elif style=='drive':
        kicks=[0,3,4,7,8,11,12,15];snares=[4,12];hats=list(range(0,16,1))
    else:
        kicks=[0,3,4,8,11,12];snares=[4,12];hats=list(range(0,16,1))
    for r in kicks:ev(p,r,0,60,KICK,58)
    for r in snares:
        ev(p,r,1,60,SNARE,48)
        # Clap is a separate voice, not a second event in the same cell.
        if style in ('drive','break'):ev(p,r,11,60,CLAP,25)
    for r in hats:
        v=25 if r%4==2 else (18 if r%2==0 else 12)
        ev(p,r,2,60,HAT,v)
    if fill:
        # Fill uses the clap channel for its extra snare taps.
        for r in [13,14,15]:
            if r not in snares:ev(p,r,11,60,SNARE,24+(r-13)*5)
        if 14 not in hats:ev(p,14,2,60,OHAT,25)
        else:
            # Replace the closed hat with an open hat at the fill peak.
            patterns[p]['events']=[e for e in patterns[p]['events'] if not (e[0]==14 and e[1]==2)]
            ev(p,14,2,60,OHAT,25)
    if style=='drive' and 15 not in hats:
        ev(p,15,2,60,OHAT,22)
    elif style=='drive':
        patterns[p]['events']=[e for e in patterns[p]['events'] if not (e[0]==15 and e[1]==2)]
        ev(p,15,2,60,OHAT,22)


def bass(p,chord,style='main',octave=False):
    root=ROOT[chord]
    if style=='intro':seq=[(0,root),(8,root)]
    elif style=='break':seq=[(0,root),(4,root),(8,root+7),(12,root+12)]
    elif style=='drive':seq=[(0,root),(2,root),(3,root+12),(4,root),(6,root+7),(7,root+12),(8,root),(10,root),(11,root+12),(12,root+7),(14,root+12),(15,root+7)]
    else:seq=[(0,root),(3,root),(4,root+7),(7,root+12),(8,root),(11,root+7),(12,root+12),(15,root+7)]
    for j,(r,m) in enumerate(seq):
        next_r=seq[j+1][0] if j+1<len(seq) else 16
        ev(p,r,3,m,reg_inst(m,'bass' if not octave else 'bass2'),42 if not octave else 30)
        # Let the note ring almost to the next onset; the PCM release supplies
        # the final taper, while key-off prevents overlap on dense passages.
        off=min(15,next_r-1)
        if off>r:release(p,off,3)
        if octave and r%4==0:ev(p,r,10,m+12,reg_inst(m+12,'bass2'),20)


def arp(p,chord,style='main',channel=4,inst=None,octave=0,velocity=32):
    tones=CHORDS[chord]
    if style=='intro':seq=[(0,0),(4,1),(8,2),(12,3)]
    elif style=='break':seq=[(r,i%4) for i,r in enumerate(range(0,16,2))]
    elif style=='drive':seq=[(r,[0,1,2,3,2,1,3,2][i%8]) for i,r in enumerate(range(0,16,1))]
    else:seq=[(r,[0,1,2,3,1,2,3,2][i%8]) for i,r in enumerate(range(0,16,2))]
    for j,(r,idx) in enumerate(seq):
        next_r=seq[j+1][0] if j+1<len(seq) else 16
        m=tones[idx]+12+octave
        ev(p,r,channel,m,reg_inst(m,'arp') if inst is None else inst,velocity)
        off=min(15,next_r-1)
        if off>r:release(p,off,channel)


# Original lead phrases, written in 16th-note rows within one bar.
MEL={
 'A':[(0,69),(2,72),(3,76),(5,74),(6,72),(9,69),(10,67),(11,64),(14,67),(15,69)],
 'B':[(0,65),(2,69),(3,72),(5,76),(6,74),(9,72),(10,69),(11,65),(14,67),(15,69)],
 'C':[(0,67),(2,72),(3,76),(5,79),(6,76),(9,74),(10,72),(11,67),(14,64),(15,67)],
 'D':[(0,62),(2,67),(3,71),(5,74),(6,71),(9,67),(10,64),(11,62),(14,59),(15,62)],
 'E':[(0,64),(2,68),(3,71),(5,76),(6,74),(9,71),(10,68),(11,64),(14,59),(15,64)],
 'F':[(0,69),(1,72),(2,76),(3,81),(6,79),(7,76),(8,74),(9,72),(10,69),(13,67),(14,64),(15,69)],
}
def lead(p,phrase,channel=6,inst=None,vel=52,transpose=0,harmony=False):
    phrase_notes=MEL[phrase]
    for j,(r,m) in enumerate(phrase_notes):
        next_r=phrase_notes[j+1][0] if j+1<len(phrase_notes) else 16
        # Note lengths follow the composed rhythm. A key-off is only emitted
        # in an empty row; the next note itself retriggered the voice otherwise.
        off=min(15,next_r-1)
        ev(p,r,channel,m+transpose,reg_inst(m+transpose,'lead') if inst is None else inst,vel)
        # PCM release ends the note; no redundant key-off on the next onset.
        if harmony:
            interval=3 if phrase in ('A','B','F') else 4
            ev(p,r,7,m+transpose+interval,reg_inst(m+transpose+interval,'pad'),20)
            # Harmony uses the same PCM articulation.


# A second-pass variation library. Patterns remain ordinary editable XM
# patterns; orders select these alternate bars on the repeat.
def vary_pattern(src_index,dst_index,kind):
    src=patterns[src_index]
    dst=dst_index
    # Start with the same rhythm/harmony, then alter melodic voices only.
    patterns[dst]['events']=[e for e in src['events'] if e[1] not in (4,6,7,8)]
    chord=bar_chords[src_index]
    if kind=='answer':
        arp(dst,chord,'drive',channel=4,velocity=30)
        lead(dst,['F','E','D','C'][src_index%4],vel=50,harmony=(src_index%4==3))
    elif kind=='octave':
        arp(dst,chord,'main',channel=4,octave=12,velocity=25)
        lead(dst,['B','C','D','A'][src_index%4],vel=46,transpose=12,harmony=False)
    elif kind=='sparse':
        arp(dst,chord,'intro',channel=4,velocity=22)
        lead(dst,['E','D','C','B'][src_index%4],vel=38,harmony=True)

bar_chords=['Am','F','C','G', 'Am','F','C','G',
            'Am','F','C','G', 'Am','F','Dm','E',
            'Am','F','C','G', 'Am','F','Dm','E',
            'Am','F','C','G', 'Am','F','Dm','E']
for i,chord in enumerate(bar_chords):
    section=('intro' if i<4 else 'break' if 12<=i<16 or 28<=i<32 else 'drive' if 24<=i<28 else 'main')
    p=new_pattern(f'{i+1:02d} {chord} {section}')
    if section=='intro':
        drums(p,intro=True);bass(p,chord,'intro');arp(p,chord,'intro',velocity=24)
        for r,idx in [(0,0),(4,1),(8,2),(12,3)]:
            ev(p,r,5,CHORDS[chord][idx],reg_inst(CHORDS[chord][idx],'pad'),20)
            release(p,min(r+1,15),5)
        if i==0:ev(p,0,9,60,RISER,24)
        if i==3:lead(p,'A',vel=40)
    elif section=='break':
        drums(p,'break',fill=(i in [15,31]));bass(p,chord,'break');arp(p,chord,'break',velocity=27)
        for r,idx in [(0,0),(8,2)]:
            ev(p,r,5,CHORDS[chord][idx],reg_inst(CHORDS[chord][idx],'pad'),24)
            release(p,min(r+1,15),5)
            ev(p,r,7,CHORDS[chord][idx+1],reg_inst(CHORDS[chord][idx+1],'pad'),18)
            release(p,min(r+1,15),7)
        if i in [12,16,20,24,28]:lead(p,['A','B','C','D','E'][[12,16,20,24,28].index(i)],vel=44,harmony=True)
        if i in [15,31]:ev(p,12,9,60,RISER,28)
    else:
        drums(p,'drive' if section=='drive' else 'main',fill=(i in [11,23,27,31]))
        bass(p,chord,'drive' if section=='drive' else 'main',octave=(section=='drive'))
        arp(p,chord,'drive' if section=='drive' else 'main',velocity=30 if section=='drive' else 27)
        for r,idx in [(1,1),(5,2),(9,3),(13,1)]:
            ev(p,r,5,CHORDS[chord][idx]+12,reg_inst(CHORDS[chord][idx]+12,'pad'),18)
            release(p,min(r+1,15),5)
        phrase=['A','B','C','D','A','B','E','F'][i%8]
        lead(p,phrase,vel=54 if section=='drive' else 48,harmony=(i%4==3))
        if i%4==0:ev(p,0,8,CHORDS[chord][2]+24,reg_inst(CHORDS[chord][2]+24,'spark'),20)
        if i in [7,15,23,31]:ev(p,14,9,60,ZAP,24)

# Alternate patterns for the second pass. The first pass is the statement;
# the second answers with octave arpeggios and changed lead phrases.
for j in range(32):
    new_pattern(f'V{j+1:02d} {bar_chords[j]} answer')
for j in range(32):
    kind='answer' if j<16 else ('octave' if j<24 else 'sparse')
    vary_pattern(j,32+j,kind)

# Final-bar loop engineering. The last E bar keeps its backbeat and bass,
# but clears sustained voices on row 15 and adds a short G#->A pickup.
# This gives the end a deliberate dominant-to-tonic handoff to order zero.
for idx in (31,63):
    p=idx
    # Remove melodic events on the final row, then add explicit releases.
    patterns[p]['events']=[e for e in patterns[p]['events'] if not (e[0]==15 and e[1] in (3,4,5,6,7,8,10))]
    for ch in (3,4,5,6,7,8,10):ev(p,15,ch,97)
    # A quiet leading tone on the last 16th, released at the bar boundary.
    ev(p,14,6,68,reg_inst(68,'lead'),34)
    ev(p,15,6,97)
    ev(p,14,7,71,reg_inst(71,'pad'),18)
    ev(p,15,7,97)
    # Keep the final kick/snare away from the exact seam.
    patterns[p]['events']=[e for e in patterns[p]['events'] if not (e[0]==15 and e[1] in (0,1,2))]

# Final loop transition: a short dominant stamp, then a silent pickup row.
for idx in (31,63):
    p=patterns[idx]
    p['events']=[e for e in p['events'] if not (e[0]>=14 and e[1] in (3,4,5,6,7,8,10))]
    ev(idx,13,6,64,reg_inst(64,'lead'),30)
    ev(idx,13,7,68,reg_inst(68,'pad'),16)
    ev(idx,14,6,97);ev(idx,14,7,97)
    for ch in (3,4,5,10):ev(idx,14,ch,97)

# Normalize the editable event list: exact duplicates are removed, and a
# key-off directly followed by a new note in the same cell is redundant.
for p in patterns:
    # One event per row/channel; simultaneous layers were assigned separate
    # channels in the score. Prefer a real note over a redundant key-off,
    # except when the key-off is the intentional final articulation.
    cells={}
    for e in p['events']:
        k=(e[0],e[1])
        if k not in cells or (cells[k][2]==97 and e[2]!=97):cells[k]=e
    p['events']=list(cells.values())

# ---------- XM writer ----------
def pack_pattern(p):
    rows=patterns[p]['rows']; evs=patterns[p]['events']
    by={(r,c):e for r,c,*_ in []} # documentation only; replaced below
    grid={}
    # Apply events in score order, with explicit key-offs winning over a
    # note on the same row. This also makes duplicate hits deterministic.
    for e in sorted(enumerate(evs),key=lambda z:(z[1][0],z[1][1],z[0])):
        _,e=e
        r,ch,note,inst,vol,fx,fp=e
        key=(r,ch)
        if note==97 or key not in grid or grid[key][0]!=97:
            grid[key]=(note,inst,vol,fx,fp)
    out=bytearray()
    for r in range(rows):
        for ch in range(NCH):
            if (r,ch) not in grid:
                out.append(0x80);continue
            note,inst,vol,fx,fp=grid[(r,ch)]
            mask=0; fields=bytearray()
            if note is not None:mask|=1;fields.append(note_byte(note) if isinstance(note,int) else int(note))
            if inst is not None:mask|=2;fields.append(int(inst))
            if vol is not None:mask|=4;fields.append(int(vol))
            if fx is not None:mask|=8;fields.append(int(fx))
            if fp is not None:mask|=16;fields.append(int(fp))
            out.append(0x80|mask);out+=fields
    return bytes(out)

def write_xm(path,orders):
    h=bytearray()
    h+=b'Extended Module: '+xs('NEON CIPHER',20)+b'\x1a'+xs('FastTracker II clone',20)+struct.pack('<H',0x0104)
    # Clone-compatible header: uint16 pattern/instrument counts, AMIGA flag 1.
    h+=struct.pack('<I8H',276,len(orders),0,NCH,len(patterns),len(instruments),1,SPEED,BPM)
    h+=bytes(orders).ljust(256,b'\0')
    assert len(h)==336,len(h)
    for i in range(len(patterns)):
        pd=pack_pattern(i)
        h+=struct.pack('<IBHH',9,0,patterns[i]['rows'],len(pd))+pd
    for ins in instruments:
        # Instrument header is 263 bytes in this clone. No envelopes: PCM
        # loops and one-shot drums provide all articulation.
        ih=bytearray(struct.pack('<I',263)+xs(ins['name'],22,b'\0')+bytes([0])+
                     struct.pack('<H',1)+struct.pack('<I',40)+bytes(96)+bytes(96)+bytes(38))
        assert len(ih)==263,len(ih)
        h+=ih
        name=ins['name'].split('  ')[-1][:22]
        sh=(struct.pack('<III',ins['length'],ins['loop_start'],ins['loop_length'])+
           bytes([ins['volume'],ins['finetune']&255,ins['typ']|ins['flags'],ins['pan'],ins['relative']&255,len(name)])+xs(name,22))
        assert len(sh)==40,len(sh)
        h+=sh+delta_encode(ins['pcm'],ins['bits'])
    Path(path).write_bytes(h)
    return len(h)

if __name__=='__main__':
    orders=list(range(32))+list(range(32,64))
    size=write_xm(OUT/'neon_cipher_final.xm',orders)
    # Save a readable score summary and PCM references for inspection.
    (OUT/'score_final.json').write_text(json.dumps({'name':'NEON CIPHER','bpm':BPM,'speed':SPEED,'channels':NCH,'orders':orders,'patterns':patterns,'instruments':[{k:v for k,v in x.items() if k!='pcm'} for x in instruments]},indent=2))
    print('wrote',size,'bytes;',len(patterns),'patterns;',len(instruments),'instruments')
    print('instruments:',[(i+1,x['name'],len(x['pcm'])) for i,x in enumerate(instruments)])
