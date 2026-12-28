#!/usr/bin/env python3
"""Generate an original keygen tune as an FT2-compatible XM module."""
import struct, math, numpy as np, os, sys

SR = 44100
# Calibrated: with relative_note=29, finetune=0, playback rate at note 49 = 44637 Hz.
# To make note 49 sound C-4 (261.6256 Hz), synthesize tonal samples with F0 below.
F0 = 261.6256 * (44100.0 / 44637.0)   # ~258.45 Hz

def n(name):
    """Convert note name like 'A-4','G#-5' to XM note number (C-4=49)."""
    pc = {'C':0,'C#':1,'D':2,'D#':3,'E':4,'F':5,'F#':6,'G':7,'G#':8,'A':9,'A#':10,'B':11}
    p, o = name.split('-')
    return 12*int(o) + pc[p] + 1

# ---------- synthesis helpers ----------
def saw(freq, t, nharm=24):
    y = np.zeros_like(t)
    for k in range(1, nharm+1):
        y += ((-1)**(k+1)) * np.sin(2*np.pi*k*freq*t) / k
    return y * (2/np.pi)

def pulse(freq, t, duty=0.25, nharm=24):
    y = np.zeros_like(t)
    for k in range(1, nharm+1):
        y += np.sin(k*np.pi*duty) * np.sin(2*np.pi*k*freq*t) / k
    return y * (2/np.pi)

def synth_lead():
    T = 0.62
    t = np.arange(int(T*SR))/SR
    # pitch punch + gentle vibrato
    vib = 1.0 + 0.0032*np.sin(2*np.pi*5.2*t)*np.clip((t-0.20)/0.15,0,1)
    penv = 1.0 + 0.016*np.exp(-t/0.018)
    ph = 2*np.pi*F0*np.cumsum(vib*penv)/SR
    # brightness decay: high harmonics roll off over time
    y = np.zeros_like(t)
    for k in range(1, 23):
        bw = np.exp(-t*(0.25 + 0.055*k))
        a = ((-1)**(k+1))/k * bw
        b = np.sin(k*np.pi*0.34)/k * np.exp(-t*(0.18+0.05*k))
        y += 0.55*a*np.sin(k*ph) + 0.45*b*np.sin(k*ph)
    y *= 2/np.pi
    env = np.minimum(1.0, t/0.005) * (0.55 + 0.45*np.exp(-t/0.14)) * np.clip(1.0-(t/T)**2.2, 0, 1)
    y = np.tanh(1.5*y) * env
    return (y*15200).astype(np.int16)

def synth_crystal():
    T = 0.42
    t = np.arange(int(T*SR))/SR
    ph = 2*np.pi*F0*t
    mod = 2.4*np.exp(-t/0.055)*np.sin(2*np.pi*2.0*F0*t)
    y = np.sin(ph + mod) + 0.28*np.exp(-t/0.12)*np.sin(3*ph)
    env = np.minimum(1.0, t/0.0025) * np.exp(-t/0.115) * np.clip(1-(t/T)**3,0,1)
    return (np.tanh(1.2*y)*env*10200).astype(np.int16)

def synth_arp():
    T = 0.19
    t = np.arange(int(T*SR))/SR
    ph = 2*np.pi*F0*t
    y = np.zeros_like(t)
    for k in range(1, 17):
        y += np.sin(k*np.pi*0.25)/k * np.exp(-t*0.09*k) * np.sin(k*ph)
    y *= 2/np.pi
    env = np.minimum(1.0,t/0.0018)*np.exp(-t/0.065)*np.clip(1-(t/T)**4,0,1)
    return (np.tanh(1.35*y)*env*7200).astype(np.int16)

def synth_bellarp():
    T = 0.26
    t = np.arange(int(T*SR))/SR
    ph = 2*np.pi*F0*t
    mod = 2.0*np.exp(-t/0.035)*np.sin(2*np.pi*3.5*F0*t)
    y = np.sin(ph+mod) + 0.22*np.sin(2*ph)*np.exp(-t/0.06)
    env = np.minimum(1.0,t/0.002)*np.exp(-t/0.085)*np.clip(1-(t/T)**3,0,1)
    return (y*env*6200).astype(np.int16)

