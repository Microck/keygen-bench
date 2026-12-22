"""All sound material for the tune, synthesised from scratch with NumPy.
Looped sounds are periodic by construction (integer number of cycles per loop), so no crossfades needed."""
import numpy as np, pickle, os, sys
F0 = 8363.0/32            # what XM calls C-4 with a 32 sample cycle
def hz(m): return F0*2.0**((m-60)/12.0)
rng = np.random.default_rng(1977)
SR = 44100
PRE = 230                 # FT2 ramps every new voice in over ~5 ms: keep drum transients behind it

# ---------------------------------------------------------------- helpers
def lp(f, fc, q=0.707, poles=4):
    x = np.asarray(f, float)/fc
    h = 1/np.sqrt((1-x*x)**2+(x/q)**2)
    if poles == 4: h = h/np.sqrt((1-x*x)**2+(x/0.8)**2)
    return h
def fft_filter(x, fn, sr=SR):
    n = len(x); X = np.fft.rfft(x, 2*n); f = np.fft.rfftfreq(2*n, 1/sr)
    return np.fft.irfft(X*fn(f), 2*n)[:n]
def hp1(f, fc, o=2): x = (f/fc)**o; return x/np.sqrt(1+x*x)
def lp1(f, fc, o=2): x = (f/fc)**o; return 1/np.sqrt(1+x*x)
def norm(x, p=0.95): return x*(p/np.max(np.abs(x)))
def fade(x, n):
    x = x.copy(); n = min(n, len(x)); x[-n:] *= np.cos(np.linspace(0, np.pi/2, n))**2; return x
def reverb(x, dur, decay, sr=SR, lo=300, hi=7000, seed=5, pre=0.006):
    r = np.random.default_rng(seed); n = int(dur*sr); t = np.arange(n)/sr
    ir = r.standard_normal(n)*np.exp(-t/decay); ir = fft_filter(ir, lambda f: hp1(f, lo)*lp1(f, hi), sr)
    ir = np.concatenate([np.zeros(int(pre*sr)), ir]); ir /= np.sqrt(np.sum(ir**2))
    N = len(x)+len(ir); return np.fft.irfft(np.fft.rfft(x, N)*np.fft.rfft(ir, N), N)
def additive(phase, H, w, kind='saw', duty=None, hp=None):
    """sum_h w(h)/h sin(2 pi h phase); pulse = difference of two saws (duty may move)."""
    z = np.exp(2j*np.pi*phase); zh = np.ones_like(z); out = np.zeros(len(phase))
    for h in range(1, H+1):
        zh = zh*z
        a = w(h)
        if a is None: continue
        s = zh
        if kind == 'pulse': s = zh*(1-np.exp(-2j*np.pi*h*duty))
        if hp is not None: s = s*np.exp(1j*hp[h % len(hp)])
        out += a/h*s.imag
    return out

# ---------------------------------------------------------------- drums (44.1 kHz)
def kick():
    n = int(0.30*SR); t = np.arange(n)/SR
    f = 50+108*np.exp(-t/0.033)+560*np.exp(-t/0.0058)
    ph = 2*np.pi*np.cumsum(f)/SR
    env = np.exp(-(t/0.122)**1.5)
    b = np.sin(ph)*env
    nz = fft_filter(rng.standard_normal(n), lambda f: hp1(f, 2200)*lp1(f, 9000))
    c = nz/np.max(abs(nz))*np.exp(-t/0.0028)*0.42
    x = np.tanh(1.9*(b+0.10*np.sin(2*ph)*env*np.exp(-t/0.05)))/np.tanh(1.9)+c
    return np.concatenate([np.zeros(PRE), fade(norm(x), 900)])
