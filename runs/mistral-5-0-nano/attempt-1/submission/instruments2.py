"""Instrument definitions v2 - full-scale, clean samples."""
import numpy as np, sys
sys.path.insert(0,'/workspace/work')
from synth2 import *
from pitchmap import note_value, freq_of_note

# Each builder returns (samples, relative_note, name)
# Recipe: record at home note pitch f0 = freq_of_note(home_nv), set relative_note = 61 - home_nv
# Then playing note nv gives exactly freq_of_note(nv).

def make_bass(freq_home, nv_home, dur=0.55, name="bass"):
    n = int(SR*dur)
    t = np.arange(n)/SR
    # sine fundamental + a bit of 2nd harmonic for definition, lowpassed
    x = np.sin(2*np.pi*freq_home*t)*0.9 + np.sin(2*np.pi*freq_home*2*t)*0.15
    x = lowpass(x, 800, SR, order=2)
    x *= adsr(n, SR, a=0.004, d=0.15, s=0.7, r=0.12)
    return normalize(x, 1.0), 61-nv_home, name

def make_lead(freq_home, nv_home, dur=0.55, name="lead"):
    n = int(SR*dur)
    x = bl_saw(freq_home, n)*0.65 + bl_square(freq_home, n, duty=0.35)*0.35
    x = lowpass(x, 4500, SR, order=2)
    x *= adsr(n, SR, a=0.004, d=0.08, s=0.65, r=0.12)
    return normalize(x, 1.0), 61-nv_home, name

def make_pad(freq_home, nv_home, dur=1.0, name="pad"):
    n = int(SR*dur)
    x = np.zeros(n)
    for det in [-0.005, 0.0, 0.006]:
        x += bl_saw(freq_home*(1+det), n)
    x /= 3
    x = lowpass(x, 2400, SR, order=2)
    x *= adsr(n, SR, a=0.12, d=0.25, s=0.65, r=0.35)
    return normalize(x, 0.9), 61-nv_home, name

def make_kick(freq_home, nv_home, dur=0.28, name="kick"):
    n = int(SR*dur)
    t = np.arange(n)/SR
    f = freq_home*(1 + 5*np.exp(-t*40))
    ph = 2*np.pi*np.cumsum(f)/SR
    x = np.sin(ph)
    x *= perc_env(n, SR, attack=0.0008, decay=0.09, curve=4.5)
    x = soft_clip(x, 1.2)
    return normalize(x, 1.0), 61-nv_home, name

def make_snare(freq_home, nv_home, dur=0.16, name="snare"):
    n = int(SR*dur)
    t = np.arange(n)/SR
    nz = noise(n, seed=1234)
    nz = bandpass(nz, 1500, 7000, SR)
    tone = np.sin(2*np.pi*freq_home*2*t)*0.35
    x = (nz*0.85 + tone) * perc_env(n, SR, attack=0.0008, decay=0.045, curve=5)
    return normalize(x, 0.95), 61-nv_home, name

def make_hat(freq_home, nv_home, dur=0.05, name="hat", open_=False):
    n = int(SR*dur)
    nz = noise(n, seed=77)
    nz = highpass(nz, 7000, SR, order=2)
    x = nz * perc_env(n, SR, attack=0.0005, decay=0.012 if not open_ else 0.05, curve=6)
    return normalize(x, 0.8), 61-nv_home, name

def make_arp(freq_home, nv_home, dur=0.22, name="arp"):
    n = int(SR*dur)
    t = np.arange(n)/SR
    x = bl_square(freq_home, n, duty=0.3)*0.7 + np.sin(2*np.pi*freq_home*t)*0.3
    x = highpass(x, 250, SR, order=1)
    x *= perc_env(n, SR, attack=0.001, decay=0.06, curve=4)
    return normalize(x, 0.9), 61-nv_home, name

def make_lead2(freq_home, nv_home, dur=0.50, name="lead2"):
    n = int(SR*dur)
    x = bl_square(freq_home, n, duty=0.5)*0.8 + bl_saw(freq_home, n)*0.2
    x = lowpass(x, 5200, SR, order=2)
    x *= adsr(n, SR, a=0.003, d=0.06, s=0.6, r=0.10)
    return normalize(x, 1.0), 61-nv_home, name

def make_sub(freq_home, nv_home, dur=0.55, name="sub"):
    n = int(SR*dur)
    t = np.arange(n)/SR
    x = np.sin(2*np.pi*freq_home*t)
    x *= adsr(n, SR, a=0.008, d=0.2, s=0.7, r=0.15)
    return normalize(x, 1.0), 61-nv_home, name

def make_crash(freq_home, nv_home, dur=0.9, name="crash"):
    n = int(SR*dur)
    nz = noise(n, seed=999)
    nz = highpass(nz, 4000, SR, order=2)
    x = nz * perc_env(n, SR, attack=0.001, decay=0.30, curve=3)
    return normalize(x, 0.7), 61-nv_home, name
