import numpy as np, struct
SR=33452
REL=24

def delta8(vals):
    vals=np.clip(np.round(vals),-128,127).astype(np.int8)
    out=bytearray(); prev=0
    for v in vals:
        d=(int(v)-prev)&255
        out.append(d); prev=int(v)
    return bytes(out)

def delta16(vals):
    vals=np.clip(np.round(vals),-32768,32767).astype(np.int16)
    out=bytearray(); prev=0
    for v in vals:
        d=(int(v)-prev)&65535
        out+=struct.pack('<H',d); prev=int(v)
    return bytes(out)

def pulse_bl(phase, duty, K=32):
    # bandlimited pulse via Fourier series, phase in radians
    y=np.zeros_like(phase)
    for k in range(1,K+1):
        ak=(2/(np.pi*k))*np.sin(np.pi*k*duty)
        y+=ak*np.cos(k*phase)  # cosine series for pulse centered? use sin? 
    # Actually pulse Fourier: f(t)=duty + sum (2/(pi k)) sin(pi k duty) cos(2pi k t)
    # remove DC
    return y

def saw_bl(phase, K=24):
    y=np.zeros_like(phase)
    for k in range(1,K+1):
        y+=(2/(np.pi*k))*(-1)**(k+1)*np.sin(k*phase)
    return y

def make_lead():
    N=1024
    i=np.arange(N)
    ph1=2*np.pi*8*i/N
    ph2=2*np.pi*9*i/N
    y=pulse_bl(ph1,0.25,K=28)+0.45*pulse_bl(ph2,0.25,K=28)
    y/=np.max(np.abs(y)); y*=0.85
    att=np.linspace(0,1,128)**2
    attack=y[:128]*att
    data=delta8(np.concatenate([attack*127,y*127]))
    return {'name':'Lead PWM','data':data,'loop_start':128,'loop_length':N,'flags':1,'volume':41,'panning':100,'rel':REL,'finetune':0}

def make_lead_high():
    N=1024
    i=np.arange(N)
    ph1=2*np.pi*8*i/N
    ph2=2*np.pi*9*i/N
    y=pulse_bl(ph1,0.25,K=10)+0.45*pulse_bl(ph2,0.25,K=10)
    y/=np.max(np.abs(y)); y*=0.85
    att=np.linspace(0,1,128)**2
    attack=y[:128]*att
    data=delta8(np.concatenate([attack*127,y*127]))
    return {'name':'Lead High','data':data,'loop_start':128,'loop_length':N,'flags':1,'volume':41,'panning':100,'rel':REL,'finetune':0}

def make_arp():
    N=512
    i=np.arange(N)
    ph1=2*np.pi*4*i/N
    ph2=2*np.pi*5*i/N
    y=pulse_bl(ph1,0.125,K=30)+0.4*pulse_bl(ph2,0.18,K=30)
    y/=np.max(np.abs(y)); y*=0.8
    data=delta8(y*127)
    return {'name':'Arp Chip','data':data,'loop_start':0,'loop_length':N,'flags':1,'volume':32,'panning':60,'rel':REL,'finetune':0}

def make_bass():
    N=512
    i=np.arange(N)
    ph1=2*np.pi*4*i/N
    ph2=2*np.pi*5*i/N
    y=0.6*saw_bl(ph1,K=20)+0.4*saw_bl(ph2,K=20)
    y/=np.max(np.abs(y)); y*=0.85
    data=delta8(y*127)
    return {'name':'Bass Saw','data':data,'loop_start':0,'loop_length':N,'flags':1,'volume':40,'panning':128,'rel':REL,'finetune':0}

def make_sub():
    N=128
    ph=2*np.pi*np.arange(N)/N
    y=np.sin(ph)*0.9
    data=delta8(y*127)
    return {'name':'Sub Sine','data':data,'loop_start':0,'loop_length':N,'flags':1,'volume':38,'panning':128,'rel':REL,'finetune':0}

def make_pad():
    N=2048
    i=np.arange(N)
    ph1=2*np.pi*16*i/N
    ph2=2*np.pi*17*i/N
    y=0.6*saw_bl(ph1,K=10)+0.4*saw_bl(ph2,K=10)
    trem=0.85+0.15*np.sin(2*np.pi*i/N)
    y*=trem
    y/=np.max(np.abs(y)); y*=0.7
    att=np.linspace(0,1,1024)**1.5
    attack=y[:1024]*att
    data=delta8(np.concatenate([attack*127,y*127]))
    return {'name':'Pad Soft','data':data,'loop_start':1024,'loop_length':N,'flags':1,'volume':33,'panning':128,'rel':REL,'finetune':0}

def make_stab():
    N=512
    i=np.arange(N)
    ph1=2*np.pi*4*i/N
    ph2=2*np.pi*5*i/N
    y=pulse_bl(ph1,0.5,K=16)+0.3*pulse_bl(ph2,0.5,K=16)
    y/=np.max(np.abs(y)); y*=0.75
    att=np.linspace(0,1,32)**2
    attack=y[:32]*att
    data=delta8(np.concatenate([attack*127,y*127]))
    return {'name':'Stab Pulse','data':data,'loop_start':32,'loop_length':N,'flags':1,'volume':32,'panning':128,'rel':REL,'finetune':0}

