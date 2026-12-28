import numpy as np, base64, json, math, os

RATE = 44100
K = 0.0895                      # measured tracker slowdown for 16-bit samples
REF = 261.6256 / K              # sample fundamental that sounds like C4 at note 48
BATCH = '/workspace/work/tune_batch.json'
XM = '/workspace/submission/tune.xm'

rng = np.random.default_rng(20251227)

def pcm16(x):
    x = np.asarray(x, dtype=np.float64)
    m = np.max(np.abs(x)) or 1.0
    x = x / m * 0.82
    return (x * 32767).astype('<i2').tobytes()

def env(t, total, atk_out, dec_out, sus, rel_out):
    a = max(1e-5, atk_out*K)
    d = max(1e-5, dec_out*K)
    r = max(1e-5, rel_out*K)
    e = (1.0-np.exp(-t/a)) * (sus + (1.0-sus)*np.exp(-t/d))
    # linear release at the end
    rel_start = total-r
    e *= np.clip((total-t)/r, 0, 1) if False else 1.0
    e = np.where(t > rel_start, e * np.clip((total-t)/r, 0, 1), e)
    return e

def make(name, dur_out, fn, pan=128, vol=64):
    n = max(16, int(round(dur_out*RATE*K)))
    t = np.arange(n)/RATE
    x = fn(t, n, dur_out)
    x = np.nan_to_num(x)
    # gentle DC removal and peak normalization
    x -= x.mean()
    return {'pcm': pcm16(x), 'n': n, 'name': name, 'pan': pan, 'vol': vol}

samples = []

# ---- melodic voices -------------------------------------------------------
def lead_fn(t,n,dur):
    ph = 2*np.pi*REF*t + 0.10*np.sin(2*np.pi*38*t)
    sq = np.where(np.sin(ph) >= 0.18, 1.0, -1.0)
    saw = 2*((REF*t + 0.10/(2*np.pi)*np.sin(2*np.pi*38*t)) % 1.0)-1.0
    x = 0.48*sq + 0.32*saw + 0.18*np.sin(2*ph+0.4) + 0.10*np.sin(3*ph)
    x = np.tanh(1.35*x)
    return x*env(t,dur,0.008,0.22,0.72,0.07)*(1+0.05*np.sin(2*np.pi*5.3*t))

samples.append(make('VOLTLEAD',0.52,lead_fn,pan=112,vol=64))

def lead2_fn(t,n,dur):
    ph = 2*np.pi*REF*1.003*t
    pulse = np.where(np.sin(ph) > -0.42, 0.8, -1.0)
    x = 0.62*pulse + 0.26*np.sin(2*ph) + 0.12*np.sin(4*ph+0.7)
    x = np.tanh(1.5*x)
    return x*env(t,dur,0.006,0.28,0.68,0.06)

samples.append(make('GLASSLEAD',0.48,lead2_fn,pan=152,vol=62))

def arp_fn(t,n,dur):
    ph = 2*np.pi*REF*t
    fm = 0.75*np.sin(2*np.pi*REF*2.01*t)
    x = 0.55*np.sin(ph+fm) + 0.30*np.sign(np.sin(ph)) + 0.15*np.sin(3*ph)
    e = (1-np.exp(-t/(0.0015))) * np.exp(-t/(0.013))
    e *= np.clip((dur-t)/(0.035),0,1)
    return x*e

samples.append(make('NEEDLEARPE',0.38,arp_fn,pan=128,vol=60))

def bass_fn(t,n,dur):
    ph = 2*np.pi*REF*t
    sq = np.where(np.sin(ph+0.25)>0, 1.0, -1.0)
    saw = 2*((REF*t)%1.0)-1.0
    x = 0.40*np.sin(ph) + 0.34*sq + 0.18*saw
    x = np.tanh(1.6*x)
    return x*env(t,dur,0.004,0.12,0.62,0.05)

samples.append(make('SUBPUNCH',0.34,bass_fn,pan=128,vol=64))

def stab_fn(t,n,dur):
    x = np.zeros(n)
    for semi,amp in [(0,1.0),(7,0.78),(12,0.55),(19,0.25)]:
        f = REF*2**(semi/12)
        ph = 2*np.pi*f*t + 0.004*np.sin(2*np.pi*29*t)
        saw = 2*((f*t + 0.004/(2*np.pi)*np.sin(2*np.pi*29*t))%1.0)-1.0
        x += amp*(0.55*np.sin(ph)+0.45*saw)
    x = np.tanh(0.8*x)
    e = (1-np.exp(-t/(0.0008))) * np.exp(-t/(0.020))
    e *= np.clip((dur-t)/(0.025),0,1)
    return x*e