def synth_bass():
    T = 0.27
    t = np.arange(int(T*SR))/SR
    penv = 1 + 0.07*np.exp(-t/0.012)
    ph = 2*np.pi*F0*np.cumsum(penv)/SR
    y = 0.75*np.sin(ph)
    for k in range(1, 13):
        y += (0.55/k)*np.exp(-t*(0.1+0.11*k))*np.sin(k*ph)
    env = np.minimum(1.0,t/0.0025)*(0.35+0.65*np.exp(-t/0.07))*np.clip(1-(t/T)**2.4,0,1)
    return (np.tanh(1.8*y)*env*12400).astype(np.int16)

def synth_pad():
    T = 1.85
    t = np.arange(int(T*SR))/SR
    y = np.zeros_like(t)
    for det in (0.9965, 1.0, 1.0035):
        ph = 2*np.pi*F0*det*t
        for k in range(1, 11):
            y += ((-1)**(k+1))/(k**1.35) * np.sin(k*ph)
    y *= (2/np.pi)/3
    # gentle slow chorus-like amplitude shimmer
    shimmer = 0.92 + 0.08*np.sin(2*np.pi*1.7*t)
    env = np.minimum(1.0,t/0.085)*(0.75+0.25*np.exp(-t/0.5))*np.clip(1-(t/T)**2.0,0,1)
    return (np.tanh(1.15*y)*env*shimmer*6200).astype(np.int16)

def synth_kick():
    T = 0.34
    t = np.arange(int(T*SR))/SR
    f = 47 + 155*np.exp(-t/0.022)
    ph = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(ph)*np.exp(-t/0.095)
    click = (np.sin(2*np.pi*1450*t)*0.35 + (np.random.default_rng(1).standard_normal(len(t))*0.25))*np.exp(-t/0.0045)
    y = np.tanh(1.9*(body*1.15 + click))
    env = np.minimum(1.0,t/0.001)*np.clip(1-(t/T)**3,0,1)
    return (y*env*15600).astype(np.int16)

def synth_snare():
    T = 0.25
    t = np.arange(int(T*SR))/SR
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(len(t))
    # highpass-ish noise
    hp = noise - np.convolve(noise, np.ones(9)/9, mode='same')
    tone = np.sin(2*np.pi*(188 + 70*np.exp(-t/0.012))*t)*np.exp(-t/0.045)
    npart = hp*np.exp(-t/0.062)
    y = 0.78*npart + 0.5*tone
    env = np.minimum(1.0,t/0.0012)*np.clip(1-(t/T)**3,0,1)
    return (np.tanh(1.4*y)*env*11500).astype(np.int16)

def synth_chat():
    T = 0.065
    t = np.arange(int(T*SR))/SR
    rng = np.random.default_rng(13)
    noise = rng.standard_normal(len(t))
    hp = noise - np.convolve(noise, np.ones(5)/5, mode='same')
    metal = (np.sin(2*np.pi*7100*t)+np.sin(2*np.pi*9900*t)+np.sin(2*np.pi*12400*t))*0.22
    env = np.minimum(1.0,t/0.0008)*np.exp(-t/0.013)*np.clip(1-(t/T)**4,0,1)
    return ((0.75*hp+metal)*env*6200).astype(np.int16)

def synth_ohat():
    T = 0.30
    t = np.arange(int(T*SR))/SR
    rng = np.random.default_rng(21)
    noise = rng.standard_normal(len(t))
    hp = noise - np.convolve(noise, np.ones(7)/7, mode='same')
    metal = (np.sin(2*np.pi*6800*t)+np.sin(2*np.pi*9350*t)+np.sin(2*np.pi*11700*t))*0.20
    env = np.minimum(1.0,t/0.001)*np.exp(-t/0.075)*np.clip(1-(t/T)**2.5,0,1)
    return ((0.72*hp+metal)*env*6200).astype(np.int16)

