import numpy as np, wave
sr=44100

def save_wav(path, data):
    # remove DC
    data=data - np.mean(data)
    peak=np.max(np.abs(data))
    if peak>0.99:
        data=data*0.99/peak
    y16=(data*32767).astype(np.int16)
    w=wave.open(path,"wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(y16.tobytes()); w.close()
    print(f"{path} peak {peak:.3f} mean {np.mean(data):.5f} len {len(data)}")

# Lead fixed: square+saw zero mean, duty 0.5 for zero mean square
freq_lead=523.25
L_lead=25200
t=np.arange(L_lead)/sr
phase=2*np.pi*freq_lead*t
duty=0.5 # 50% square zero mean
square=np.where(np.mod(phase,2*np.pi) < 2*np.pi*duty, 1.0, -1.0) # mean 0
saw=2*np.mod(phase,2*np.pi)/(2*np.pi)-1
mix=0.5*square + 0.5*saw
# filter
a=0.35
y=np.zeros_like(mix)
y[0]=mix[0]
for i in range(1,len(mix)):
    y[i]=a*mix[i]+(1-a)*y[i-1]
# add subtle detune second voice at +7 cents to create chorus, but ensure loop: second voice freq =523.25*1.0041 ~525.4Hz, cycles in same length =525.4*25200/44100=300.3 not integer, will cause discontinuity 0.3 cycles ~0.3*2pi phase error. Use crossfade at loop point instead of perfect.
# For now keep single voice to keep loop clean
y=np.tanh(y*1.1)
save_wav("/tmp/lead.wav", y*0.9)

# Pad fixed
freq_pad=523.25
L_pad=25200
t=np.arange(L_pad)/sr
phase=2*np.pi*freq_pad*t
sine=np.sin(phase)
tri=2*np.arcsin(np.sin(phase))/np.pi
square_pad=np.where(np.mod(phase,2*np.pi)<np.pi, 1, -1)
mix_pad=0.4*sine + 0.4*tri + 0.2*square_pad
a=0.12
y=np.zeros_like(mix_pad)
y[0]=mix_pad[0]
for i in range(1,len(mix_pad)):
    y[i]=a*mix_pad[i]+(1-a)*y[i-1]
# add second detuned voice at -0.5% but we will create loop with crossfade: generate second voice separately and crossfade loop point
freq_det=freq_pad*0.996
phase2=2*np.pi*freq_det*t
sine2=np.sin(phase2)*0.3
mix_pad=y*0.75 + sine2
# remove DC, but due to detune sum, loop will have slight discontinuity at end: we can apply short fade at loop seam: crossfade 200 samples
fade=200
# crossfade loop point: blend end with start
mix_pad[:fade]=mix_pad[:fade]*(np.linspace(0,1,fade)) + mix_pad[-fade:]*(np.linspace(1,0,fade))  # crude
mix_pad[-fade:]=mix_pad[-fade:]*(np.linspace(1,0,fade)) + mix_pad[:fade]*(np.linspace(0,1,fade))
save_wav("/tmp/pad.wav", mix_pad*0.75)

# Bass fixed: ensure zero mean, use sine+square zero mean
freq_bass=130.8125
L_bass=100800
t=np.arange(L_bass)/sr
phase=2*np.pi*freq_bass*t
sine_b=np.sin(phase)
square_b=np.where(np.mod(phase,2*np.pi)<np.pi, 1, -1)
phase_sub=2*np.pi*(freq_bass*0.5)*t
sine_sub=np.sin(phase_sub)
mix_b=0.5*sine_b + 0.3*square_b + 0.4*sine_sub
a=0.08
y=np.zeros_like(mix_b)
y[0]=mix_b[0]
for i in range(1,len(mix_b)):
    y[i]=a*mix_b[i]+(1-a)*y[i-1]
y=np.tanh(y*1.3)
# remove DC already via save
save_wav("/tmp/bass.wav", y*0.85)

# Kick already zero mean? Kick sine with exp decay is zero mean, but check
# Regenerate kick with zero mean correction (should be fine)
import pathlib
# Keep existing kick/snare/hihat as they were zero mean? Check kick mean
for path in ["/tmp/kick.wav","/tmp/snare.wav","/tmp/hihat.wav","/tmp/hihat_open.wav","/tmp/crash.wav"]:
    w=wave.open(path)
    data=np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)/32768
    print(path, "mean", np.mean(data), "peak", np.max(np.abs(data)))
    w.close()
    # fix if needed
    if abs(np.mean(data))>0.01:
        data=data-np.mean(data)
        w=wave.open(path,"wb")
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((data*32767).astype(np.int16).tobytes())
        w.close()
        print("fixed DC", path)