def snare(clap=0.0, bright=1.0):
    n = int(0.42*SR); t = np.arange(n)/SR
    f1 = 188+70*np.exp(-t/0.012); f2 = 331+60*np.exp(-t/0.010)
    body = np.sin(2*np.pi*np.cumsum(f1)/SR)*np.exp(-t/0.062)+0.55*np.sin(2*np.pi*np.cumsum(f2)/SR)*np.exp(-t/0.045)
    nz = fft_filter(rng.standard_normal(n), lambda f: hp1(f, 1100, 1.5)*lp1(f, 9500*bright, 1.5)*(1+0.9*np.exp(-((f-4200)/1900)**2)))
    nz /= np.std(nz)
    ne = 0.62*np.exp(-t/0.022)+0.42*np.exp(-t/0.105)
    x = 0.80*body+0.36*nz*ne
    if clap:
        cz = fft_filter(rng.standard_normal(n), lambda f: hp1(f, 900, 2)*lp1(f, 5200, 1.5)); cz /= np.std(cz)
        ce = np.zeros(n)
        for d in (0.0, 0.0105, 0.021): 
            k = int(d*SR); ce[k:] += np.exp(-t[:n-k]/0.0042)
        k = int(0.031*SR); ce[k:] += 1.0*np.exp(-t[:n-k]/0.085)
        x = x+clap*0.34*cz*ce
    x = np.tanh(1.5*x/np.max(abs(x))*1.35)
    r = reverb(x, 0.22, 0.07, lo=500, hi=6500, seed=9)[:n]
    x = x+0.17*r/np.max(abs(r))
    return np.concatenate([np.zeros(PRE), fade(norm(x), 3500)])
def metal(n, seed, base=540.0):
    r = np.random.default_rng(seed); t = np.arange(n)/SR; x = np.zeros(n)
    for k in (1.0, 1.342, 1.2312, 1.6532, 1.9523, 2.1523):
        f = base*k
        for h in range(1, int(19000/f)+1, 2):
            x += np.sin(2*np.pi*f*h*t+r.uniform(0, 6.28))/h
    return x/np.std(x)
def hat(decay, dur, seed, base=560):
    n = int(dur*SR); t = np.arange(n)/SR
    r = np.random.default_rng(seed)
    x = 0.55*metal(n, seed, base)+0.75*r.standard_normal(n)
    x = fft_filter(x, lambda f: hp1(f, 7200, 3)*lp1(f, 13500, 2))
    x *= np.exp(-t/decay)*(1-np.exp(-t/0.0006))
    return np.concatenate([np.zeros(PRE), fade(norm(x), int(0.25*n))])
def shaker():
    n = int(0.10*SR); t = np.arange(n)/SR
    x = fft_filter(rng.standard_normal(n), lambda f: hp1(f, 4800, 3)*lp1(f, 10000, 2))
    x *= np.minimum(t/0.018, 1)**1.5*np.exp(-np.maximum(t-0.018, 0)/0.020)
    return fade(norm(x), 800)
def crash(seed):
    n = int(1.9*SR); t = np.arange(n)/SR; r = np.random.default_rng(seed)
    x = 0.9*r.standard_normal(n)
    for _ in range(70):
        f = np.exp(r.uniform(np.log(2300), np.log(13000))); x += 0.20*np.sin(2*np.pi*f*t+r.uniform(0, 6.28))*np.exp(-t/r.uniform(0.25, 1.0))
    x = fft_filter(x, lambda f: hp1(f, 3300, 2)*lp1(f, 11500, 1.5))
    x *= 0.55*np.exp(-t/0.10)+0.60*np.exp(-t/0.52)
    return np.concatenate([np.zeros(PRE), fade(norm(x), 14000)])
def tom():
    n = int(0.36*SR); t = np.arange(n)/SR
    f = 118+95*np.exp(-t/0.035); ph = 2*np.pi*np.cumsum(f)/SR
    nz = fft_filter(rng.standard_normal(n), lambda f: hp1(f, 700)*lp1(f, 5000)); nz /= np.max(abs(nz))
    x = np.sin(ph)*np.exp(-t/0.13)+0.25*np.sin(1.6*ph)*np.exp(-t/0.05)+0.35*nz*np.exp(-t/0.012)
    return np.concatenate([np.zeros(PRE), fade(norm(np.tanh(1.5*x)), 2500)])