def synth_clap():
    T = 0.20
    t = np.arange(int(T*SR))/SR
    rng = np.random.default_rng(33)
    noise = rng.standard_normal(len(t))
    hp = noise - np.convolve(noise, np.ones(11)/11, mode='same')
    bursts = (0.9*np.exp(-((t-0.000)/0.005)**2) +
              0.75*np.exp(-((t-0.011)/0.006)**2) +
              0.65*np.exp(-((t-0.022)/0.007)**2))
    tail = 0.45*np.exp(-t/0.055)*np.clip((t-0.025)/0.01,0,1)
    env = (bursts+tail)*np.clip(1-(t/T)**3,0,1)*np.minimum(1.0,t/0.0006)
    return (hp*env*8800).astype(np.int16)

INSTRUMENTS = [
    ('NEONLEAD',  synth_lead,   128),
    ('CRYSTAL',   synth_crystal, 198),
    ('PULSEARP',  synth_arp,     36),
    ('BELLARP',   synth_bellarp,218),
    ('SUBDRIVE',  synth_bass,   128),
    ('PADLEFT',   synth_pad,     34),
    ('PADCENTER', synth_pad,    128),
    ('PADRIGHT',  synth_pad,    222),
    ('KICK',      synth_kick,   128),
    ('SNARE',     synth_snare,  128),
    ('CHAT',      synth_chat,    62),
    ('OHAT',      synth_ohat,   194),
    ('CLAP',      synth_clap,   128),
]

# ---------- composition ----------
CHORDS = {
    'Am': {'pad':['A-3','C-4','E-4'], 'bass':'A-2', 'arp':['A-4','C-5','E-5','A-5'], 'spark':['A-5','C-6','E-6']},
    'F' : {'pad':['F-3','A-3','C-4'], 'bass':'F-2', 'arp':['F-4','A-4','C-5','F-5'], 'spark':['F-5','A-5','C-6']},
    'C' : {'pad':['C-4','E-4','G-4'], 'bass':'C-3', 'arp':['C-5','E-5','G-5','C-6'], 'spark':['E-5','G-5','C-6']},
    'G' : {'pad':['G-3','B-3','D-4'], 'bass':'G-2', 'arp':['G-4','B-4','D-5','G-5'], 'spark':['B-5','D-6','G-6']},
    'Dm': {'pad':['D-3','F-3','A-3'], 'bass':'D-2', 'arp':['D-4','F-4','A-4','D-5'], 'spark':['F-5','A-5','D-6']},
    'E' : {'pad':['E-3','G#-3','B-3'],'bass':'E-2', 'arp':['E-4','G#-4','B-4','E-5'],'spark':['G#-5','B-5','E-6']},
}

# 8 patterns x 4 bars = 32 bars. Chord progression per pattern (4 chords each):
PROG = [
    ['Am','F','C','G'],   # P0 Theme A
    ['Am','F','Dm','E'],  # P1 Theme A cont.
    ['Am','F','C','G'],   # P2 Theme A var.
    ['F','G','Am','E'],   # P3 Bridge
    ['C','G','Am','F'],   # P4 Theme B
    ['C','G','F','E'],    # P5 Theme B cont.
    ['Am','F','C','G'],   # P6 Theme A return
    ['Am','F','Dm','E'],  # P7 Finale -> resolves to Am
]