def make_bell():
    N=8192
    t=np.arange(N)/SR
    f0=261.63
    # FM bell
    mod=np.sin(2*np.pi*f0*2.5*t)*np.exp(-t*6)*3
    car=np.sin(2*np.pi*f0*t+mod)
    env=np.exp(-t*7)
    y=car*env
    # add partial
    y+=0.3*np.sin(2*np.pi*f0*3.01*t)*np.exp(-t*9)
    y/=np.max(np.abs(y)); y*=0.8
    # fade out last 256
    y[-256:]*=np.linspace(1,0,256)
    data=delta8(y*127)
    return {'name':'Bell FM','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':36,'panning':80,'rel':REL,'finetune':0}

def make_kick():
    N=8192
    t=np.arange(N)/SR
    f=50+120*np.exp(-t*35)
    ph=2*np.pi*np.cumsum(f)/SR
    y=np.sin(ph)*np.exp(-t*14)
    # click
    click=np.random.default_rng(1).normal(0,1,N)*np.exp(-t*300)*0.4
    y+=click
    y/=np.max(np.abs(y)); y*=0.95
    y[-128:]*=np.linspace(1,0,128)
    data=delta8(y*127)
    return {'name':'Kick','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':48,'panning':128,'rel':REL,'finetune':0}

def make_snare():
    N=6690
    t=np.arange(N)/SR
    rng=np.random.default_rng(2)
    noise=rng.normal(0,1,N)
    # highpass noise
    noise=np.diff(noise,prepend=0)
    y=noise*np.exp(-t*22)*0.7 + np.sin(2*np.pi*190*t)*np.exp(-t*30)*0.5
    y/=np.max(np.abs(y)); y*=0.85
    y[-128:]*=np.linspace(1,0,128)
    data=delta8(y*127)
    return {'name':'Snare','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':44,'panning':128,'rel':REL,'finetune':0}

def make_hat(open_=False):
    N=10035 if open_ else 2676
    t=np.arange(N)/SR
    rng=np.random.default_rng(3 if open_ else 4)
    noise=rng.normal(0,1,N)
    noise=np.diff(noise,prepend=0)
    noise=np.diff(noise,prepend=0)
    decay=8 if open_ else 60
    y=noise*np.exp(-t*decay)
    y/=np.max(np.abs(y)); y*=0.7
    y[-64:]*=np.linspace(1,0,64)
    data=delta8(y*127)
    return {'name':'Hat Open' if open_ else 'Hat Closed','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':30 if open_ else 32,'panning':200,'rel':REL,'finetune':0}

def make_crash():
    N=33452
    t=np.arange(N)/SR
    rng=np.random.default_rng(5)
    noise=rng.normal(0,1,N)
    # bandpass-ish: diff + smooth
    noise=np.diff(noise,prepend=0)
    y=noise*np.exp(-t*3.5)
    y/=np.max(np.abs(y)); y*=0.75
    y[-512:]*=np.linspace(1,0,512)
    data=delta8(y*127)
    return {'name':'Crash','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':36,'panning':70,'rel':REL,'finetune':0}

def make_tom():
    N=6690
    t=np.arange(N)/SR
    f=100+120*np.exp(-t*25)
    ph=2*np.pi*np.cumsum(f)/SR
    y=np.sin(ph)*np.exp(-t*16)
    y/=np.max(np.abs(y)); y*=0.85
    y[-128:]*=np.linspace(1,0,128)
    data=delta8(y*127)
    return {'name':'Tom','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':40,'panning':128,'rel':REL,'finetune':0}

def make_fx():
    N=33452
    t=np.arange(N)/SR
    rng=np.random.default_rng(6)
    noise=rng.normal(0,1,N)
    # sweep amplitude up then down
    env=np.sin(np.pi*t/ (N/SR))**2
    y=noise*env*0.6
    # add rising pitch tone
    f=200+2000*t/(N/SR)
    ph=2*np.pi*np.cumsum(f)/SR
    y+=np.sin(ph)*env*0.3
    y/=np.max(np.abs(y)); y*=0.7
    y[-512:]*=np.linspace(1,0,512)
    data=delta8(y*127)
    return {'name':'FX Sweep','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':32,'panning':128,'rel':REL,'finetune':0}

def make_sparkle():
    N=4096
    t=np.arange(N)/SR
    y=np.sin(2*np.pi*2093*t)*np.exp(-t*30)+0.5*np.sin(2*np.pi*3136*t)*np.exp(-t*35)
    y/=np.max(np.abs(y)); y*=0.7
    y[-128:]*=np.linspace(1,0,128)
    data=delta8(y*127)
    return {'name':'Sparkle','data':data,'loop_start':0,'loop_length':0,'flags':0,'volume':28,'panning':128,'rel':REL,'finetune':0}

def all_samples():
    return [make_lead(),make_lead_high(),make_arp(),make_bass(),make_sub(),make_pad(),make_stab(),make_bell(),
            make_kick(),make_snare(),make_hat(False),make_crash(),make_tom(),make_fx(),make_sparkle(),make_hat(True)]

if __name__=='__main__':
    ss=all_samples()
    for i,s in enumerate(ss,1):
        print(i,s['name'],len(s['data']),'loop',s['loop_start'],s['loop_length'],'vol',s['volume'])
