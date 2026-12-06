import wave, numpy as np, struct

def read_wav(path):
    w = wave.open(path, 'rb')
    n = w.getnframes(); ch = w.getnchannels(); sw = w.getsampwidth(); fr = w.getframerate()
    data = w.readframes(n); w.close()
    if sw == 2:
        a = np.frombuffer(data, dtype='<i2').astype(np.float64) / 32768.0
    elif sw == 4:
        a = np.frombuffer(data, dtype='<i4').astype(np.float64) / 2147483648.0
    else:
        raise ValueError('sample width %d' % sw)
    if ch == 2:
        a = a.reshape(-1, 2)
    return a, fr, ch

def write_wav(path, x, rate, bits=16):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    peak = np.max(np.abs(x)) or 1.0
    if peak > 0.999:
        x = x * (0.999 / peak)
    if bits == 16:
        d = (np.clip(x, -1, 1) * 32767).astype('<i2')
    else:
        d = (np.clip(x, -1, 1) * 2147483647).astype('<i4')
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(bits//8); w.setframerate(rate)
    w.writeframes(d.tobytes()); w.close()

def spec_freq(a, fs, start=0, dur=0.2, pad=4):
    seg = a[start:start+int(fs*dur)]
    if seg.ndim == 2: seg = seg.mean(axis=1)
    win = np.hanning(len(seg))
    sp = np.fft.rfft(seg*win)
    mag = np.abs(sp)
    freqs = np.fft.rfftfreq(len(seg), 1/fs)
    k = int(np.argmax(mag[1:]))+1
    # parabolic interpolation
    if 1 <= k < len(mag)-1:
        alpha, beta, gamma = mag[k-1], mag[k], mag[k+1]
        denom = (alpha - 2*beta + gamma)
        delta = 0.5*(alpha-gamma)/denom if denom != 0 else 0
    else:
        delta = 0
    return freqs[k] + delta*(freqs[1]-freqs[0]), mag

def onsets(a, fs, thresh=0.05):
    if a.ndim == 2: a = a.mean(axis=1)
    env = np.abs(a)
    k = max(1, int(fs*0.002))
    sm = np.convolve(env, np.ones(k)/k, mode='same')
    d = np.diff(sm)
    idx = []
    i = 1
    while i < len(d)-1:
        if d[i] > thresh and d[i] >= d[i-1] and d[i] >= d[i+1] and sm[i] > thresh:
            idx.append(i)
            i = int(fs*0.02)
        else:
            i += 1
    return np.array(idx)/fs, sm