# Lead melodies: list of (row, note-name, duration-in-rows) within 64-row pattern.
LEAD = [
  # P0
  [(0,'E-5',3),(3,'A-5',2),(5,'G-5',2),(7,'E-5',3),(10,'D-5',2),(12,'C-5',4),
   (16,'C-5',3),(19,'F-5',2),(21,'E-5',2),(23,'C-5',3),(26,'A-4',2),(28,'C-5',4),
   (32,'E-5',2),(34,'G-5',2),(36,'C-6',4),(40,'B-5',2),(42,'G-5',2),(44,'E-5',4),
   (48,'D-5',3),(51,'G-5',2),(53,'B-5',3),(56,'A-5',2),(58,'G-5',2),(60,'D-5',4)],
  # P1
  [(0,'E-5',2),(2,'A-5',2),(4,'C-6',3),(7,'B-5',2),(9,'A-5',3),(12,'E-5',4),
   (16,'F-5',2),(18,'A-5',2),(20,'C-6',4),(24,'A-5',2),(26,'G-5',2),(28,'F-5',4),
   (32,'D-5',2),(34,'F-5',2),(36,'A-5',3),(39,'G-5',2),(41,'F-5',2),(43,'E-5',2),(45,'D-5',3),
   (48,'G#-5',2),(50,'B-5',2),(52,'E-6',4),(56,'D-6',2),(58,'B-5',2),(60,'G#-5',3),(63,'B-5',1)],
  # P2 (variation with 16ths)
  [(0,'A-5',2),(2,'C-6',2),(4,'B-5',2),(6,'A-5',2),(8,'G-5',2),(10,'E-5',2),(12,'A-5',4),
   (16,'C-6',2),(18,'A-5',2),(20,'F-5',2),(22,'A-5',2),(24,'C-6',3),(27,'A-5',2),(29,'G-5',3),
   (32,'G-5',2),(34,'C-6',2),(36,'E-6',3),(39,'D-6',2),(41,'C-6',3),(44,'G-5',4),
   (48,'B-5',2),(50,'D-6',2),(52,'G-6',4),(56,'D-6',2),(58,'B-5',2),(60,'G-5',4)],
  # P3 bridge
  [(0,'A-5',6),(6,'C-6',4),(10,'A-5',6),
   (16,'B-5',6),(22,'D-6',4),(26,'B-5',6),
   (32,'C-6',4),(36,'E-6',6),(42,'C-6',6),
   (48,'B-5',4),(52,'G#-5',4),(56,'E-5',4),(60,'G#-5',2),(62,'B-5',2)],
  # P4 Theme B
  [(0,'G-5',2),(2,'C-6',2),(4,'E-6',4),(8,'G-6',3),(11,'E-6',2),(13,'C-6',3),
   (16,'D-6',2),(18,'B-5',2),(20,'G-5',3),(23,'B-5',2),(25,'D-6',3),(28,'G-6',4),
   (32,'A-5',2),(34,'C-6',2),(36,'E-6',4),(40,'A-6',3),(43,'E-6',2),(45,'C-6',3),
   (48,'F-5',2),(50,'A-5',2),(52,'C-6',4),(56,'F-6',3),(59,'C-6',2),(61,'A-5',3)],
  # P5 Theme B cont.
  [(0,'E-6',3),(3,'G-6',3),(6,'E-6',2),(8,'C-6',3),(11,'G-5',2),(13,'C-6',3),
   (16,'D-6',3),(19,'B-5',2),(21,'D-6',3),(24,'G-6',4),(28,'D-6',4),
   (32,'C-6',2),(34,'A-5',2),(36,'F-5',2),(38,'A-5',2),(40,'C-6',3),(43,'F-6',2),(45,'C-6',3),
   (48,'B-5',2),(50,'G#-5',2),(52,'E-5',2),(54,'G#-5',2),(56,'B-5',3),(59,'E-6',2),(61,'G#-5',3)],
  # P6 Theme A return (P0 motif)
  [(0,'E-5',3),(3,'A-5',2),(5,'G-5',2),(7,'E-5',3),(10,'D-5',2),(12,'C-5',4),
   (16,'C-5',3),(19,'F-5',2),(21,'E-5',2),(23,'C-5',3),(26,'A-4',2),(28,'C-5',4),
   (32,'E-5',2),(34,'G-5',2),(36,'C-6',4),(40,'B-5',2),(42,'G-5',2),(44,'E-5',4),
   (48,'D-5',3),(51,'G-5',2),(53,'B-5',3),(56,'A-5',2),(58,'G-5',2),(60,'D-5',4)],
  # P7 Finale
  [(0,'E-5',2),(2,'A-5',2),(4,'C-6',3),(7,'B-5',2),(9,'A-5',3),(12,'E-5',4),
   (16,'F-5',2),(18,'A-5',2),(20,'C-6',4),(24,'A-5',2),(26,'G-5',2),(28,'F-5',4),
   (32,'D-5',2),(34,'F-5',2),(36,'A-5',3),(39,'G-5',2),(41,'F-5',2),(43,'E-5',2),(45,'D-5',3),
   (48,'G#-5',2),(50,'B-5',2),(52,'E-6',4),(56,'D-6',2),(58,'B-5',2),(60,'G#-5',2),(62,'B-5',2)],
]

