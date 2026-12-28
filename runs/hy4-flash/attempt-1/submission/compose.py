import numpy as np, json, base64, subprocess, os, math, struct

SR=44100
OUT='/workspace/submission/tune.xm'
WORK='/workspace/work'
os.makedirs(WORK, exist_ok=True)
os.makedirs('/workspace/submission', exist_ok=True)

def call(name, args):
    cmd=['ft2','call',name,json.dumps(args,separators=(',',':'))]
    r=subprocess.run(cmd,capture_output=True,text=True)
    if r.returncode!=0:
        raise RuntimeError(f'{name} failed: {r.stdout}\n{r.stderr}')
    try:
        resp=json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return r.stdout
    if resp.get('isError'):
        raise RuntimeError(f'{name}: {resp}')
    return resp

def batch(calls, logname='batch.log'):
    path=os.path.join(WORK,logname.replace('.log','.json'))
    with open(path,'w') as f: json.dump(calls,f,separators=(',',':'))
    with open(path) as fin, open(os.path.join(WORK,logname),'w') as fout:
        r=subprocess.run(['ft2','batch',path],stdin=fin,stdout=fout,stderr=subprocess.STDOUT)
    if r.returncode!=0:
        raise RuntimeError(open(os.path.join(WORK,logname)).read()[-4000:])
    txt=open(os.path.join(WORK,logname)).read()
    if '"isError": true' in txt or '"error"' in txt:
        raise RuntimeError('batch error:\n'+txt[-4000:])

def one_pole(x,a):
    y=np.empty_like(x); acc=0.0
    for i,v in enumerate(x):
        acc += a*(v-acc); y[i]=acc
    return y

def hp_noise(x,a=0.18):
    return x-one_pole(x,a)

def finish(x, peak=0.92, fade_ms=6.0):
    x=np.array(x,dtype=np.float64)
    x[0]=0.0
    f=max(1,int(SR*0.0008)); x[:f]*=np.linspace(0,1,f)
    f=max(1,int(SR*fade_ms/1000)); x[-f:]*=np.linspace(1,0,f)
    m=np.max(np.abs(x))
    if m>0: x*=peak/m
    x[-1]=0.0
    return x.astype(np.float32)

rng=np.random.default_rng(0xC17A)

# Kick: accelerating/sweeping body with a short click
n=int(SR*0.36); t=np.arange(n)/SR
freq=46+118*np.exp(-t/0.019)
phase=2*np.pi*np.cumsum(freq)/SR
env=(1-np.exp(-t/0.0012))*np.exp(-t/0.112)
body=np.sin(phase)*env + 0.28*np.sin(2*phase)*np.exp(-t/0.05)
click=rng.normal(0,1,n)*np.exp(-t/0.0028)*0.16
kick=finish(body+click,0.86,7)

# Snare: bandpassed noise plus tuned shell
n=int(SR*0.25); t=np.arange(n)/SR
noise=rng.normal(0,1,n)
hn=hp_noise(noise,0.24)
snare=hn*np.exp(-t/0.047)+0.32*np.sin(2*np.pi*186*t)*np.exp(-t/0.075)+0.18*one_pole(noise,0.05)*np.exp(-t/0.09)
snare=finish(snare,0.90,5)

def metal(dur,decay,peak):
    n=int(SR*dur); t=np.arange(n)/SR
    freqs=[2750,3550,4380,5250,6150]
    phases=rng.uniform(0,2*np.pi,len(freqs))
    sig=np.zeros(n)
    for i,(f,p) in enumerate(zip(freqs,phases)):
        sig+=(0.75**i)*np.sin(2*np.pi*f*t+p)
    noise=hp_noise(rng.normal(0,1,n),0.12)
    env=(1-np.exp(-t/0.0004))*np.exp(-t/decay)
    return finish((sig*0.7+noise*0.45)*env,peak,4)
hat=metal(0.095,0.014,0.86)
openhat=metal(0.34,0.10,0.78)

# Bass: bright saw/sub hybrid whose upper harmonics die away
f0=261.626
n=int(SR*0.64); t=np.arange(n)/SR
bass=np.zeros(n)
for k in range(1,9):
    a=1.0/k**0.82
    bass+=a*np.sin(2*np.pi*k*f0*t)*np.exp(-t*0.085*k)
bass+=0.62*np.sin(2*np.pi*f0*t)
bass+=0.18*np.sin(2*np.pi*f0*1.004*t+0.3)
benv=(1-np.exp(-t/0.0028))*np.exp(-t/0.39)
bass=finish(bass*benv,0.72,8)

