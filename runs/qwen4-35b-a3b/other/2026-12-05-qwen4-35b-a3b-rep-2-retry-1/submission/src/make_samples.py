"""Generate every instrument sample for the keygen tune."""
import sys, os, json, math
sys.path.insert(0, '/workspace/src')
import numpy as np
from synth import (RATE, NOTE_NAMES, ni, nm, shift, hz, rate_of, choose_offset, norm,
                   write_wav, soft, fft_shape, lp, hp, bp, peak_at, noise, adsr,
                   decay_env, harm_sum, best_loop)

OUT = '/workspace/wav'
os.makedirs(OUT, exist_ok=True)
manifest = []

FLAG_16 = 0x10
FLAG_LOOP = 0x03


def register(idx, name, path, n, loop_start=0, loop_len=0, volume=64, pan=128,
             fc=0.0, off=0, bw=0, note='C-4', extra=None):
    ent = dict(inst=idx, name=name, wav=os.path.basename(path), samples=n,
               loop_start=loop_start, loop_length=loop_len, volume=volume, pan=pan,
               fc=round(fc, 4), off=off, bw=round(bw, 1), trig=note)
    if extra:
        ent.update(extra)
    manifest.append(ent)
    print('  inst %2d %-8s %7d samp %6.2fs loop=%d/%d fc=%.2f off=%+d bw=%.0f'
          % (idx, name, n, n/RATE, loop_start, loop_len, fc, off, bw))