# Harmony/descant active patterns
HARMONY_ON = {2,3,4,5,6,7}

def harmony_note(leadname, chord):
    """Find a chord tone 3-5 semitones below lead note (implied thirds/sixths)."""
    c = CHORDS[chord]
    pool = [n(x) for x in c['pad']] + [n(x) for x in c['arp']]
    L = n(leadname)
    cands = [p for p in pool if 2 <= L-p <= 6]
    if not cands: return None
    # prefer closest to L-4
    return min(cands, key=lambda p: abs((L-p)-4))

def build_patterns():
    patterns = [[[None]*12 for _ in range(64)] for _ in range(8)]
    def put(p,row,ch,note,inst,vol=64):
        assert 0<=row<64 and 0<=ch<12 and (note is None or 1<=note<=96)
        patterns[p][row][ch] = (note or 0, inst, vol)

    ARP_SEQ = [0,1,2,3,2,1,0,1,2,3,2,1,0,2,1,3]
    BASS_OFF = [0,2,4,6,8,10,12,14]

    for p in range(8):
        prog = PROG[p]
        bridge = (p == 3)
        for bar in range(4):
            chord = prog[bar]
            c = CHORDS[chord]
            base = bar*16
            root = n(c['bass'])
            # Pad: 3 voices, one note per bar (retrigger at bar start)
            for j,pn in enumerate(c['pad']):
                put(p, base, 4+j, n(pn), 6+j, 44 if not bridge else 52)
            # Bass
            if bridge and bar < 2:
                pass  # bass drops out in first half of bridge
            elif bridge:
                put(p, base, 7, root, 5, 54)
                put(p, base+8, 7, root+7, 5, 48)
            else:
                for k,off in enumerate(BASS_OFF):
                    jump = 12 if off in (4,14) else (7 if off == 10 else 0)
                    # occasional 16th pickup
                    put(p, base+off, 7, root+jump, 5, 56 if off in (0,8) else 48)
                    if p in (2,4,5,6) and off in (3,11):
                        put(p, base+off, 7, root+12 if off==3 else root+7, 5, 40)
            # Arp 1
            for r in range(16):
                if bridge and r % 2 == 1: continue
                idx = ARP_SEQ[r]
                an = n(c['arp'][idx])
                if bridge: an += 12
                put(p, base+r, 2, an, 3, 44 if r%4==0 else 36)
            # Sparkle arp (offbeat quarters / eighths)
            for r in (2,6,10,14):
                si = (r//4) % 3
                put(p, base+r, 3, n(c['spark'][si]), 4, 32 if not bridge else 40)
            # Drums
            for r in range(16):
                # kick
                if bridge:
                    if r in (0,10) or (bar==3 and r in (0,4,8,12)):
                        put(p, base+r, 8, n('C-4'), 9, 58)
                else:
                    if r in (0,4,8,12) or (p in (2,6) and r==14 and bar%2==1):
                        put(p, base+r, 8, n('C-4'), 9, 58 if r in (0,8) else 52)
                # snare
                if bridge:
                    if bar==3 and r in (8,10,12,13,14,15):
                        put(p, base+r, 9, n('C-4'), 10, 40 + (r-8)*3)
                    elif r == 12:
                        put(p, base+r, 9, n('C-4'), 10, 46)
                else:
                    if r in (4,12):
                        put(p, base+r, 9, n('C-4'), 10, 54)
                    elif p in (4,6) and r==15 and bar%2==1:
                        put(p, base+r, 9, n('C-4'), 10, 36)
                # closed hat
                if bridge:
                    if r in (0,2,4,6,8,10,12,14) and r not in (6,14):
                        put(p, base+r, 10, n('C-4'), 11, 32)
                else:
                    if r in (0,2,4,8,10,12):
                        put(p, base+r, 10, n('C-4'), 11, 44 if r%4==0 else 34)
                    elif p in (2,4,5,6) and r%2==1:
                        put(p, base+r, 10, n('C-4'), 11, 22)
                # open hat / clap
                if not bridge:
                    if r in (6,14):
                        put(p, base+r, 11, n('C-4'), 12, 36)
                    elif r in (4,12) and p in (2,4,5,6,7):
                        put(p, base+r, 11, n('C-4'), 13, 34)
                else:
                    if r in (6,14) and bar<3:
                        put(p, base+r, 11, n('C-4'), 12, 30)
                    elif bar==3 and r in (4,12,15):
                        put(p, base+r, 11, n('C-4'), 13, 42)

        # Lead
        for (row, note, dur) in LEAD[p]:
            put(p, row, 0, n(note), 1, 56 if row%16==0 else 50)
        # Harmony line
        if p in HARMONY_ON:
            for (row, note, dur) in LEAD[p]:
                if bridge and row%16 > 8: continue
                hn = harmony_note(note, prog[row//16])
                if hn is not None:
                    put(p, row, 1, hn, 2, 38 if not bridge else 34)
    return patterns

# ---------- XM writer ----------
def delta_encode(samples):
    arr = np.asarray(samples, dtype=np.int64)
    d = np.diff(np.concatenate([[0], arr]))
    peak = np.max(np.abs(d))
    if peak > 32000:
        arr = (arr * (32000.0/peak)).astype(np.int64)
        d = np.diff(np.concatenate([[0], arr]))
    out = bytearray(len(arr)*2)
    for i,v in enumerate(d):
        struct.pack_into('<h', out, i*2, int(v))
    return bytes(out)

def write_xm(path, patterns):
    out = bytearray()
    out += b'Extended Module: '
    out += b'NEON KEYGEN 2000'.ljust(20,b' ')
    out += b'\x1a'
    out += b'FastTracker v2.00   '.ljust(20,b' ')
    out += struct.pack('<H', 0x0104)
    out += struct.pack('<I', 276)
    out += struct.pack('<8H', len(PROG), 0, 12, len(patterns), len(INSTRUMENTS), 1, 6, 140)
    out += bytes(range(len(PROG))) + bytes(256-len(PROG))
    # patterns
    for p in patterns:
        pdata = bytearray()
        for r in range(64):
            for ch in range(12):
                cell = p[r][ch]
                c = cell if cell else (0,0,0)
                note, inst, vol = c[0], c[1], c[2]
                eff = c[3] if len(c)>3 else 0
                eparam = c[4] if len(c)>4 else 0
                pdata += struct.pack('<BBBBB', note, inst, vol, eff, eparam)
        out += struct.pack('<IBHH', 9, 0, 64, len(pdata)) + pdata
    # instruments
    for idx,(name, fn, pan) in enumerate(INSTRUMENTS):
        pcm = np.clip(fn().astype(np.float64)*1.4, -32000, 32000).astype(np.int16)
        ih = bytearray()
        ih += struct.pack('<I', 263)
        ih += name.encode().ljust(22,b' ')
        ih += bytes([0]) + struct.pack('<H',1)
        ih += struct.pack('<I',40)
        ih += bytes([0]*96)   # keymap
        ih += bytes([0]*48)   # vol env
        ih += bytes([0]*48)   # pan env
        ih += bytes([0]*38)   # extra
        assert len(ih) == 263
        out += ih
        # sample header
        sh = bytearray()
        sh += struct.pack('<III', len(pcm)*2, 0, 0)  # FT2 16-bit length in bytes
        sh += bytes([64, 0, 0x10, pan & 255, 29, 0])
        sh += (name+'_SMP').encode().ljust(22,b' ')
        assert len(sh) == 40
        out += sh
        out += delta_encode(pcm)
    open(path,'wb').write(out)
    print('wrote',path,len(out),'bytes')

if __name__ == '__main__':
    pats = build_patterns()
    write_xm('/workspace/submission/tune.xm', pats)
