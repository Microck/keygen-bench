import numpy as np
from pathlib import Path

SR = 44100

def t_axis(n):
    return np.arange(n, dtype=np.float64) / SR

def apply_fade(x, fade_in=0.002, fade_out=0.01):
    x = np.array(x, dtype=np.float64)
    n = len(x)
    ni = min(int(fade_in * SR), n // 2)
    no = min(int(fade_out * SR), n // 2)
    if ni > 0:
        x[:ni] *= 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, ni))
    if no > 0:
        x[-no:] *= 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, no))
    return x

def normalize(x, peak=0.9):
    x = np.array(x, dtype=np.float64)
    m = np.max(np.abs(x))
    if m > 0:
        x = x * (peak / m)
    return x

def to_int16(x):
    return np.clip(np.round(x * 32767.0), -32768, 32767).astype('<i2')

def write_wav(path, x, sr=SR):
    import wave
    x = np.asarray(x)
    if x.ndim > 1:
        ch = x.shape[1]
        data = x.astype('<i2').tobytes()
    else:
        ch = 1
        data = to_int16(x).tobytes()
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)

def fft_filter(x, kind, fc, order=4, fc2=None):
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    f = np.maximum(f, 1e-9)
    if kind == 'lowpass':
        H = 1.0 / np.sqrt(1.0 + (f / fc) ** (2 * order))
    elif kind == 'highpass':
        H = 1.0 / np.sqrt(1.0 + (fc / f) ** (2 * order))
    elif kind == 'bandpass':
        lo, hi = fc, fc2
        H = 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order)) / np.sqrt(1.0 + (f / hi) ** (2 * order))
    else:
        raise ValueError(kind)
    return np.fft.irfft(X * H, n)

def additive_saw(f, n, max_h=80, rolloff=None, phase=0.0):
    tt = t_axis(n)
    out = np.zeros(n)
    kmax = int(min(max_h, (0.45 * SR) / max(f, 1e-9)))
    for k in range(1, kmax + 1):
        amp = 1.0 / k
        if rolloff is not None:
            amp *= np.exp(-k * f / rolloff)
        out += amp * np.sin(2 * np.pi * k * f * tt + phase * k)
    return out

def additive_pulse(f, n, width=0.25, max_h=80, rolloff=None, phase=0.0):
    tt = t_axis(n)
    out = np.zeros(n)
    kmax = int(min(max_h, (0.45 * SR) / max(f, 1e-9)))
    for k in range(1, kmax + 1):
        amp = (2.0 / (k * np.pi)) * np.sin(np.pi * k * width)
        if rolloff is not None:
            amp *= np.exp(-k * f / rolloff)
        out += amp * np.cos(2 * np.pi * k * f * tt + phase * k)
    return out