# Arp pluck: fast square/saw blend
n=int(SR*0.44); t=np.arange(n)/SR
arp=np.zeros(n)
for k in range(1,14,2):
    arp+=np.sin(2*np.pi*k*f0*t)/k
arp*=0.8
arp+=0.42*np.sum([np.sin(2*np.pi*k*f0*t+0.2)/k for k in range(1,7)],axis=0)
aenv=(1-np.exp(-t/0.0007))*np.exp(-t/0.115)
arp=finish(arp*aenv,0.92,6)

# Lead: vibrating filtered saw with a slowly closing brightness
n=int(SR*0.78); t=np.arange(n)/SR
vib=0.16*(1-np.exp(-t/0.06))*np.sin(2*np.pi*5.7*t)
phase=2*np.pi*f0*t+vib
lead=np.zeros(n)
for k in range(1,11):
    lead+=(1.0/k**0.9)*np.sin(k*phase)*np.exp(-t*0.055*k)
lead+=0.22*np.sin(phase*0.5+0.2)
lenv=(1-np.exp(-t/0.004))*np.exp(-t/0.50)*(1+0.07*np.sin(2*np.pi*6.2*t))
lead=finish(lead*lenv,0.95,9)

# Chord stab: warm detuned triangle stack
n=int(SR*0.58); t=np.arange(n)/SR
chord=(np.sin(2*np.pi*f0*t)+0.42*np.sin(4*np.pi*f0*t)+0.16*np.sin(6*np.pi*f0*t)
       +0.48*np.sin(2*np.pi*f0*1.006*t+0.8))
cenv=(1-np.exp(-t/0.011))*np.exp(-t/0.31)
chord=finish(chord*cenv,0.82,8)

# FX zap for fills
n=int(SR*0.38); t=np.arange(n)/SR
zf=180+2400*(1-np.exp(-t/0.045))*np.exp(-t/0.20)
zphase=2*np.pi*np.cumsum(zf)/SR
zap=(np.sin(zphase)+0.3*np.sin(2*zphase)+0.2*hp_noise(rng.normal(0,1,n),0.08))*np.exp(-t/0.16)
zap=finish(zap,0.82,6)

samples=[
 (1,'Kick',kick,128,0),
 (2,'Snare',snare,128,0),
 (3,'Hat',hat,162,0),
 (4,'OpenHat',openhat,150,0),
 (5,'Bass',bass,128,-2),
 (6,'Arp',arp,96,-2),
 (7,'Lead',lead,170,-2),
 (8,'Chord',chord,64,-2),
 (9,'Zap',zap,192,-2),
]

call('module_new',{'channels':8,'name':'NEON CIPHER'})
setup=[]
for idx,name,x,pan,rn in samples:
    setup.append({'name':'instrument_set','arguments':{'instrument':idx,'name':name}})
    setup.append({'name':'sample_create_from_pcm','arguments':{
        'instrument':idx,'sample':0,'encoding':'float32',
        'pcm':base64.b64encode(x.tobytes()).decode(),'name':name}})
    setup.append({'name':'sample_set','arguments':{
        'instrument':idx,'sample':0,'name':name,'volume':64,'panning':pan,
        'finetune':0,'relative_note':rn}})
batch(setup,'samples.log')

# ---------- patterns ----------
cells=[dict() for _ in range(8)]
def put(p,r,ch,midi,ins,vol,fx=0,param=0):
    cells[p][(r,ch)]={'pattern':p,'row':r,'channel':ch,
                      'note':midi-11,'instrument':ins,'volume':vol,
                      'effect':fx,'effect_param':param}

chords={
 'Dm':[65,69], 'Bb':[62,65], 'F':[69,72], 'C':[64,67],
 'Gm':[70,74], 'A':[73,76]
}
tones={
 'Dm':[62,65,69,74], 'Bb':[58,62,65,70], 'F':[65,69,72,77],
 'C':[60,64,67,72], 'Gm':[62,67,70,74], 'A':[64,69,73,76]
}
barsets=[
 ['Dm','Bb','F','C'], ['Dm','Bb','F','C'],
 ['Dm','Gm','A','Dm'], ['Dm','Gm','A','Dm'],
 ['Bb','F','C','Dm'], ['Bb','F','C','Dm'],
 ['Dm','A','Bb','C'], ['Dm','Gm','A','A']]
roots=[
 [38,34,41,36], [38,34,41,36], [38,43,45,38], [38,43,45,38],
 [34,41,36,38], [34,41,36,38], [38,45,34,36], [38,43,45,45]]
