import numpy as np, wave, pathlib, math, os
sr=44100

def save_wav(path, data, sr=44100):
    # data float32 -1..1 to int16
    # normalize to prevent clipping
    peak=np.max(np.abs(data))
    if peak>0.99:
        data=data*0.99/peak
    y16=(data*32767).astype(np.int16)
    w=wave.open(path,"wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(y16.tobytes())
    w.close()
    print(f"saved {path} len {len(data)} ({len(data)/sr:.3f}s) peak {peak:.3f}")

# Lead: 523.25Hz C5, length 25200 (299 cycles)
freq_lead=523.25
L_lead=25200  # 299 cycles exact
t=np.arange(L_lead)/sr
phase=2*np.pi*freq_lead*t
# waveform: square duty 0.4 + saw
duty=0.38
square=np.where(np.mod(phase, 2*np.pi) < 2*np.pi*duty, 1.0, -1.0)
saw=2*np.mod(phase, 2*np.pi)/(2*np.pi)-1 # -1..1
# triangle for extra warmth
# triangle could be integrated square but skip
mix=0.55*square + 0.45*saw
# simple 1-pole lowpass to soften harsh top
# apply filter: y[n]= a*x[n] + (1-a)*y[n-1] with a=0.35 maybe
a=0.4
y=np.zeros_like(mix)
y[0]=mix[0]
for i in range(1,len(mix)):
    y[i]=a*mix[i]+(1-a)*y[i-1]
# mild overdrive
y=np.tanh(y*1.2)
# normalize
y=y/np.max(np.abs(y))*0.85
save_wav("/tmp/lead.wav", y)

# Pad: same freq 523.25 but warmer, using sine+triangle+saw filtered
freq_pad=523.25
L_pad=25200
t=np.arange(L_pad)/sr
phase=2*np.pi*freq_pad*t
sine=np.sin(phase)
# triangle: 2*abs(2*(phase%2pi/2pi)-1)-1 -> actually saw to triangle
saw_pad=2*np.mod(phase, 2*np.pi)/(2*np.pi)-1
tri=np.where(saw_pad>=0, 1-saw_pad*2, -1 - saw_pad*2) # approx triangle? simpler: triangle via asin(sin)
tri = 2*np.arcsin(np.sin(phase))/np.pi  # perfect triangle -1..1
# square with different duty
square_pad=np.where(np.mod(phase,2*np.pi)<np.pi, 1, -1)
mix_pad=0.4*sine + 0.35*tri + 0.25*square_pad
# lowpass more
a=0.15
y=np.zeros_like(mix_pad)
y[0]=mix_pad[0]
for i in range(1,len(mix_pad)):
    y[i]=a*mix_pad[i]+(1-a)*y[i-1]
# slow attack envelope baked? But for looping we want steady, we'll add slight chorus detune via second voice
# create detuned voice at +0.07 semitone ~0.4% -> freq*1.004
freq_det=freq_pad*1.004
phase2=2*np.pi*freq_det*np.arange(L_pad)/sr
sine2=np.sin(phase2)
mix_pad = y*0.7 + sine2*0.3
# normalize
mix_pad=mix_pad/np.max(np.abs(mix_pad))*0.7
# add subtle vibrato via FM? Could bake slow LFO into sample? But we can skip, tracker vibrato will do
save_wav("/tmp/pad.wav", mix_pad)

# Bass: 130.81Hz C3, length 100800 (299 cycles of C5 but for C3 need 100800)
freq_bass=130.8125  # C3
L_bass=100800  # 299 cycles for C5 equivalent, for C3 this is 74.75? Wait we computed minimal L for C3 is 100800 with 299 cycles of C5? Actually for C3 freq 130.8125, cycles in 100800 =130.8125*100800/44100=299 cycles? Let's compute: 130.8125*100800/44100=130.8125*2.2857=299 indeed! So 100800 is integer cycles for C3 as well (since it's 1/4 of 523.25, cycles 299/4? Wait 130*100800/44100=299? Compute: 130.8125*100800=13185900/44100? 13185900/44100=299? 13185900/44100=299? Let's see 299*44100=13185900 indeed. So 130.8125*100800=131858... Wait 130.8125*100800=13185900 exactly? 130.8125=2093/16=130.8125, *100800 =2093/16*100800=2093*6300=13185900 correct. So same product! So 100800 yields 299 cycles for C3 as well. Good.
t=np.arange(L_bass)/sr
phase=2*np.pi*freq_bass*t
# bass waveform: sine + square + sub octave
sine_b=np.sin(phase)
square_b=np.where(np.mod(phase,2*np.pi)<np.pi, 1, -1)
# sub octave at half freq
phase_sub=2*np.pi*(freq_bass*0.5)*t
sine_sub=np.sin(phase_sub)
mix_b=0.5*sine_b + 0.3*square_b + 0.4*sine_sub
# lowpass heavy to make subby
a=0.08
y=np.zeros_like(mix_b)
y[0]=mix_b[0]
for i in range(1,len(mix_b)):
    y[i]=a*mix_b[i]+(1-a)*y[i-1]
# distortion/saturation
y=np.tanh(y*1.5)
# add short attack click: first 200 samples boost
y[:200]*=np.linspace(0.1,1,200)
y=y/np.max(np.abs(y))*0.85
save_wav("/tmp/bass.wav", y)

# Kick: one-shot sweep
dur_kick=0.45
N_kick=int(sr*dur_kick)
t=np.arange(N_kick)/sr
# freq sweep exponential from 180 to 45Hz
f0=160
f1=38
# envelope for freq: f(t)=f1 + (f0-f1)*exp(-t*30)
freq_t=f1 + (f0-f1)*np.exp(-t*28)
phase=np.cumsum(2*np.pi*freq_t/sr)
# amplitude envelope: fast attack, exponential decay
amp=np.exp(-t*7)  # decay
# add click at start: boost first 5ms
click=np.exp(-t*300)
amp2=amp*(0.9+0.3*click)
kick=np.sin(phase)*amp2
# add distortion
kick=np.tanh(kick*1.3)
# normalize
kick=kick/np.max(np.abs(kick))*0.95
# add tail fade
kick[-1000:]*=np.linspace(1,0,1000)
save_wav("/tmp/kick.wav", kick)

# Snare: body + noise
dur_snare=0.35
N_snare=int(sr*dur_snare)
t=np.arange(N_snare)/sr
# body sine at 190Hz with decay
freq_body=180
body=np.sin(2*np.pi*freq_body*t)*np.exp(-t*35)*0.6
# noise component: white noise bandpass via filtered noise? Simple highpass via differentiate
noise=np.random.randn(N_snare)
# simple highpass: difference
noise_hp=np.diff(noise, prepend=0)
# bandpass via moving average? We'll just use noise_hp
noise_env=np.exp(-t*18)*0.7 + np.exp(-t*45)*0.3
noise_comp=noise_hp*noise_env
# add snappy transient: first 10ms noise burst
snare=body+noise_comp
# filter lowpass a bit
a=0.6
y=np.zeros_like(snare)
y[0]=snare[0]
for i in range(1,len(snare)):
    y[i]=a*snare[i]+(1-a)*y[i-1]
snare=y
snare=snare/np.max(np.abs(snare))*0.85
# add tail
snare[-500:]*=np.linspace(1,0,500)
save_wav("/tmp/snare.wav", snare)

# Hihat closed: noise with high-pass
dur_hh=0.18
N_hh=int(sr*dur_hh)
t=np.arange(N_hh)/sr
noise=np.random.randn(N_hh)
# high-pass via differencing and bandpass around 8k
# simple: apply highpass filter: y = x - 0.9*x_prev? Let's do simple
noise_hp=np.zeros_like(noise)
noise_hp[0]=noise[0]
for i in range(1,len(noise)):
    noise_hp[i]=noise[i]-0.95*noise[i-1]
# envelope sharp decay
env=np.exp(-t*55)
hh=noise_hp*env*0.6
# high freq boost via pre-emphasis
hh=np.tanh(hh*1.0)
hh=hh/np.max(np.abs(hh))*0.7
save_wav("/tmp/hihat.wav", hh)

# Hihat open (longer)
dur_hho=0.35
N_hho=int(sr*dur_hho)
t=np.arange(N_hho)/sr
noise=np.random.randn(N_hho)
noise_hp=np.zeros_like(noise)
noise_hp[0]=noise[0]
for i in range(1,len(noise)):
    noise_hp[i]=noise[i]-0.95*noise[i-1]
env=np.exp(-t*18)
hho=noise_hp*env*0.5
hho=np.tanh(hho*1.0)
hho=hho/np.max(np.abs(hho))*0.6
save_wav("/tmp/hihat_open.wav", hho)

# Crash / impact: noise with slow decay and tonal component
dur_crash=1.2
N_crash=int(sr*dur_crash)
t=np.arange(N_crash)/sr
# tonal layer: stack of inharmonic frequencies like cymbal: 300, 540, 800, 1200
freqs=[310, 540, 810, 1150, 1700]
tonal=np.zeros(N_crash)
for f in freqs:
    tonal+=np.sin(2*np.pi*f*t)*np.exp(-t*3)* (1/(f/300))
# noise
noise=np.random.randn(N_crash)
noise_hp=np.zeros_like(noise)
noise_hp[0]=noise[0]
for i in range(1,len(noise)):
    noise_hp[i]=noise[i]-0.9*noise[i-1]
env_noise=np.exp(-t*4)
crash=tonal*0.4 + noise_hp*env_noise*0.4
crash=np.tanh(crash*1.1)
crash=crash/np.max(np.abs(crash))*0.8
# fade tail
crash[-2000:]*=np.linspace(1,0,2000)
save_wav("/tmp/crash.wav", crash)

print("All instruments generated")
