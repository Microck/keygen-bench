import numpy as np

SR = 44100
# Playback step at note C-4 (XM note 48) is 8363/44100.
# So a sample whose content is a sine at f_c played at note N (XM note number n = octave*12+semi, C-0=0)
# sounds at f_c * (8363/44100) * 2^((n-48)/12).
# XM note number: C-4 -> 4*12+0 = 48. A-4 -> 4*12+9 = 57.
# MIDI note = XM note + 12 (since MIDI C-4=60, XM C-4=48).
STEP0 = 8363.0/44100.0
XM_C4 = 48

def xm_note_number(note_str):
    """'C-4' -> 48, 'A-4' -> 57, 'C#5' -> 61. Format: name + '-' + octave, or name# + octave."""
    names={'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
    s=note_str
    if '-' in s:
        name, octv = s.split('-')
        octv=int(octv)
    else:
        # e.g. 'C#5'
        if s[1]=='#': name=s[:2]; octv=int(s[2:])
        else: name=s[0]; octv=int(s[1:])
    return octv*12+names[name]

def xm_to_freq(n):
    """Frequency produced when a sample with content frequency 1 Hz is played at XM note n."""
    return STEP0 * 2**((n-XM_C4)/12)

def content_freq_for(target_freq, note_str):
    """Content frequency to bake into the sample so that playing `note_str` yields target_freq."""
    n = xm_note_number(note_str)
    return target_freq / xm_to_freq(n)

def note_freq(note_str):
    """Standard equal-temperament frequency for a note name like 'C-4' (MIDI convention C-4=261.63)."""
    n = xm_note_number(note_str)
    midi = n + 12
    return 440.0*2**((midi-69)/12)

def t_axis(dur, sr=SR): return np.arange(int(dur*sr))/sr

def sine(f, dur, sr=SR, phase=0.0): return np.sin(2*np.pi*f*t_axis(dur,sr)+phase)
def saw(f, dur, sr=SR):
    t=t_axis(dur,sr); return 2*((f*t)%1.0)-1
def square(f, dur, sr=SR, duty=0.5):
    t=t_axis(dur,sr); return np.where((f*t)%1.0<duty,1.0,-1.0)
def tri(f, dur, sr=SR):
    t=t_axis(dur,sr); p=(f*t)%1.0; return 4*np.abs(p-0.5)-1
def noise(dur, sr=SR, seed=0):
    rng=np.random.default_rng(seed); return rng.uniform(-1,1,int(dur*sr))
def lp(x, cutoff, sr=SR):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr)
    return np.fft.irfft(X/np.sqrt(1.0+(f/cutoff)**4), len(x))
def hp(x, cutoff, sr=SR):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr)
    return np.fft.irfft(X/np.sqrt(1.0+(cutoff/np.maximum(f,1e-9))**4), len(x))
def bp(x, lo, hi, sr=SR):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr)
    H=1.0/np.sqrt(1.0+(lo/np.maximum(f,1e-9))**4)/np.sqrt(1.0+(f/hi)**4)
    return np.fft.irfft(X*H, len(x))
def env_adsr(n,a=0.005,d=0.1,s=0.7,r=0.2,sr=SR):
    a_n=max(1,int(a*sr)); d_n=max(1,int(d*sr)); r_n=max(1,int(r*sr))
    sus_n=max(0,n-a_n-d_n-r_n)
    e=np.concatenate([np.linspace(0,1,a_n),np.linspace(1,s,d_n),np.full(sus_n,s),np.linspace(s,0,r_n)])
    if len(e)<n: e=np.concatenate([e,np.zeros(n-len(e))])
    return e[:n]
def expdec(n,tau=0.2,sr=SR): return np.exp(-np.arange(n)/(tau*sr))
def norm(x,peak=0.9):
    m=np.max(np.abs(x)); return x*(peak/m) if m>1e-9 else x
def fade(x,fin=0.002,fout=0.01,sr=SR):
    x=x.copy(); ni=int(fin*sr); no=int(fout*sr)
    if ni>0: x[:ni]*=np.linspace(0,1,ni)
    if no>0: x[-no:]*=np.linspace(1,0,no)
    return x

# ---- instrument builders: all return (pcm_float_array, loop_start, loop_len, flags) ----
# Content is generated at "content frequency" such that playing at the reference note gives the intended pitch.
# We bake each sample at the frequency it will have at XM note C-4 (n=48) => content freq = desired_freq/STEP0.
# Then any note played will be transposed correctly relative to C-4.

def make_tone(dur, freq_at_C4, waveform='sine', duty=0.5, sr=SR, detune_cents=0.0, harmonics=None):
    """Generate a sample whose pitch at note C-4 is freq_at_C4."""
    fc = freq_at_C4/STEP0
    fc *= 2**(detune_cents/1200.0)
    n = int(dur*sr)
    t = np.arange(n)/sr
    if harmonics is not None:
        x = np.zeros(n)
        for k, amp in harmonics:
            x += amp*np.sin(2*np.pi*fc*k*t)
    elif waveform=='sine':
        x = np.sin(2*np.pi*fc*t)
    elif waveform=='saw':
        x = 2*((fc*t)%1.0)-1
    elif waveform=='square':
        x = np.where((fc*t)%1.0<duty, 1.0, -1.0)
    elif waveform=='tri':
        p=(fc*t)%1.0; x = 4*np.abs(p-0.5)-1
    return x