samples.append(make('POWERSTAB',0.30,stab_fn,pan=120,vol=58))

# ---- drums ----------------------------------------------------------------
def sweep_phase(t,f0,f1,tau):
    return 2*np.pi*(f1*t + (f0-f1)*tau*(1-np.exp(-t/tau)))

def kick_fn(t,n,dur):
    ph = sweep_phase(t,150/K,46/K,0.026*K)
    body = np.sin(ph)*np.exp(-t/(0.105*K))
    click = rng.normal(0,1,n)*np.exp(-t/(0.004*K))*0.35
    return np.tanh(1.7*(body+click))

samples.append(make('KICK',0.30,kick_fn,pan=128,vol=64))

def snare_fn(t,n,dur):
    noise = rng.normal(0,1,n)
    # crude high-pass and band emphasis
    hp = noise - np.concatenate([[0],noise[:-1]])
    tone = np.sin(2*np.pi*(185/K)*t)*0.55 + np.sin(2*np.pi*(330/K)*t)*0.25
    e = np.exp(-t/(0.075*K))
    return np.tanh(1.3*(0.55*hp + tone))*e

samples.append(make('SNARE',0.24,snare_fn,pan=128,vol=60))

def clap_fn(t,n,dur):
    noise = rng.normal(0,1,n)
    hp = noise - np.concatenate([[0],noise[:-1]])
    e = np.zeros(n)
    for off in [0.0,0.011,0.023,0.037]:
        s = int(off*K*RATE)
        L = max(8,int(0.018*K*RATE))
        if s < n:
            e[s:min(n,s+L)] += np.exp(-np.arange(min(L,n-s))/(0.006*K*RATE))
    e += 0.30*np.exp(-t/(0.06*K))
    return np.tanh(1.8*hp)*e

samples.append(make('CLAP',0.22,clap_fn,pan=132,vol=54))

def hat_fn(t,n,dur,decay):
    noise = rng.normal(0,1,n)
    hp = noise - np.concatenate([[0],noise[:-1]])
    hp = hp - np.concatenate([[0],hp[:-1]])*0.5
    return np.tanh(2.2*hp)*np.exp(-t/(decay*K))

samples.append(make('HAT',0.075,lambda t,n,d:hat_fn(t,n,d,0.018),pan=160,vol=46))
samples.append(make('OPENHAT',0.26,lambda t,n,d:hat_fn(t,n,d,0.10),pan=164,vol=44))

def tom_fn(t,n,dur):
    ph = sweep_phase(t,240/K,105/K,0.055*K)
    return np.sin(ph)*np.exp(-t/(0.11*K))

samples.append(make('TOM',0.30,tom_fn,pan=112,vol=52))

def riser_fn(t,n,dur):
    noise = rng.normal(0,1,n)
    hp = noise - np.concatenate([[0],noise[:-1]])
    f = (260+1500*(t/dur))/K
    ph = 2*np.pi*np.cumsum(f)/RATE
    tone = np.sin(ph)
    a = (t/dur)**2
    return (0.6*tone+0.4*hp)*a

samples.append(make('RISER',0.85,riser_fn,pan=128,vol=44))

def bell_fn(t,n,dur):
    f = REF*2
    x = np.sin(2*np.pi*f*t + 1.8*np.sin(2*np.pi*f*1.41*t))
    x += 0.5*np.sin(2*np.pi*f*2.73*t)
    return x*np.exp(-t/(0.055*K))

samples.append(make('CIPHERBELL',0.30,bell_fn,pan=144,vol=48))


# trim percussion and bass headroom so dense 16th-note rows do not clip
for idx, newvol in {2:56, 3:58, 4:54, 5:52, 6:48, 7:44, 8:38, 9:36, 10:48, 12:44}.items():
    samples[idx]['vol'] = newvol

# ---- build batch ----------------------------------------------------------
calls = []
def C(tool, **kw):
    calls.append({'name':tool,'arguments':kw})

C('module_new', channels=8, name='NEON CIPHER')
C('song_set', bpm=150, speed=6, length=12, loop_start=0)

for i,s in enumerate(samples, start=1):
    C('instrument_set', instrument=i, name=s['name'])
    C('sample_create_from_pcm', instrument=i, sample=0, pcm=base64.b64encode(s['pcm']).decode(), encoding='int16', name=s['name'])
    C('sample_set', instrument=i, sample=0, name=s['name'], volume=s['vol'], panning=s['pan'],
      finetune=0, relative_note=0, loop_start=0, loop_length=0, flags=0)