def additive_triangle(f, n, max_h=40, phase=0.0):
    tt = t_axis(n)
    out = np.zeros(n)
    kmax = int(min(max_h, (0.45 * SR) / max(f, 1e-9)))
    for k in range(1, kmax + 1, 2):
        sign = 1 if ((k // 2) % 2 == 0) else -1
        out += sign * (1.0 / (k * k)) * np.sin(2 * np.pi * k * f * tt + phase * k)
    return out

def midi_hz(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)

def make_chord_sample(notes_midi, dur=0.32, decay=0.07, bright=3200.0, peak=0.85, seed=0):
    n = int(dur * SR)
    tt = t_axis(n)
    rng = np.random.default_rng(seed)
    out = np.zeros(n)
    for i, m in enumerate(notes_midi):
        f = midi_hz(m)
        # two detuned saws plus a pulse for each note
        s1 = additive_saw(f * 0.9985, n, max_h=40, rolloff=bright, phase=rng.uniform(0, 2*np.pi))
        s2 = additive_saw(f * 1.0015, n, max_h=40, rolloff=bright, phase=rng.uniform(0, 2*np.pi))
        p = additive_pulse(f, n, width=0.35, max_h=30, rolloff=bright*0.8, phase=rng.uniform(0, 2*np.pi))
        out += 0.45 * s1 + 0.45 * s2 + 0.35 * p
    env = (1.0 - np.exp(-tt / 0.004)) * np.exp(-tt / decay)
    out *= env
    out = apply_fade(out, 0.001, 0.02)
    return normalize(out, peak)

def main():
    outdir = Path(__file__).resolve().parent / 'samples'
    outdir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(12345)

    # ---------------- Kick ----------------
    n = int(0.42 * SR)
    tt = t_axis(n)
    f = 55.0 + (190.0 - 55.0) * np.exp(-tt / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-tt / 0.11)
    body += 0.25 * np.sin(2 * ph) * np.exp(-tt / 0.045)
    click = rng.standard_normal(n) * np.exp(-tt / 0.004)
    click = fft_filter(click, 'highpass', 1500, 2)
    click += 0.6 * np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt / 0.002)
    kick = np.tanh((body + 0.28 * click) * 1.4)
    kick = apply_fade(kick, 0.001, 0.02)
    write_wav(outdir / 'kick.wav', normalize(kick, 0.95))

    # ---------------- Snare ----------------
    n = int(0.30 * SR)
    tt = t_axis(n)
    noise = rng.standard_normal(n)
    nz = fft_filter(noise, 'bandpass', 1200, order=3, fc2=7000)
    nz_env = (1 - np.exp(-tt / 0.001)) * np.exp(-tt / 0.085)
    # clap-like bursts
    clap_env = np.zeros(n)
    for d in [0.0, 0.010, 0.021]:
        m = tt >= d
        clap_env[m] += np.exp(-(tt[m] - d) / 0.012)
    clap = fft_filter(rng.standard_normal(n), 'bandpass', 900, order=3, fc2=4500) * clap_env
    body = 0.65 * np.sin(2 * np.pi * 180 * tt) * np.exp(-tt / 0.05)
    body += 0.35 * np.sin(2 * np.pi * 320 * tt) * np.exp(-tt / 0.03)
    snare = np.tanh((0.55 * body + 0.75 * nz * nz_env + 0.55 * clap) * 1.2)
    snare = apply_fade(snare, 0.001, 0.015)
    write_wav(outdir / 'snare.wav', normalize(snare, 0.85))

    # ---------------- Clap (pure) ----------------
    n = int(0.32 * SR)
    tt = t_axis(n)
    clap_env = np.zeros(n)
    for d, a in [(0.0, 0.8), (0.008, 0.9), (0.018, 1.0), (0.028, 0.7)]:
        m = tt >= d
        clap_env[m] += a * np.exp(-(tt[m] - d) / 0.010)
    tail_env = np.exp(-tt / 0.11)
    clap = fft_filter(rng.standard_normal(n), 'bandpass', 900, order=3, fc2=4200) * (0.8 * clap_env + 0.55 * tail_env)
    clap += 0.25 * np.sin(2 * np.pi * 220 * tt) * np.exp(-tt / 0.03)
    clap = np.tanh(clap * 1.1)
    clap = apply_fade(clap, 0.001, 0.02)
    write_wav(outdir / 'clap.wav', normalize(clap, 0.82))

    # ---------------- Closed hat ----------------
    n = int(0.09 * SR)
    tt = t_axis(n)
    hp = fft_filter(rng.standard_normal(n), 'highpass', 7000, 3)
    metal = np.zeros(n)
    for i, fm in enumerate([8300, 9700, 11200, 12800, 14500]):
        metal += np.sin(2 * np.pi * fm * tt + i * 1.7) * np.exp(-tt / (0.018 + 0.004 * i))
    metal /= 5
    env = (1 - np.exp(-tt / 0.0005)) * np.exp(-tt / 0.018)
    hat = hp * env + 0.45 * metal
    hat = apply_fade(hat, 0.0005, 0.005)
    write_wav(outdir / 'hat.wav', normalize(hat, 0.75))

    # ---------------- Open hat ----------------
    n = int(0.38 * SR)
    tt = t_axis(n)
    hp = fft_filter(rng.standard_normal(n), 'highpass', 5500, 3)
    metal = np.zeros(n)
    for i, fm in enumerate([5200, 6700, 8100, 9400, 11100, 13200]):
        metal += np.sin(2 * np.pi * fm * tt + i * 0.9) * np.exp(-tt / (0.10 + 0.01 * i))
    metal /= 6
    env = (1 - np.exp(-tt / 0.0008)) * np.exp(-tt / 0.12)
    oh = hp * env + 0.4 * metal
    oh = apply_fade(oh, 0.0008, 0.02)
    write_wav(outdir / 'openhat.wav', normalize(oh, 0.75))

    # ---------------- Crash ----------------
    n = int(1.8 * SR)
    tt = t_axis(n)
    hp = fft_filter(rng.standard_normal(n), 'highpass', 3200, 2)
    metal = np.zeros(n)
    for i, fm in enumerate([2900, 3700, 4600, 5700, 6800, 7900, 9100, 10400, 11900]):
        metal += np.sin(2 * np.pi * fm * tt + rng.uniform(0, 6.28)) * np.exp(-tt / (0.45 + 0.04 * i))
    metal /= 9
    env = (1 - np.exp(-tt / 0.001)) * np.exp(-tt / 0.42)
    crash = hp * env + 0.5 * metal
    crash = apply_fade(crash, 0.001, 0.05)
    write_wav(outdir / 'crash.wav', normalize(crash, 0.8))
    # reverse crash
    rc = crash[::-1].copy()
    rc = apply_fade(rc, 0.01, 0.002)
    write_wav(outdir / 'revcrash.wav', normalize(rc, 0.8))

    # ---------------- Shaker / tambourine ----------------
    n = int(0.13 * SR)
    tt = t_axis(n)
    sh = fft_filter(rng.standard_normal(n), 'bandpass', 5500, order=3, fc2=12000)
    env = (1 - np.exp(-tt / 0.006)) * np.exp(-tt / 0.035)
    sh *= env
    sh += 0.25 * fft_filter(rng.standard_normal(n), 'highpass', 9000, 2) * np.exp(-tt / 0.05)
    sh = apply_fade(sh, 0.001, 0.01)
    write_wav(outdir / 'shaker.wav', normalize(sh, 0.65))

    # ---------------- Bass (root A2 = 110 Hz) ----------------
    root_midi = 45
    f0 = midi_hz(root_midi)  # 110 Hz
    dur = 0.80
    n = int(dur * SR)
    tt = t_axis(n)
    saw1 = additive_saw(f0, n, max_h=60, rolloff=900.0)
    saw2 = additive_saw(f0 * 1.006, n, max_h=60, rolloff=900.0, phase=1.3)
    pulse = additive_pulse(f0, n, width=0.30, max_h=50, rolloff=1100.0)
    sub = np.sin(2 * np.pi * f0 * tt)
    sub2 = np.sin(2 * np.pi * 0.5 * f0 * tt) * 0.35
    bass = 0.55 * saw1 + 0.35 * saw2 + 0.45 * pulse + 0.55 * sub + sub2
    # amplitude: quick attack, short sustain, then decay
    env = (1 - np.exp(-tt / 0.003))
    env *= np.where(tt < 0.22, 1.0, np.exp(-(tt - 0.22) / 0.20))
    bass *= env
    bass = np.tanh(bass * 1.25)
    bass = apply_fade(bass, 0.001, 0.04)
    write_wav(outdir / 'bass.wav', normalize(bass, 0.9))

    # ---------------- Arp pluck (root A5 = 880 Hz) ----------------
    root_midi = 81
    f0 = midi_hz(root_midi)  # 880 Hz
    dur = 0.20
    n = int(dur * SR)
    tt = t_axis(n)
    w = additive_pulse(f0, n, width=0.25, max_h=14, rolloff=6500.0)
    w += 0.45 * additive_saw(f0, n, max_h=12, rolloff=6000.0, phase=0.7)
    w += 0.30 * np.sin(2 * np.pi * 2 * f0 * tt)
    w += 0.20 * additive_pulse(f0 * 1.004, n, width=0.4, max_h=10, rolloff=6000.0, phase=1.1)
    env = (1 - np.exp(-tt / 0.001)) * np.exp(-tt / 0.052)
    arp = np.tanh(w * env * 0.9)
    arp = apply_fade(arp, 0.0005, 0.015)
    write_wav(outdir / 'arp.wav', normalize(arp, 0.85))

    # ---------------- Lead (root A5 = 880 Hz, looped) ----------------
    root_midi = 81
    # choose frequencies that complete integer cycles in 22050-sample loop
    loop_len = 22050
    f1 = 880.0  # 440 cycles
    f2 = 882.0  # 441 cycles (detuned)
    f3 = 440.0  # 220 cycles (sub octave)
    attack = 700
    n = attack + loop_len
    tt = t_axis(n)
    w = additive_pulse(f1, n, width=0.25, max_h=24, rolloff=5200.0, phase=0.0)
    w += 0.55 * additive_saw(f2, n, max_h=20, rolloff=4800.0, phase=0.6)
    w += 0.30 * additive_pulse(f1, n, width=0.5, max_h=16, rolloff=4200.0, phase=1.4)
    w += 0.20 * np.sin(2 * np.pi * f3 * tt)
    # slight wave shaping
    w = np.tanh(w * 0.55)
    env = np.ones(n)
    env[:attack] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, attack))
    w *= env
    w = apply_fade(w, 0.0005, 0.0)
    write_wav(outdir / 'lead.wav', normalize(w, 0.8))
    lead_loop_start = attack
    lead_loop_len = loop_len

    # ---------------- Pad (root A3 = 220 Hz, looped) ----------------
    root_midi = 57
    loop_len = 44100
    attack = 4000
    n = attack + loop_len
    tt = t_axis(n)
    w = np.zeros(n)
    # detuned saws at 219, 220, 221 Hz -> 219/220/221 cycles in 1 s
    for i, f in enumerate([219.0, 220.0, 221.0]):
        w += additive_saw(f, n, max_h=30, rolloff=1400.0, phase=i * 2.1)
    w += 0.35 * additive_triangle(220.0, n, max_h=15, phase=0.4)
    w = np.tanh(w * 0.35)
    env = np.ones(n)
    env[:attack] = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, attack))
    w *= env
    w = apply_fade(w, 0.0005, 0.0)
    write_wav(outdir / 'pad.wav', normalize(w, 0.75))
    pad_loop_start = attack
    pad_loop_len = loop_len

    # ---------------- Chord stabs ----------------
    chords = {
        'Am': [57, 60, 64],
        'F':  [53, 57, 60],
        'C':  [60, 64, 67],
        'G':  [55, 59, 62],
        'Dm': [50, 53, 57],
        'E':  [52, 56, 59],
    }
    for i, (name, notes) in enumerate(chords.items()):
        x = make_chord_sample(notes, dur=0.30, decay=0.065, bright=3400.0, peak=0.8, seed=100 + i)
        write_wav(outdir / f'stab_{name}.wav', x)

    # ---------------- Riser ----------------
    dur = 2.0
    n = int(dur * SR)
    tt = t_axis(n)
    # rising noise via mixing progressively higher bandpassed noises
    noise = rng.standard_normal(n)
    bands = [(300, 800), (600, 1600), (1200, 3200), (2400, 6400), (4800, 12000)]
    riser = np.zeros(n)
    for i, (lo, hi) in enumerate(bands):
        b = fft_filter(noise, 'bandpass', lo, order=3, fc2=hi)
        center = (i + 0.5) / len(bands)
        # triangular weight peaking at its time
        width = 0.45
        wgt = np.exp(-((tt / dur - center) ** 2) / (2 * width ** 2))
        riser += b * wgt
    # rising sine chirp
    f = 180.0 * (3000.0 / 180.0) ** (tt / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    riser += 0.25 * np.sin(ph)
    env = (tt / dur) ** 2.2
    riser *= env
    riser = apply_fade(riser, 0.01, 0.02)
    write_wav(outdir / 'riser.wav', normalize(riser, 0.75))

    # ---------------- Report ----------------
    for p in sorted(outdir.glob('*.wav')):
        import wave
        w = wave.open(str(p), 'rb')
        a = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64)
        print(f'{p.name:16s} frames={w.getnframes():6d} dur={w.getnframes()/SR:5.2f}s peak={np.abs(a).max():6.0f} rms={np.sqrt((a**2).mean()):7.1f}')

if __name__ == '__main__':
    main()
