"""The instrument set: every sound is synthesised from scratch here."""
import numpy as np
import synth as S

SR = S.SR

def _pulse(ph, duty, nh):
    v = np.zeros_like(ph)
    for h in range(1, nh+1):
        a = 2.0/(np.pi*h)*np.sin(np.pi*h*duty)*2.0
        v += a*np.sin(2*np.pi*h*ph)
    return v

def _saw(ph, nh, tilt=1.0):
    v = np.zeros_like(ph)
    for h in range(1, nh+1):
        v += (tilt**(h-1))/h*np.sin(2*np.pi*h*ph)
    return v*1.6

def lead_wave():
    def w(ph):
        a = _pulse(ph, 0.25, 12)
        b = _pulse(ph, 0.125, 12)*0.35
        return a*0.8 + b
    data, a, L = S.make_loop(w, k=16, attack=0.0035)
    return S.to_sample(data, 8, 0.92, seed=11), a, L

def arp_wave():
    n = int(0.30*SR)
    t = S.t_axis(n)
    ph = t*S.C4
    v = _pulse(ph, 0.125, 22)*0.8 + _pulse(ph, 0.5, 10)*0.25
    e = S.env_exp(n, 0.072, a=0.0012)
    click = S.noise(n, 5)*np.exp(-t/0.0012)*0.25
    x = v*e + click*e
    x = S.lowpass_fft(x, 12000, 2)
    return S.to_sample(x, 8, 0.95, seed=12)

def bass_wave():
    n = int(0.30*SR)
    t = S.t_axis(n)
    ph = t*S.C4
    bright = _saw(ph, 26, 0.92)
    dull = _saw(ph, 6, 0.7)
    sub = np.sin(2*np.pi*S.C4*t)*0.9 + np.sin(2*np.pi*S.C4*2*t)*0.18
    k = np.exp(-t/0.035)
    v = (bright*k + dull*(1-k))*0.55 + sub*0.6
    e = S.env_exp(n, 0.052, a=0.0015)
    x = v*e
    x = S.lowpass_fft(x, 7000, 3)
    return S.to_sample(x, 8, 0.95, seed=13)

def pad_wave():
    def w(ph):
        v = np.zeros_like(ph)
        for det, amp in ((1.0, 0.5), (1.004, 0.34), (0.996, 0.34)):
            v += amp*_saw(ph*det, 9, 0.82)
        return v
    data, a, L = S.make_loop(w, k=32, attack=0.30, xfade=260)
    data = S.lowpass_fft(data, 3600, 3)
    return S.to_sample(data, 8, 0.9, seed=14), a, L

def bell_wave():
    n = int(4.0*SR)
    t = S.t_axis(n)
    f = S.C4
    parts = [(1.0, 1.0, 1.6), (2.0, 0.42, 0.9), (3.01, 0.24, 0.5),
             (4.16, 0.13, 0.28), (5.43, 0.08, 0.16), (6.8, 0.05, 0.10)]
    x = np.zeros(n)
    for mult, amp, tau in parts:
        x += amp*np.sin(2*np.pi*f*mult*t)*np.exp(-t/tau)
    x *= np.minimum(t/0.002, 1.0)
    x += S.noise(n, 21)*np.exp(-t/0.004)*0.06
    return S.to_sample(x, 8, 0.93, seed=15)

def kick_wave():
    n = int(0.42*SR)
    t = S.t_axis(n)
    f = 47 + 118*np.exp(-t/0.028)
    ph = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(ph)*np.exp(-t/0.105)
    click = S.highpass_fft(S.noise(n, 31), 2500, 3)*np.exp(-t/0.0022)*0.5
    x = body*1.0 + click
    x = np.tanh(x*1.25)*0.9
    return S.to_sample(x, 8, 0.97, seed=16)

def snare_wave():
    n = int(0.32*SR)
    t = S.t_axis(n)
    nz = S.bandpass_fft(S.noise(n, 41), 1300, 7500, 3)
    tone = (np.sin(2*np.pi*196*t)*0.5 + np.sin(2*np.pi*330*t)*0.3)*np.exp(-t/0.045)
    x = nz*np.exp(-t/0.062)*0.95 + tone*0.6
    x *= np.minimum(t/0.0008, 1.0)
    return S.to_sample(x, 8, 0.95, seed=17)

def clap_wave():
    n = int(0.40*SR)
    t = S.t_axis(n)
    nz = S.bandpass_fft(S.noise(n, 43), 900, 5200, 4)
    e = np.exp(-t/0.10)*0.7
    for off in (0.0, 0.009, 0.019):
        e += np.exp(-np.maximum(t-off, 0)/0.006)*(t >= off)*0.8
    x = nz*e*np.minimum(t/0.0006, 1.0)
    return S.to_sample(x, 8, 0.94, seed=18)

def hat_wave(open_=False):
    dur = 0.42 if open_ else 0.09
    n = int(dur*SR)
    t = S.t_axis(n)
    nz = S.highpass_fft(S.noise(n, 51 if open_ else 52), 5600 if open_ else 6400, 3)
    nz += S.bandpass_fft(S.noise(n, 53), 7000, 13000, 2)*0.55
    tau = 0.10 if open_ else 0.019
    x = nz*np.exp(-t/tau)*np.minimum(t/0.0004, 1.0)
    return S.to_sample(x, 8, 0.93, seed=19 if open_ else 20)

def crash_wave():
    n = int(2.2*SR)
    t = S.t_axis(n)
    nz = S.highpass_fft(S.noise(n, 61), 4200, 2)
    nz += S.bandpass_fft(S.noise(n, 62), 6000, 13000, 2)*0.5
    e = np.exp(-t/0.55)*0.8 + np.exp(-t/0.12)*0.3
    x = nz*e*np.minimum(t/0.001, 1.0)
    return S.to_sample(x, 8, 0.9, seed=21)

def tom_wave():
    n = int(0.36*SR)
    t = S.t_axis(n)
    f = 105 + 95*np.exp(-t/0.05)
    ph = 2*np.pi*np.cumsum(f)/SR
    x = np.sin(ph)*np.exp(-t/0.10) + S.noise(n, 71)*np.exp(-t/0.006)*0.12
    return S.to_sample(x, 8, 0.94, seed=22)

def riser_wave(bars=2, bpm=132):
    dur = bars*16*6/(bpm*0.4)
    n = int(dur*SR)
    t = S.t_axis(n)
    u = t/dur
    nz = S.noise(n, 81)
    # moving bandpass via short time blocks
    out = np.zeros(n)
    blk = 512
    for i in range(0, n, blk):
        seg = nz[i:i+blk]
        c = 350*(6000/350)**u[i]
        out[i:i+blk] = S.bandpass_fft(seg, c*0.6, c*1.6, 3)
    amp = u**2.0
    tone = np.sin(2*np.pi*(220*2**(2*u))*t)*0.10*u**2
    x = out*amp*1.5 + tone
    x *= np.minimum(t/0.05, 1.0)
    return S.to_sample(x, 8, 0.9, seed=23)

def impact_wave():
    n = int(1.6*SR)
    t = S.t_axis(n)
    f = 42 + 40*np.exp(-t/0.10)
    ph = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(ph)*np.exp(-t/0.35)
    nz = S.highpass_fft(S.noise(n, 91), 3000, 2)*np.exp(-t/0.22)*0.35
    x = body + nz
    return S.to_sample(x, 8, 0.95, seed=24)