for p in range(12):
    C('order_set', position=p, pattern=p)

# ---- pattern helpers ------------------------------------------------------
notes = []
def put(p,r,ch,note,inst,vol=56,eff=0,param=0):
    if p == 11 and r >= 60 and inst != 12:   # let the final fill breathe before the loop
        return
    vol = max(1, int(round(vol*0.72)))
    notes.append((p,r,ch,note,inst,vol,eff,param))

chords = [
    dict(root=28, third=3,  name='Em'),
    dict(root=24, third=4,  name='C'),
    dict(root=31, third=4,  name='G'),
    dict(root=26, third=4,  name='D'),
]

def bar_of(row): return row//16
def chord_at(row): return chords[bar_of(row)]

LEAD = {
 0:[(0,64),(2,67),(3,69),(4,71),(6,69),(7,67),(8,64),(10,62),(11,64),(12,67),(14,71),(15,69)],
 1:[(0,60),(2,64),(3,67),(4,72),(6,71),(7,67),(8,64),(10,67),(11,69),(12,72),(14,71),(15,67)],
 2:[(0,67),(2,71),(3,74),(4,71),(6,69),(7,67),(8,62),(10,64),(11,67),(12,71),(14,74),(15,71)],
 3:[(0,62),(2,66),(3,69),(4,74),(6,72),(7,69),(8,66),(10,69),(11,72),(12,74),(14,72),(15,69)],
}