def boom():
    n = int(1.5*SR); t = np.arange(n)/SR
    f = 36+60*np.exp(-t/0.06); x = np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/0.42)
    nz = fft_filter(rng.standard_normal(n), lambda f: hp1(f, 90)*lp1(f, 900, 1)); nz /= np.max(abs(nz))
    x = np.tanh(1.3*x)+0.40*nz*np.exp(-t/0.30)
    return np.concatenate([np.zeros(PRE), fade(norm(x), 9000)])
def sweep(dur, f_a, f_b, shape, seed, sr=32000, bw=0.55):
    """filter-bank noise sweep; shape(u) amplitude over 0..1"""
    n = int(dur*sr); u = np.arange(n)/n; r = np.random.default_rng(seed)
    N = r.standard_normal(n); X = np.fft.rfft(N); f = np.fft.rfftfreq(n, 1/sr); out = np.zeros(n)
    cs = np.exp(np.linspace(np.log(120), np.log(14500), 34)); lw = np.log(cs[1]/cs[0])
    fc = np.exp(np.log(f_a)+(np.log(f_b)-np.log(f_a))*u)
    for c in cs:
        g = np.maximum(0, 1-abs(np.log(np.maximum(f, 1)/c))/lw)
        b = np.fft.irfft(X*g, n)*np.sqrt(1.0/c)
        out += b*np.exp(-(np.log(fc/c)/bw)**2)
    return norm(out*shape(u), 0.95)

# ---------------------------------------------------------------- pitched material
def zone_cycle(m, target=60000):
    """samples per cycle (power of two) so that playback rate is >= target at midi note m"""
    k = int(np.ceil(np.log2(target/hz(m)))); return 2**max(5, min(11, k))
def rel_for(P): return int(round(12*(np.log2(P)-5)))

def pwm_lead(m_top, m_ref, secs=1.1, fc=9000, top=16500, rate=45000):
    P = zone_cycle(m_ref, rate); f = hz(m_ref)
    C = max(16, int(round(secs*f/16))*16); n = C*P; i = np.arange(n); ph = i/P; u = i/n
    H = max(3, int(top/hz(m_top)))
    w = lambda h: lp1(h*f, fc, 1.0)*(1.0 if h > 1 else 0.80)
    d1 = 0.36+0.16*np.sin(2*np.pi*(2*u)); d2 = 0.27+0.10*np.sin(2*np.pi*(3*u)+2.1)
    k = max(1, int(round(C*0.0032)))
    x = additive(ph, H, w, 'pulse', d1)
    x += 0.55*additive(ph*(C+k)/C+0.31, H, w, 'pulse', d2)
    x += 0.34*additive(ph*(C-k)/C+0.67, H, w, 'saw')
    return norm(x), P, C
def wide_lead(m_top, m_ref, offs, seed, secs=.36, fc=8200, top=16500):
    """side layer for the chorus lead: detuned pulse + saws, periodic over the loop"""
    r = np.random.default_rng(seed); P = zone_cycle(m_ref, 45000); f = hz(m_ref)
    C = int(round(secs*f)); n = C*P; i = np.arange(n); ph = i/P; u = i/n; H = max(3, int(top/hz(m_top)))
    w = lambda h: lp1(h*f, fc, 1.0); x = np.zeros(n)
    for j, (o, g) in enumerate(offs):
        q = ph*(C+o)/C+r.uniform()
        x += g*(additive(q, H, w, 'pulse', 0.30+0.13*np.sin(2*np.pi*(u+r.uniform()))) if j == 0 else additive(q, H, w, 'saw'))
    return norm(x), P, C
def static_pulse(m_top, m_ref, duty, fc=8500, top=15500, cycles=1):
    P = zone_cycle(m_ref, 62000); f = hz(m_ref); n = P*cycles; ph = np.arange(n)/P
    H = max(3, int(top/hz(m_top)))
    x = additive(ph, H, lambda h: lp1(h*f, fc, 1.0), 'pulse', duty)
    return norm(x), P
