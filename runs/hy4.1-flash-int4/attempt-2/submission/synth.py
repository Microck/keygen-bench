import numpy as np, wave, os, base64, math

SR = 44100
OUT = '/workspace/work/samples'
os.makedirs(OUT, exist_ok=True)

def save(name, x, sr=SR):
    x = np.asarray(x, dtype=np.float64)
    peak = np.abs(x).max()
    if peak > 0:
        x = x / peak
    x = np.tanh(1.75 * x)
    x = x / np.abs(x).max() * 0.92
    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype('<i2')
    w = wave.open(f'{OUT}/{name}.wav', 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(pcm.tobytes())
    w.close()
    open(f'{OUT}/{name}.b64','w').write(base64.b64encode(pcm.tobytes()).decode())
    print(f'{name:10s} N={len(pcm):6d} peak={peak:.3f} dur={len(pcm)/sr:.3f}s')
    return pcm

def best_loop(f0, lo=1500, hi=5000):
    """find loop length L (samples @44100) so that f0*L/44100 is nearest integer m"""
    best = None
    for L in range(lo, hi+1):
        m = round(f0*L/SR)
        if m < 1: continue
        err = abs(SR*m/L - f0)
        if best is None or err < best[0]:
            best = (err, L, m, SR*m/L)
    return best

def make_periodic(f0, L, m, harmonics, phase=0.0):
    """sum of harmonics of exact periodic freq SR*m/L over L samples"""
    f = SR*m/L
    t = np.arange(L)/SR
    y = np.zeros(L)
    for h, amp in harmonics.items():
        y += amp*np.sin(2*np.pi*f*h*t + phase*h)
    return y

def bright_saw_loop(f0, L, m, n_harm=10, slope=1.15, detune=0.0):
    # two slightly detuned oscillators; detune must stay harmonic within L for exact loop
    # use phase-modulated harmonic instead: subtle FM with integer modulator cycles
    t = np.arange(L)/SR
    f = SR*m/L
    y = np.zeros(L)
    for h in range(1, n_harm+1):
        amp = 1.0/(h**slope)
        # small sinusoidal phase wobble with integer cycles k over loop
        if detune:
            wob = detune*np.sin(2*np.pi*2*t/L*L)  # 2 cycles per loop
            y += amp*np.sin(2*np.pi*f*h*t + wob*h)
        else:
            y += amp*np.sin(2*np.pi*f*h*t)
    return y

# ============================================================
# Pitched instruments: R=+12, C4 reference f0=690.0 Hz
# ============================================================
F0 = 690.0

# --- LEAD: bright square/saw hybrid, snappy attack, steady loop ---
err, L, m, fl = best_loop(F0, 1600, 3000)
print('LEAD loop', L, m, fl, 'err', err)
steady = bright_saw_loop(F0, L, m, n_harm=11, slope=0.95, detune=0.09)
steady *= (0.92 + 0.08*np.sin(2*np.pi*2*np.arange(L)/L))  # 2-cycle tremolo, seamless
# attack section: brighter & rising
att = np.arange(2600)
t_att = att/SR
lead_att = np.zeros(2600)
for h in range(1, 15):
    amp = 1.0/(h**0.75)
    bright = np.exp(-t_att*(1.8 + 0.25*h))
    lead_att += amp*(0.35 + 0.65*bright)*np.sin(2*np.pi*F0*h*t_att)
env_a = np.minimum(1.0, att/380.0)**0.8
lead_att *= env_a
# crossfade last 300 samples of attack into start of steady
cf = 300
a = lead_att[-cf:]; b = steady[:cf]
w = np.linspace(0,1,cf)
lead_att[-cf:] = a*(1-w) + b*w
lead = np.concatenate([lead_att, steady, steady[:L]])
save('lead', lead)
# loop_start=2600, loop_length=L

# --- CHORD: warm saw-ish, softer attack, steady loop ---
err, Lc, mc, flc = best_loop(F0, 1600, 3000)
steady_c = bright_saw_loop(F0, Lc, mc, n_harm=8, slope=1.45, detune=0.04)
steady_c *= (0.95 + 0.05*np.sin(2*np.pi*np.arange(Lc)/Lc))
attc = np.arange(2000)
tac = attc/SR
ch_att = np.zeros(2000)
for h in range(1, 9):
    ch_att += (1.0/(h**1.35))*np.sin(2*np.pi*F0*h*tac)
ch_att *= np.minimum(1.0, attc/900.0)**0.9
cf = 250
w = np.linspace(0,1,cf)
ch_att[-cf:] = ch_att[-cf:]*(1-w) + steady_c[:cf]*w
chord = np.concatenate([ch_att, steady_c, steady_c[:Lc]])
save('chord', chord)
# loop_start=2000, loop_length=Lc

# --- ARP: 16th pluck, bright transient + fast harmonic decay ---
Na = 6200
ta = np.arange(Na)/SR
arp = np.zeros(Na)
env_arp = np.exp(-np.arange(Na)/2300.0) * np.minimum(1.0, np.arange(Na)/120.0)
for h in range(1, 12):
    harm_env = np.exp(-np.arange(Na)/(2600.0/(h**0.45)))
    arp += (1.0/(h**0.85)) * harm_env * np.sin(2*np.pi*F0*h*ta + 0.12*h)
arp *= env_arp
# fade end to zero
fade = 400
arp[-fade:] *= np.linspace(1,0,fade)
save('arp', arp)

# --- BASS: R=+24, C4 reference f0=345 Hz, looped punchy bass ---
F0B = 345.0
err, Lb, mb, flb = best_loop(F0B, 3200, 5000)
print('BASS loop', Lb, mb, flb, 'err', err)
steady_b = np.zeros(Lb)
for h in range(1, 7):
    steady_b += (1.0/(h**1.25))*np.sin(2*np.pi*(SR*mb/Lb)*h*np.arange(Lb)/SR)
attb = np.arange(2200)
tab = attb/SR
bass_att = np.zeros(2200)
for h in range(1, 10):
    bass_att += (1.0/(h**0.95))*np.exp(-tab*(12+3*h))*np.sin(2*np.pi*F0B*h*tab)
bass_att += 0.55*np.sin(2*np.pi*F0B*tab)*np.minimum(1.0, attb/90.0)
cf = 300
w = np.linspace(0,1,cf)
bass_att[-cf:] = bass_att[-cf:]*(1-w) + steady_b[:cf]*w
bass = np.concatenate([bass_att, steady_b, steady_b[:Lb]])
save('bass', bass)
# loop_start=2200, loop_length=Lb

# ============================================================
# Drums: R=+24, effective sample rate at note 48 = 31572 Hz
# ============================================================
SD = 31572.0
rng = np.random.default_rng(20240617)

def lp(x, cutoff):
    # one-pole lowpass
    a = 1 - np.exp(-2*np.pi*cutoff/SD)
    y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s += a*(x[i]-s); y[i] = s
    return y

def hp(x, cutoff):
    return x - lp(x, cutoff)

# --- KICK ---
T = 0.32; n = int(T*SD); t = np.arange(n)/SD
f_inst = 47 + 155*np.exp(-t/0.020)
phase = 2*np.pi*np.cumsum(f_inst)/SD
kick = np.sin(phase)*np.exp(-t/0.095)*np.minimum(1.0,t/0.0015)
click = hp(rng.standard_normal(n), 1400)*np.exp(-t/0.004)*0.30
kick = np.tanh(1.55*(kick + click))
kick[-200:] *= np.linspace(1,0,200)
save('kick', kick, SD)

# --- SNARE ---
T = 0.23; n = int(T*SD); t = np.arange(n)/SD
noise = rng.standard_normal(n)
noise_bp = lp(hp(noise, 900), 7500)
body = (0.75*np.sin(2*np.pi*188*t) + 0.35*np.sin(2*np.pi*338*t))*np.exp(-t/0.048)
sn = noise_bp*np.exp(-t/0.070)*0.85 + body*0.7
sn *= np.minimum(1.0, t/0.0008)
sn[-300:] *= np.linspace(1,0,300)
save('snare', sn, SD)

# --- CLAP ---
T = 0.28; n = int(T*SD); t = np.arange(n)/SD
noise_bp = lp(hp(rng.standard_normal(n), 1100), 6800)
env = np.zeros(n)
for delay, amp in [(0.0, 1.0), (0.011, 0.85), (0.022, 0.95)]:
    i0 = int(delay*SD)
    env[i0:] += amp*np.exp(-(t[:n-i0])/0.008)
env += 0.55*np.exp(-t/0.075)
env *= np.minimum(1.0, t/0.0006)
clap = noise_bp*env
clap[-400:] *= np.linspace(1,0,400)
save('clap', clap, SD)

# --- CLOSED HAT ---
T = 0.060; n = int(T*SD); t = np.arange(n)/SD
partials = [205, 304, 369, 522, 540, 800, 1120]
met = np.zeros(n)
for p in partials:
    met += np.sign(np.sin(2*np.pi*p*t))*0.16
met = lp(hp(met, 3500), 14000)*0.7 + hp(rng.standard_normal(n), 5200)*0.45
hatc = met*np.exp(-t/0.014)*np.minimum(1.0,t/0.0005)
hatc[-120:] *= np.linspace(1,0,120)
save('hat_c', hatc, SD)

# --- OPEN HAT ---
T = 0.34; n = int(T*SD); t = np.arange(n)/SD
met = np.zeros(n)
for p in partials:
    met += np.sign(np.sin(2*np.pi*p*t))*0.16
met = lp(hp(met, 3500), 14000)*0.7 + hp(rng.standard_normal(n), 5200)*0.45
hato = met*np.exp(-t/0.085)*np.minimum(1.0,t/0.0005)
hato[-500:] *= np.linspace(1,0,500)
save('hat_o', hato, SD)

# --- CRASH ---
T = 1.15; n = int(T*SD); t = np.arange(n)/SD
cr = lp(hp(rng.standard_normal(n), 2600), 13000)
cr += 0.25*np.sign(np.sin(2*np.pi*397*t)) + 0.2*np.sign(np.sin(2*np.pi*611*t))
cr = hp(cr, 2800)
cr *= np.exp(-t/0.32)*np.minimum(1.0,t/0.002)
cr[-1000:] *= np.linspace(1,0,1000)
save('crash', cr, SD)

# --- RISER (noise sweep) ---
T = 1.60; n = int(T*SD); t = np.arange(n)/SD
noise = rng.standard_normal(n)
# time-varying one-pole lowpass + highpass by block interpolation
rise = np.zeros(n)
a_lp = 1 - np.exp(-2*np.pi*(400 + 9500*(t/T)**2)/SD)
s = 0.0
for i in range(n):
    s += a_lp[i]*(noise[i]-s)
    rise[i] = s
a_hp = 1 - np.exp(-2*np.pi*(300 + 2200*(t/T)**2)/SD)
s2 = 0.0
rh = np.zeros(n)
for i in range(n):
    s2 += a_hp[i]*(rise[i]-s2)
    rh[i] = rise[i]-s2
rise = rh
rise *= (0.15 + 0.85*(t/T)**1.6)*np.minimum(1.0, (T-t)/0.015)
save('riser', rise, SD)

# --- TOM (fill) ---
T = 0.28; n = int(T*SD); t = np.arange(n)/SD
f_inst = 95 + 145*np.exp(-t/0.055)
tom = np.sin(2*np.pi*np.cumsum(f_inst)/SD)*np.exp(-t/0.085)*np.minimum(1.0,t/0.002)
tom += hp(rng.standard_normal(n), 1800)*np.exp(-t/0.008)*0.15
tom[-300:] *= np.linspace(1,0,300)
save('tom', tom, SD)