def make_pluck(dur, freq_at_C4, sr=SR, tau=0.15, bright=0.5, harmonics=6):
    """Plucked string: sum of harmonics with exponential decay, higher harmonics decay faster."""
    fc = freq_at_C4/STEP0
    n = int(dur*sr)
    t = np.arange(n)/sr
    x = np.zeros(n)
    for k in range(1, harmonics+1):
        amp = (bright**(k-1))/k
        tau_k = tau/(1+0.6*(k-1))
        x += amp*np.sin(2*np.pi*fc*k*t)*np.exp(-t/tau_k)
    return x

def make_bass(dur, freq_at_C4, sr=SR):
    fc = freq_at_C4/STEP0
    n = int(dur*sr)
    t = np.arange(n)/sr
    x = np.sin(2*np.pi*fc*t) + 0.35*np.sin(2*np.pi*2*fc*t) + 0.15*np.sin(2*np.pi*3*fc*t)
    x *= np.exp(-t/0.25)
    return x

def make_pad(dur, freq_at_C4, sr=SR, detune=0.006):
    """Slow-attack detuned saw pad, loopable."""
    fc = freq_at_C4/STEP0
    n = int(dur*sr)
    t = np.arange(n)/sr
    x = np.zeros(n)
    for d in [-detune, 0.0, detune]:
        f = fc*(1+d)
        x += 2*((f*t+0.13)%1.0)-1
    x = x/3.0
    # lowpass to soften
    x = lp(x, min(fc*8, 8000))
    # fade in/out for loop safety
    a=int(0.05*sr)
    x[:a]*=np.linspace(0,1,a); x[-a:]*=np.linspace(1,0,a)
    return x

def make_lead(dur, freq_at_C4, sr=SR):
    """Bright saw lead with slight vibrato baked? No - keep clean saw, lowpassed."""
    fc = freq_at_C4/STEP0
    n = int(dur*sr)
    t = np.arange(n)/sr
    x = 2*((fc*t)%1.0)-1
    x = lp(x, min(fc*10, 12000))
    return x

def make_noise_hit(dur=0.15, sr=SR, seed=1, lo=200, hi=8000, tau=0.05):
    n=int(dur*sr)
    x = noise(dur, sr, seed)
    x = bp(x, lo, hi)
    x *= np.exp(-np.arange(n)/(tau*sr))
    return x

def make_kick(dur=0.30, sr=SR, f_start=120.0, f_end=45.0):
    """Kick drum: pitch sweep. Content frequencies are in sample-rate domain; but pitch shift applies.
    We bake at C-4 reference: the sweep should be defined in output Hz, so divide by STEP0."""
    n=int(dur*sr)
    t=np.arange(n)/sr
    # output frequency sweep f_out(t) = f_end + (f_start-f_end)*exp(-t/0.03)
    f_out = f_end + (f_start-f_end)*np.exp(-t/0.03)
    # content freq = f_out/STEP0, phase = integral
    f_c = f_out/STEP0
    phase = 2*np.pi*np.cumsum(f_c)/sr
    x = np.sin(phase)*np.exp(-t/0.12)
    # click
    click = noise(dur, sr, 7)*np.exp(-t/0.004)*0.3
    x = x + hp(click, 1000)
    fo=min(int(0.05*sr), len(x)//4); x[-fo:]*=np.linspace(1,0,fo)
    return x

def make_snare(dur=0.25, sr=SR, seed=3):
    n=int(dur*sr)
    t=np.arange(n)/sr
    nz = bp(noise(dur,sr,seed), 1200, 9000)*np.exp(-t/0.06)
    tone = np.sin(2*np.pi*(180.0/STEP0)*t)*np.exp(-t/0.05)*0.5
    x = nz+tone
    fo=min(int(0.05*sr), len(x)//4); x[-fo:]*=np.linspace(1,0,fo)
    return x

def make_hat(dur=0.08, sr=SR, seed=5, tau=0.02):
    n=int(dur*sr)
    t=np.arange(n)/sr
    x = hp(noise(dur,sr,seed), 6000)*np.exp(-t/tau)
    fo=min(int(0.02*sr), len(x)//4); x[-fo:]*=np.linspace(1,0,fo)
    return x

def make_crash(dur=1.2, sr=SR, seed=9):
    n=int(dur*sr)
    t=np.arange(n)/sr
    x = hp(noise(dur,sr,seed), 3000)*np.exp(-t/0.4)
    fo=min(int(0.1*sr), len(x)//4); x[-fo:]*=np.linspace(1,0,fo)
    return x