def swept_pulse(m_top, m_ref, d0, d1, tau=.05, att=.16, loopc=2, fc=9000, top=15500):
    """SID-like arp voice: duty cycle sweeps d0 -> d1 on every attack, then holds"""
    P = zone_cycle(m_ref, 48000); f = hz(m_ref); Ca = int(np.ceil(att*f)); n = (Ca+loopc)*P; ph = np.arange(n)/P; t = ph/f
    duty = d1+(d0-d1)*np.exp(-t/tau); duty[(Ca-1)*P:] = d1+(d0-d1)*np.exp(-(Ca-1)/f/tau)
    H = max(3, int(top/hz(m_top))); x = additive(ph, H, lambda h: lp1(h*f, fc, 1.0), 'pulse', duty)
    return norm(x), P, Ca*P, loopc*P
def sync_lead(m_top, m_ref, top=15000, att=.42, loopc=24, fc=7500):
    """hard-synced saw whose slave pitch falls after the attack; rendered 16x oversampled, then band limited"""
    P = zone_cycle(m_ref, 45000); f = hz(m_ref); Ca = int(np.ceil(att*f)); C = Ca+loopc; OS = 16; N = C*P*OS
    ph = np.arange(N)/(P*OS); fr = ph % 1.0; cyc = np.floor(ph); t = cyc/f          # ratio is constant inside a cycle
    ratio = 1.93+1.9*np.exp(-t/0.115); ratio[cyc >= Ca-1] = 1.93+1.9*np.exp(-(Ca-1)/f/0.115)
    x = (2*((fr*ratio) % 1.0)-1)*(1-0.25*fr)
    x += 0.80*np.where(fr < 0.36, 1.0, -0.5)
    X = np.fft.rfft(x); q = np.fft.rfftfreq(N, 1/(P*OS*f)); lim = min(top*hz(m_ref)/hz(m_top), 0.46*P*f)
    X *= lp1(q, 3200, 1.0)*lp1(q, 8500, 2)*(q < lim)*(q > f*0.5); x = np.fft.irfft(X, N)[::OS]
    x[Ca*P:] = np.tile(x[(C-2)*P:(C-1)*P], loopc)                                    # exact periodic tail
    return norm(x), P, Ca*P, loopc*P
def soft_lead(m_top, m_ref, secs=1.2):
    """hollow, flute-ish: triangle + slow chorus"""
    P = zone_cycle(m_ref, 50000); f = hz(m_ref); C = int(round(secs*f/16))*16; n = C*P; i = np.arange(n); ph = i/P; u = i/n
    x = np.zeros(n); H = int(12000/hz(m_top))
    for off, g, p0 in ((0, 1.0, 0.0), (2, 0.45, 0.37), (-3, 0.35, 0.71)):
        q = ph*(C+off)/C+p0
        for h in range(1, H+1):
            a = (1/h**1.6 if h % 2 else 0.24/h**1.3)
            x += g*a*np.sin(2*np.pi*h*q)*(1+0.10*np.sin(2*np.pi*(2*u)+h))
    return norm(x), P, C
def pluck(m_top, m_ref, fc0, fc1, tau, adec, dur, q=1.6, mix=(1.0, 0.7), top=15500, seed=3):
    """one-shot filtered saw+pulse pluck"""
    P = zone_cycle(m_ref, 50000); f = hz(m_ref); sr = P*f; n = int(dur*sr); t = np.arange(n)/sr; ph = np.arange(n)/P
    H = max(3, int(top/hz(m_top))); fc = fc1+(fc0-fc1)*np.exp(-t/tau)
    w = lambda h: lp(h*f, fc, q)
    x = mix[0]*additive(ph, H, w, 'saw')+mix[1]*additive(ph*1.0031+0.4, H, w, 'pulse', 0.28)
    x *= np.exp(-t/adec)*(1-np.exp(-t/0.0008))
    return fade(norm(x), int(0.2*n)), P