def lead_notes(p, mode):
    if mode == 'none': return
    for bar in range(4):
        base = LEAD[bar]
        if mode == 'main':
            seq = base
        elif mode == 'frag':
            if bar < 2: continue
            seq = base[::2]
        elif mode == 'var':
            seq = [(r,n + (2 if (r%5==0) else -2 if (r%7==0) else 0)) for r,n in base]
        elif mode == 'low':
            seq = [(r,n-12) for r,n in base[::2]]
        elif mode == 'climax':
            c = chords[bar]
            root = c['root']+36
            offs = [0,c['third'],7,12,7,c['third'],0,c['third'],12,7,c['third'],0,c['third'],7,12,7]
            seq = [(r,root+offs[r]) for r in range(16) if r%1==0]
        elif mode == 'descend':
            seq = [(r,71-r//2 - (bar*2)) for r in range(0,16,2)]
        else:
            seq = base
        for k,(r,n) in enumerate(seq):
            inst = 1 if mode not in ('low','var') else 2
            if mode == 'climax' and k%4==2: inst=2
            vol = 54 if inst==1 else 50
            if r in (0,4,8,12): vol += 4
            put(p, bar*16+r, 0, int(n), inst, min(62,vol))

def arp_notes(p, mode='drive'):
    for row in range(64):
        c = chord_at(row)
        if mode=='none': continue
        if mode=='sparse' and row%2: continue
        if mode=='16th' or mode=='drive':
            pass
        root = c['root']+36
        offs = [0,c['third'],7]
        seq = [offs[0],offs[1]+12,offs[2],offs[1]+12,
               offs[0]+12,offs[2],offs[1]+12,offs[2]+12,
               offs[0],offs[2]+12,offs[1],offs[2]+12,
               offs[0]+12,offs[1],offs[2],offs[1]+12]
        n = root+seq[row%16]
        if mode=='low': n-=12
        vol = 40 if row%2==0 else 34
        if row%4==0: vol += 4
        put(p,row,2,int(n),3,vol)

def bass_notes(p, mode):
    for row in range(64):
        c = chord_at(row)
        r = c['root']
        pat16 = [0,0,12,0,7,0,12,0,0,0,7,0,12,0,7,0]
        pat8  = [0,None,12,None,0,None,7,None,0,None,12,None,7,None,0,None]
        patsm = [0,None,None,None,7,None,None,None,0,None,None,None,12,None,None,None]
        if mode=='drive16': seq=pat16
        elif mode=='drive': seq=[p16 if row%2==0 or row%4==3 else None for row,p16 in enumerate(pat16)]
        elif mode=='simple': seq=pat8
        else: seq=patsm
        o=seq[row%16]
        if o is None: continue
        vol=48 if (row%16)==0 else 42
        put(p,row,3,int(r+o),4,vol)

def kick_notes(p, mode):
    pats = {
      'none': [],
      'half': [0,8],
      'four': [0,4,8,12],
      'four+sync': [0,4,8,10,12,14],
      'fill': [0,3,6,8,10,12,14,15],
    }
    for bar in range(4):
        for r in pats.get(mode,[]):
            put(p,bar*16+r,4,48,5,46)

def snare_notes(p, mode):
    pats = {
      'none': [],
      'sparse': [4,12],
      'backbeat': [4,12],
      'backbeat+ghost': [4,6,12,15],
      'backbeat+fill': [4,12,14,15],
      'roll_end': [4,12]+[12,13,14,15],
      'fill': [0,2,4,6,8,10,11,12,13,14,15],
    }
    for bar in range(4):
        rows = pats.get(mode,[])
        for rr in rows:
            row = bar*16+rr
            if mode=='roll_end' and bar<3 and rr>12: continue
            inst = 6 if rr not in (15,) else 7
            vol = 40 if rr in (4,12) else 30
            put(p,row,5,48,inst,vol)

def hat_notes(p, mode):
    for row in range(64):
        if mode=='none': continue
        if mode=='8th' and row%2: continue
        if mode=='sparse' and row%4: continue
        inst = 9 if row%16==14 else 8
        vol = 28 if row%2==0 else 22
        if inst==9: vol=32
        put(p,row,6,48,inst,vol)

def stab_notes(p, mode):
    if mode=='none': return
    for bar in range(4):
        c=chords[bar]
        base=c['root']+24
        rows = [0,8] if mode=='light' else [0,4,8,12] if mode=='full' else [0,8,12]
        for row in rows:
            n=base+(7 if row in (4,12) else 0)
            put(p,bar*16+row,7,int(n),10,42 if mode=='light' else 46)

def fx_notes(p, flags):
    if flags.get('riser_end'):
        put(p,60,7,48,11,40)
    if flags.get('riser_start'):
        put(p,0,7,48,11,34)
    if flags.get('tomfill'):
        for bar in [3]:
            for rr,n in [(12,60),(14,58),(15,55)]:
                put(p,bar*16+rr,7,n,9,44)

sections = [
 dict(lead='none', kick='half', snare='none', hat='8th', bass='simple', arp='sparse', stab='light'),
 dict(lead='none', kick='four', snare='backbeat', hat='8th', bass='drive', arp='drive', stab='light'),
 dict(lead='frag', kick='four', snare='backbeat', hat='16th', bass='drive', arp='drive', stab='medium', riser_end=True),
 dict(lead='main', kick='four', snare='backbeat+ghost', hat='16th', bass='drive', arp='drive', stab='full', riser_end=True, tomfill=True),
 dict(lead='main', kick='four', snare='backbeat', hat='8th', bass='drive', arp='drive', stab='full'),
 dict(lead='var', kick='four+sync', snare='backbeat+ghost', hat='8th', bass='drive', arp='drive', stab='full'),
 dict(lead='low', kick='half', snare='sparse', hat='sparse', bass='simple', arp='low', stab='full'),
 dict(lead='low', kick='four', snare='roll_end', hat='16th', bass='drive', arp='drive', stab='medium', riser_end=True),
 dict(lead='low', kick='four+sync', snare='backbeat+ghost', hat='8th', bass='drive16', arp='drive', stab='full'),
 dict(lead='var', kick='four', snare='backbeat', hat='8th', bass='drive', arp='drive', stab='full'),
 dict(lead='climax', kick='four+sync', snare='backbeat+fill', hat='16th', bass='drive16', arp='drive', stab='full', riser_start=True),
 dict(lead='descend', kick='fill', snare='fill', hat='16th', bass='simple', arp='low', stab='light'),
]

for p,sec in enumerate(sections):
    lead_notes(p,sec['lead'])
    arp_notes(p,sec['arp'])
    bass_notes(p,sec['bass'])
    kick_notes(p,sec['kick'])
    snare_notes(p,sec['snare'])
    hat_notes(p,sec['hat'])
    stab_notes(p,sec['stab'])
    fx_notes(p,sec)

# a few bell accents at phrase ends
for p in [3,7,11]:
    put(p,62,2,76,12,42)

# sort and emit pattern calls
notes.sort(key=lambda x:(x[0],x[1],x[2]))
for p,r,ch,n,inst,vol,eff,param in notes:
    C('pattern_set_cell', pattern=p, row=r, channel=ch, note=n, instrument=inst,
      volume=vol, effect=eff, effect_param=param)

C('module_save', path=XM, format='xm')

with open(BATCH,'w') as f:
    json.dump(calls,f,separators=(',',':'))
print('calls',len(calls),'notes',len(notes),'batch bytes',os.path.getsize(BATCH))
for i,s in enumerate(samples,1): print(i,s['name'],s['n'],s['pan'],s['vol'])