def periodic(L, m, partials):
    """exactly periodic signal of L samples; partials = [(bin_mult, amp, phase), ...]"""
    spec = np.zeros(L//2 + 1, dtype=np.complex128)
    for kmult, amp, ph in partials:
        b = int(round(kmult*m))
        if b <= 0 or b > L//2:
            continue
        spec[b] = amp * np.exp(1j*ph)
    x = np.fft.irfft(spec, n=L)
    return x * (2.0/L)


def make_sustained(idx, name, sounding, spec_fn, seed, dur_hdr=0.16, attack=0.008,
                   decay_t=0.09, sustain=0.92, vol=64, total_sec=8.8, drift=0.18, note='C-4'):
    """Long sustained one-shot sample (no looping: avoids wrap artifacts).
    Envelope: fast attack -> decay to sustain -> very slow drift -> short end fade."""
    off, bw, wr = choose_offset(sounding)
    fc = 261.6256 * 2.0 ** (-off/12.0)
    L, m, err = best_loop(fc, 1.5, 3.4)
    nh = int(min(220, bw/fc))
    rng = np.random.default_rng(seed)
    partials = []
    for k in range(1, nh+1):
        a = spec_fn(k, fc, bw)
        if a <= 0:
            continue
        partials.append((k, a, float(rng.uniform(0, 2*math.pi))))
    period = periodic(L, m, partials)
    period = norm(period, 0.95)
    n = int(total_sec*RATE)
    x = np.tile(period, int(math.ceil(n/L)))[:n]
    t = np.arange(n)/RATE
    e = np.ones(n)
    na = max(2, int(attack*RATE)); nd = max(2, int(decay_t*RATE))
    e[:na] = np.linspace(0, 1, na)**1.3
    if na+nd < n:
        e[na:na+nd] = np.linspace(1, sustain, nd)
    # slow drift so long notes do not sit statically
    e *= (1.0 - drift*np.clip((t - na - nd)/max(n - na - nd, 1), 0, 1))
    nf = int(0.09*RATE)
    e[-nf:] *= np.linspace(1, 0, nf)**1.2
    x *= e
    crest = float(np.max(np.abs(x))/max(np.sqrt((x**2).mean()), 1e-9))
    if crest > 4.0:
        x = soft(x, 1.4)
    p = os.path.join(OUT, name.lower()+'.wav')
    write_wav(p, x)
    register(idx, name, p, n, 0, 0, volume=vol, fc=fc, off=off, bw=bw,
             extra=dict(nh=nh, crest=round(crest, 2), total_sec=round(n/RATE, 3),
                        written=[nm(w) for w in wr], kind='sustained'))
    return dict(off=off, bw=bw, fc=fc, written=[nm(w) for w in wr], notes=wr, nh=nh)


# ------------------------------------------------------------------ drums
def drum_kick():
    n = int(0.42*RATE); t = np.arange(n)/RATE
    f = 44.0 + 135.0*np.exp(-t/0.030)
    ph = 2*np.pi*np.cumsum(f)/RATE
    body = np.sin(ph) + 0.35*np.sin(2*ph) + 0.12*np.sin(3*ph)
    env = np.exp(-t/0.115)
    click = noise(n, 11)*np.exp(-t/0.004)
    click = fft_shape(click, hp(1800, 3))
    x = body*env*1.0 + click*0.5
    x = soft(x, 1.7)
    x[:int(0.0012*RATE)] *= np.linspace(0, 1, int(0.0012*RATE))
    p = os.path.join(OUT, 'kick.wav'); write_wav(p, norm(x, 0.97))
    register(1, 'KICK', p, n, volume=64, note='C-4')


def drum_snare():
    n = int(0.38*RATE); t = np.arange(n)/RATE
    nz = fft_shape(noise(n, 21), bp(900, 9500, 2))*np.exp(-t/0.085)
    body = (np.sin(2*np.pi*196*t) + 0.6*np.sin(2*np.pi*327*t) + 0.3*np.sin(2*np.pi*523*t))
    body *= np.exp(-t/0.045)
    x = nz*1.1 + body*0.55
    x = soft(x, 1.4)
    p = os.path.join(OUT, 'snare.wav'); write_wav(p, norm(x, 0.95))
    register(2, 'SNARE', p, n, volume=60, note='C-4')


def drum_clap():
    n = int(0.34*RATE); t = np.arange(n)/RATE
    x = np.zeros(n)
    for i, st in enumerate([0.0, 0.009, 0.017, 0.026, 0.036]):
        s = int(st*RATE); ln = int(0.008*RATE)
        seg = noise(ln, 30+i)*np.hanning(ln)
        seg = fft_shape(seg, peak_at(1500, 1.6))
        x[s:s+ln] += seg*(0.9 - 0.1*i)
    tail = fft_shape(noise(n, 41), bp(700, 5200, 2))*np.exp(-np.maximum(t-0.03, 0)/0.075)
    x += tail*0.55
    x[:int(0.036*RATE)] *= 0.0
    p = os.path.join(OUT, 'clap.wav'); write_wav(p, norm(x, 0.93))
    register(3, 'CLAP', p, n, volume=52, note='C-4')


def _hat(n, seed, tau, bright):
    t = np.arange(n)/RATE
    nz = fft_shape(noise(n, seed), hp(bright, 3))
    ring = np.zeros(n)
    for f, a in [(6173, 0.5), (8211, 0.4), (10430, 0.3), (12890, 0.2)]:
        ring += a*np.sin(2*np.pi*f*t + seed)*np.exp(-t/(tau*0.6))
    x = nz*np.exp(-t/tau) + ring*0.25*np.exp(-t/(tau*1.4))
    return x


def drum_hatc():
    n = int(0.11*RATE)
    x = _hat(n, 51, 0.022, 7000)
    p = os.path.join(OUT, 'hatc.wav'); write_wav(p, norm(x, 0.9))
    register(4, 'HATC', p, n, volume=40, note='C-4')


def drum_hato():
    n = int(0.55*RATE)
    x = _hat(n, 61, 0.16, 6500)
    p = os.path.join(OUT, 'hato.wav'); write_wav(p, norm(x, 0.9))
    register(5, 'HATO', p, n, volume=40, note='C-4')


def drum_crash():
    n = int(2.6*RATE); t = np.arange(n)/RATE
    nz = fft_shape(noise(n, 71), hp(2600, 2))
    shim = np.zeros(n)
    for f, a in [(3170, .3), (4310, .25), (5730, .2), (7420, .15), (9110, .1)]:
        shim += a*np.sin(2*np.pi*f*t)*(0.6+0.4*np.sin(2*np.pi*(3+f/2000)*t))
    x = nz*np.exp(-t/0.62) + shim*0.10*np.exp(-t/0.9)
    x[:int(0.004*RATE)] *= np.linspace(0, 1, int(0.004*RATE))
    p = os.path.join(OUT, 'crash.wav'); write_wav(p, norm(x, 0.9))
    register(6, 'CRASH', p, n, volume=48, note='C-4')


# ------------------------------------------------------------------ melodic
def spec_saw(k, fc, bw, pw=0.85, tilt_hz=None):
    a = 1.0/k**pw
    if tilt_hz:
        a *= 1.0/math.sqrt(1.0+(k*fc/tilt_hz)**4)
    # gentle rolloff approaching the alias-free bandwidth limit
    a *= 1.0/math.sqrt(1.0+(k*fc/(0.78*bw))**6)
    return a


def spec_pulse(duty):
    def f(k, fc, bw):
        a = abs(math.sin(math.pi*k*duty))/(k*math.pi)*2.2
        a *= 1.0/math.sqrt(1.0+(k*fc/(bw*0.8))**4)
        return a
    return f


def make_pluckbass():
    sounding = ['F#1', 'G#1', 'A-1', 'B-1', 'C#2', 'D-2', 'E-2', 'F#2', 'F#3']
    off, bw, wr = choose_offset(sounding)
    fc = 261.6256*2.0**(-off/12.0)
    nh = int(min(120, bw/fc))
    n = int(0.55*RATE); t = np.arange(n)/RATE
    rng = np.random.default_rng(101)
    x = np.zeros(n)
    for k in range(1, nh+1):
        f = fc*k
        if f > RATE*0.45: break
        a = (1.0/k**0.95)*(1.25 if k % 2 else 1.0)
        tau = 0.20/(1.0 + 0.09*k)
        x += a*np.sin(2*np.pi*f*t + rng.uniform(0, 2*math.pi))*np.exp(-t/tau)
    x *= np.exp(-t/0.30)
    na = max(2, int(0.004*RATE)); x[:na] *= np.linspace(0, 1, na)
    ck = fft_shape(noise(n, 111), hp(2500, 2))*np.exp(-t/0.004)
    x = soft(x + ck*0.25, 2.0)
    p = os.path.join(OUT, 'bassp.wav'); write_wav(p, norm(x, 0.95))
    register(7, 'BASSP', p, n, volume=64, fc=fc, off=off, bw=bw,
             extra=dict(written=[nm(w) for w in wr], kind='oneshot'))
    return off, [nm(w) for w in wr]


def make_sub():
    sounding = ['F#1', 'F#2', 'F#3']
    info = make_sustained(8, 'SUBS', sounding, lambda k, fc, bw: spec_saw(k, fc, bw, 1.15, bw*0.5),
                          seed=202, attack=0.012, decay_t=0.07, sustain=0.95, vol=60,
                          total_sec=10.0, drift=0.25)
    return info


def make_lead():
    sounding = ['F#4', 'G#4', 'A-4', 'B-4', 'C#5', 'D-5', 'E-5', 'F#5', 'G#5', 'A-5', 'B-5']
    info = make_sustained(9, 'LEAD', sounding, lambda k, fc, bw: spec_saw(k, fc, bw, 0.72, bw*0.62),
                          seed=303, attack=0.006, decay_t=0.10, sustain=0.88, vol=56,
                          total_sec=14.0, drift=0.14)
    info2 = make_sustained(10, 'LEAD2', sounding, lambda k, fc, bw: spec_saw(k, fc, bw, 0.95, bw*0.45),
                           seed=404, attack=0.008, decay_t=0.13, sustain=0.85, vol=44,
                           total_sec=14.0, drift=0.14)
    return info, info2


def make_arp():
    sounding = ['F#4', 'A-4', 'C#5', 'E-5', 'F#5', 'A-5']
    off, bw, wr = choose_offset(sounding)
    fc = 261.6256*2.0**(-off/12.0)
    nh = int(min(120, bw/fc))
    n = int(0.60*RATE); t = np.arange(n)/RATE
    x = np.zeros(n)
    for k in range(1, nh+1):
        f = fc*k
        if f > RATE*0.45: break
        a = spec_pulse(0.32)(k, fc, bw)
        x += a*np.sin(2*np.pi*f*t)*np.exp(-t/(0.16/(1+0.05*k)))
    x *= np.exp(-t/0.22)
    na = max(2, int(0.003*RATE)); x[:na] *= np.linspace(0, 1, na)
    p = os.path.join(OUT, 'arp.wav'); write_wav(p, norm(x, 0.93))
    register(11, 'ARP', p, n, volume=52, fc=fc, off=off, bw=bw,
             extra=dict(written=[nm(w) for w in wr], kind='oneshot'))
    return off, [nm(w) for w in wr]


def make_stab():
    sounding = ['F#3', 'A-3', 'C#4', 'E-4', 'F#4', 'A-4', 'C#5', 'E-5']
    off, bw, wr = choose_offset(sounding)
    fc = 261.6256*2.0**(-off/12.0)
    nh = int(min(120, bw/fc))
    n = int(0.70*RATE); t = np.arange(n)/RATE
    rng = np.random.default_rng(505)
    x = np.zeros(n)
    for k in range(1, nh+1):
        f = fc*k
        if f > RATE*0.45: break
        a = 1.0/k**0.9
        tau = 0.30/(1+0.10*k)
        x += a*np.sin(2*np.pi*f*t + rng.uniform(0, 2*math.pi))*np.exp(-t/tau)
    x *= np.exp(-t/0.34)
    na = max(2, int(0.004*RATE)); x[:na] *= np.linspace(0, 1, na)
    p = os.path.join(OUT, 'stab.wav'); write_wav(p, norm(x, 0.93))
    register(12, 'STAB', p, n, volume=52, fc=fc, off=off, bw=bw,
             extra=dict(written=[nm(w) for w in wr], kind='oneshot'))
    return off, [nm(w) for w in wr]


def make_pluck():
    sounding = ['F#4', 'A-4', 'C#5', 'E-5', 'F#5', 'A-5', 'C#6']
    off, bw, wr = choose_offset(sounding)
    fc = 261.6256*2.0**(-off/12.0)
    n = int(1.6*RATE); t = np.arange(n)/RATE
    ratios = [1.0, 2.0, 2.98, 4.03, 5.42, 6.79, 8.3]
    amps = [1.0, 0.62, 0.42, 0.28, 0.18, 0.11, 0.07]
    taus = [1.10, 0.75, 0.55, 0.42, 0.30, 0.22, 0.16]
    x = np.zeros(n)
    for r, a, tau in zip(ratios, amps, taus):
        f = fc*r
        if f > RATE*0.45: break
        x += a*np.sin(2*np.pi*f*t + 0.3*r)*np.exp(-t/tau)
    hammer = fft_shape(noise(n, 606), bp(1200, 7000, 2))*np.exp(-t/0.006)
    x = x + hammer*0.35
    na = max(2, int(0.002*RATE)); x[:na] *= np.linspace(0, 1, na)
    p = os.path.join(OUT, 'pluck.wav'); write_wav(p, norm(x, 0.92))
    register(13, 'PLUCK', p, n, volume=52, fc=fc, off=off, bw=bw,
             extra=dict(written=[nm(w) for w in wr], kind='oneshot'))
    return off, [nm(w) for w in wr]


def make_pad():
    sounding = ['F#2', 'A-2', 'C#3', 'E-3', 'F#3', 'A-3', 'C#4', 'E-4']
    info = make_sustained(14, 'PAD', sounding, lambda k, fc, bw: spec_saw(k, fc, bw, 1.45, bw*0.35),
                          seed=707, attack=0.25, decay_t=0.35, sustain=0.9, vol=44,
                          total_sec=12.0, drift=0.30)
    return info


# ------------------------------------------------------------------ fx
def make_riser():
    n = int(2.6*RATE); t = np.arange(n)/RATE
    x = np.zeros(n)
    bands = [(180, 700, 0.0, 1.0), (500, 1600, 0.25, 0.9), (1300, 3200, 0.5, 0.8),
             (2800, 6500, 0.8, 0.7), (5500, 11000, 1.1, 0.6)]
    for i, (lo, hi, st, g) in enumerate(bands):
        seg = fft_shape(noise(n, 800+i), bp(lo, hi, 2))
        e = np.clip((t-st)/1.3, 0, 1)**1.6
        x += seg*e*g
    f = 110.0*2**(t/2.4*3.0)
    x += 0.18*np.sin(2*np.pi*np.cumsum(f)/RATE)*np.clip(t/2.2, 0, 1)**2
    x *= np.clip(t/0.05, 0, 1)
    x[-int(0.02*RATE):] *= np.linspace(1, 0, int(0.02*RATE))
    p = os.path.join(OUT, 'riser.wav'); write_wav(p, norm(x, 0.9))
    register(15, 'RISER', p, n, volume=48, note='C-5', extra=dict(kind='fx'))


def make_impact():
    n = int(1.9*RATE); t = np.arange(n)/RATE
    f = 32.0 + 70.0*np.exp(-t/0.09)
    body = np.sin(2*np.pi*np.cumsum(f)/RATE)*np.exp(-t/0.55)
    nz = fft_shape(noise(n, 900), lp(2200, 3))*np.exp(-t/0.16)
    x = soft(body*1.1 + nz*0.7, 1.6)
    x[:int(0.002*RATE)] *= np.linspace(0, 1, int(0.002*RATE))
    p = os.path.join(OUT, 'impact.wav'); write_wav(p, norm(x, 0.95))
    register(16, 'IMPACT', p, n, volume=60, note='C-4', extra=dict(kind='fx'))


def make_zap():
    n = int(0.14*RATE); t = np.arange(n)/RATE
    f = 1900.0*np.exp(-t/0.045)+140.0
    ph = 2*np.pi*np.cumsum(f)/RATE
    x = np.sign(np.sin(ph))*0.6 + 0.4*np.sin(ph)
    x += fft_shape(noise(n, 950), hp(3000, 2))*0.3
    x *= np.exp(-t/0.05)
    p = os.path.join(OUT, 'zap.wav'); write_wav(p, norm(x, 0.9))
    register(17, 'ZAP', p, n, volume=48, note='C-5', extra=dict(kind='fx'))


if __name__ == '__main__':
    print('drums...')
    drum_kick(); drum_snare(); drum_clap(); drum_hatc(); drum_hato(); drum_crash()
    print('bass...')
    boff, bwr = make_pluckbass(); make_sub()
    print('leads...')
    li, li2 = make_lead()
    print('arp/stab/pluck/pad...')
    aoff, awr = make_arp(); soff, swr = make_stab(); poff, pwr = make_pluck(); make_pad()
    print('fx...')
    make_riser(); make_impact(); make_zap()
    with open('/workspace/wav/manifest.json', 'w') as f:
        json.dump(manifest, f, indent=1)
    print('done', len(manifest), 'instruments')