def bass(m_top, m_ref, fc0=3100, fc1=640, tau=0.095, q=1.9, loopc=32, env_s=0.42, drive=1.5, sub=0.36, P=512):
    f = hz(m_ref); sr = P*f; Ce = int(np.ceil(env_s*f)); n = (Ce+loopc)*P; i = np.arange(n); t = i/sr; ph = i/P
    H = int(6500/f); fc = fc1+(fc0-fc1)*np.exp(-t/tau); fc[Ce*P-P:] = fc1+(fc0-fc1)*np.exp(-(Ce-1)/f/tau)
    w = lambda h: lp(h*f, fc, q)
    ph = ph-0.7*f*0.009*np.exp(-t/0.009)                  # pitch snap on the attack; steady phase unchanged (kick stays in phase)
    # loop-periodic detune: one extra cycle over the loop, phase anchored to the loop start
    ph2 = ph+(i-Ce*P)/(loopc*P)
    x = additive(ph, H, w, 'saw')+0.60*additive(ph2+0.25, H, w, 'pulse', 0.42)
    x += sub*np.sin(2*np.pi*ph)
    x = np.tanh(drive*x/np.max(abs(x[P*4:])))*(1-np.exp(-t/0.0012))       # soft-start: no step at the onset
    return norm(x), P, Ce*P, loopc*P
def subbass(m_ref=40):
    P = 512; C = 4; ph = np.arange(P*C)/P
    x = np.sin(2*np.pi*ph)+0.16*np.sin(4*np.pi*ph)+0.10*np.sin(6*np.pi*ph)+0.035*np.sin(10*np.pi*ph)
    return norm(x), P
def supersaw(m_ref, seed, C=512, P=128, fc=1500, voices=(-3, -2, -1, 0, 1, 2, 3), gains=(.55, .7, .85, 1, .85, .7, .55)):
    r = np.random.default_rng(seed); n = C*P; f = hz(m_ref); X = np.zeros(n//2+1, complex)
    for v, g in zip(voices, gains):
        k = C+v
        for h in range(1, int(13000/f)+1):
            if h*k < n//2: X[h*k] += g/h*lp1(h*f, fc, 1.3)*np.exp(1j*r.uniform(0, 2*np.pi))
    return norm(np.fft.irfft(X, n)), P
def choir(m_ref, seed, C=480, P=128, vowel='ah'):
    r = np.random.default_rng(seed); n = C*P; i = np.arange(n); u = i/n; f = hz(m_ref); x = np.zeros(n)
    F = {'ah': ((700, 110, 1), (1120, 130, .55), (2550, 230, .20), (3400, 300, .13), (4600, 400, .05)),
         'oh': ((480, 90, 1), (860, 110, .42), (2450, 220, .09), (3300, 300, .06))}[vowel]
    fm = lambda q: sum(a/(1+((q-c)/b)**2) for c, b, a in F)
    dur = n/(P*f)
    for v in range(7):
        k = C+int(r.integers(-3, 4)); vr = int(round(dur*r.uniform(4.6, 6.0)))
        ph = u*k+0.0016*C/(2*np.pi*vr)*1.8*np.sin(2*np.pi*(vr*u)+r.uniform(0, 6.28))+r.uniform()
        hp = r.uniform(0, 2*np.pi, 97)
        sh = r.uniform(0.94, 1.07)
        x += additive(ph, int(9000/f), lambda h: fm(h*f*sh)*h**-0.15, 'saw', hp=hp)
    return norm(x), P
def bell(m_ref, dur=1.25, dec=0.42, P=None):
    P = P or zone_cycle(m_ref, 60000); f = hz(m_ref); sr = P*f; n = int(dur*sr); t = np.arange(n)/sr; ph = 2*np.pi*np.arange(n)/P
    I = 1.7*np.exp(-t/0.10)+0.25*np.exp(-t/0.5)
    x = np.sin(ph+I*np.sin(3.0*ph+0.3))*np.exp(-t/dec)
    x += 0.40*np.sin(2.0*ph*1.0012)*np.exp(-t/(dec*0.7))+0.22*np.sin(4.0*ph*0.9991)*np.exp(-t/(dec*0.35))
    x += 0.10*np.sin(7.02*ph)*np.exp(-t/0.05)
    x *= 1-np.exp(-t/0.0009)
    return fade(norm(x), int(0.25*n)), P
