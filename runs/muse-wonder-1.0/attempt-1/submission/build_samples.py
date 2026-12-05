import numpy as np, wave, os
SR=8363
OUT="/workspace/work/samples"
os.makedirs(OUT, exist_ok=True)
def write8(path, data):
    data=np.clip(data,-1,1)
    with wave.open(path,"wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(1); wf.setframerate(SR)
        wf.writeframes((data*127+128).astype(np.uint8).tobytes())
    print(path, len(data))
def lowpass_fft(sig, sr, cutoff):
    S=np.fft.rfft(sig); fr=np.fft.rfftfreq(len(sig),1/sr)
    gain=1.0/np.sqrt(1.0+(fr/max(cutoff,1.0))**8)
    return np.fft.irfft(S*gain, len(sig))
def cycles_wave(kind, cycles=1, per=64):
    N=cycles*per; x=(np.arange(N)%per)/per
    if kind=='pulse50': y=np.where(x<0.5,1.0,-1.0)
    elif kind=='pulse25': y=np.where(x<0.25,1.0,-1/3)
    elif kind=='tri': y=1-4*np.abs(np.round(x-0.25)-(x-0.25))
    else: raise ValueError
    passes=2
    y2=y.copy()
    # smooth circularly over whole repeated signal (seams are periodic)
    for _ in range(passes):
        y2=(np.roll(y2,1)+2*y2+np.roll(y2,-1))/4
    y2=y2/np.max(np.abs(y2))*0.88
    return y2
def pluck(midi_ref, bright, dur, partials, noise_amt, seed):
    N=int(SR*dur); t=np.arange(N)/SR; f=440*2**((midi_ref-69)/12)
    y=np.zeros(N)
    for k,a,d in partials: y+=a*np.sin(2*np.pi*f*k*t)*np.exp(-t*d)
    rng=np.random.default_rng(seed); y+=rng.standard_normal(N)*np.exp(-t*55)*noise_amt
    y=lowpass_fft(y,SR,bright)
    atk=int(SR*0.002); y[:atk]*=np.linspace(0,1,atk)
    y[-int(SR*0.06):]*=np.linspace(1,0,int(SR*0.06))
    return y/(np.max(np.abs(y)) or 1)*0.92
def kick():
    N=int(SR*0.24); t=np.arange(N)/SR; f=130*np.exp(-t*32)+43; ph=2*np.pi*np.cumsum(f)/SR
    y=np.sin(ph)*np.exp(-t*11.5); rng=np.random.default_rng(42); cn=int(SR*0.006)
    y[:cn]+=rng.standard_normal(cn)*np.exp(-np.arange(cn)/(SR*0.0015))*0.5
    y=lowpass_fft(y,SR,2800); y=y/(np.max(np.abs(y)) or 1)*0.97; y[-200:]*=np.linspace(1,0,200); return y
def noise_s(dur=0.55, seed=2024):
    N=int(SR*dur); rng=np.random.default_rng(seed); w=rng.standard_normal(N)
    y=w-np.convolve(w,np.ones(9)/9,mode='same'); y=np.convolve(y,[0.25,0.5,0.25],mode='same')
    y*=np.exp(-np.arange(N)/SR*2.2); return y/(np.max(np.abs(y)) or 1)*0.9
def snare():
    N=int(SR*0.32); t=np.arange(N)/SR; rng=np.random.default_rng(99)
    y=0.55*np.sin(2*np.pi*186*t)*np.exp(-t*22)+0.3*np.sin(2*np.pi*330*t)*np.exp(-t*30)
    nz=rng.standard_normal(N); nz=nz-np.convolve(nz,np.ones(7)/7,mode='same'); y+=nz*np.exp(-t*14)*0.85
    y=lowpass_fft(y,SR,6500); y=y/(np.max(np.abs(y)) or 1)*0.95; y[-200:]*=np.linspace(1,0,200); return y

write8(f"{OUT}/lead.wav", cycles_wave('pulse50'))
write8(f"{OUT}/bass.wav", cycles_wave('tri'))
write8(f"{OUT}/arp.wav", cycles_wave('pulse25'))
write8(f"{OUT}/pluck.wav", pluck(60,5200,1.67,((1,1.0,3.4),(2,0.48,5.6),(3,0.27,8.2),(4,0.15,11.5),(5,0.08,15.0)),0.12,1234))
write8(f"{OUT}/sparkle.wav", pluck(72,6800,1.1,((1,1.0,5.0),(2,0.5,8.0),(3,0.3,12.0),(4,0.15,17.0)),0.10,777))
write8(f"{OUT}/kick.wav", kick())
write8(f"{OUT}/noise.wav", noise_s())
write8(f"{OUT}/snare.wav", snare())