seq0=[0,1,2,3,2,1,0,1,2,3,2,1,0,2,1,3]
seq1=[0,2,1,3,0,2,1,3,2,0,3,1,2,0,3,1]
seq2=[3,2,1,0,3,2,1,0,1,2,3,2,1,0,1,2]
seq3=[0,1,2,3,1,2,3,0,2,3,0,1,3,0,1,2]
arpseq=[seq0,seq0,seq1,seq1,seq2,seq2,seq3,seq3]

melodies=[
 [[69,72,74,72,69,65,67,69],[74,77,74,70,69,65,62,65],
  [72,76,77,72,69,67,69,72],[67,72,76,74,72,67,64,67]],
 [[65,69,72,74,72,69,65,69],[70,74,77,74,70,65,62,65],
  [69,72,76,77,76,72,69,65],[72,76,79,76,72,67,64,67]],
 [[69,74,77,76,74,72,69,65],[70,74,79,77,74,70,67,70],
  [73,76,81,80,76,73,69,73],[74,77,81,79,77,74,69,74]],
 [[74,72,69,72,74,77,76,74],[74,77,79,82,79,77,74,70],
  [73,76,80,81,80,76,73,69],[77,76,74,72,69,67,65,62]],
 [[70,74,77,79,77,74,70,65],[72,77,81,79,77,72,69,65],
  [72,76,79,81,79,76,72,67],[69,74,77,81,79,77,74,69]],
 [[74,77,82,79,77,74,70,74],[77,81,79,77,72,74,70,65],
  [72,76,79,81,79,76,72,69],[74,77,81,79,77,74,72,69]],
 [[74,76,77,79,81,79,77,76],[70,72,74,76,77,79,77,74],
  [72,74,76,77,79,81,79,76],[74,77,79,81,83,81,79,77]],
 [[81,79,77,74,81,79,77,74],[79,77,74,70,79,77,74,70],
  [81,80,76,73,81,80,76,73],[81,79,77,76,74,72,69,65]],
]

for p in range(8):
    for bar in range(4):
        b=bar*16; ch=barsets[p][bar]
        # drums
        ks=[0,6,8,14]
        if p in (2,3,6,7) and bar==3: ks.append(11)
        if p==7 and bar==2: ks.append(12)
        for k in ks: put(p,b+k,0,60,1,54 if k in (0,8) else 48)
        for s in [4,12]: put(p,b+s,1,60,2,54 if s==4 else 58)
        if p>=4 and bar%2==1: put(p,b+7,1,60,2,32)
        if p==7 and bar==3:
            for r in [13,14,15]: put(p,b+r,1,60,2,34 if r<15 else 46)
        for r in range(0,16,2):
            if r==14 and bar%2==0:
                put(p,b+r,2,60,4,52)
            else:
                put(p,b+r,2,60,3,52 if r%4==0 else 44)
        if p in (2,3,6,7) and bar==3:
            for r in [7,11,15]: put(p,b+r,2,60,3,32)
        if p==7 and bar==3:
            put(p,b+15,2,60,9,56)  # parting zap
        # bass
        root=roots[p][bar]
        for j,(r,iv) in enumerate(zip([0,3,6,8,11,14],[0,0,12,0,7,0])):
            put(p,b+r,3,root+iv,5,[52,40,46,50,40,44][j])
        # arp
        to=tones[ch]; seq=arpseq[p]
        for r in range(16):
            idx=seq[r]
            midi=to[idx]
            if p>=6 and r in (6,14): midi+=12
            put(p,b+r,4,midi,6,44 if r%4==0 else 36)
        # lead
        mel=melodies[p][bar]
        for i,midi in enumerate(mel):
            put(p,b+i*2,5,midi,7,54 if i%4==0 else 48)
        if p>=6 and bar==3:
            put(p,b+15,5,mel[-1]+12,7,58)
        # chord stabs
        for r in [0,8]:
            put(p,b+r,6,chords[ch][0],8,34)
            put(p,b+r,7,chords[ch][1],8,34)

# Clean loop seam: silence the final 1/16 bar on every channel.
for ch in range(8):
    cells[7][(63,ch)]={'pattern':7,'row':63,'channel':ch,'note':0,
                       'instrument':0,'volume':0,'effect':12,'effect_param':0}

ptr=[]
for p in range(8):
    ptr.append({'name':'pattern_set_length','arguments':{'pattern':p,'rows':64}})
    for (r,ch),d in sorted(cells[p].items()):
        ptr.append({'name':'pattern_set_cell','arguments':d})
for i in range(8):
    ptr.append({'name':'order_set','arguments':{'position':i,'pattern':i}})
ptr.append({'name':'song_set','arguments':{'bpm':150,'speed':6,'length':8,'loop_start':0}})
batch(ptr,'patterns.log')

call('module_save',{'path':OUT,'format':'xm'})
print('saved',OUT,os.path.getsize(OUT))
