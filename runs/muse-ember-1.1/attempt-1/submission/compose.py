#!/usr/bin/env python3
"""Original keygen-style tracker tune generator.
Modules are built via the FT2 clone tool API (real XM, samples+patterns).
All samples synthesized here with NumPy (8 frames/cycle @8363Hz => C-4 = 1045.375 Hz).
"""
import subprocess, json, base64, struct, sys, os, math
sys.path.insert(0, "/workspace/work/build")
import numpy as np
from synth import synth_tone, make_kick, make_snare, make_hat, make_clap, norm, SR

OUT_XM = "/workspace/submission/tune.xm"
os.makedirs("/workspace/submission", exist_ok=True)

def call(tool, args, quiet=True):
    r = subprocess.run(["ft2","call",tool,json.dumps(args)], capture_output=True, text=True)
    out = r.stdout.strip()
    try:
        txt = json.loads(out)["content"][0]["text"]
        iserr = json.loads(out).get("isError", False)
    except Exception:
        txt = out + " " + r.stderr
        iserr = True
    if iserr:
        print("ERR", tool, args, "=>", txt)
        raise RuntimeError(f"{tool} failed: {txt}")
    if not quiet:
        print(tool, txt)
    return txt

# ---------- note helpers ----------
# Tracker note: C-0 = 1 ... C-4 = 49. semi offset from C4.
def N(name):
    """name like 'C4','F#3','Eb5' -> tracker note number"""
    if name == 'off':
        return 97
    # parse
    i = 0
    letter = name[0]
    base = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[letter]
    i = 1
    acc = 0
    while i < len(name) and name[i] in '#b':
        acc += 1 if name[i]=='#' else -1
        i += 1
    octave = int(name[i:])
    midi = (octave+1)*12 + base + acc   # C4 midi 60
    return midi - 11  # tracker: C4=49

def vol_param(eff_vol_0_64):
    """effective volume 0..64 -> XM volume column byte 16..80"""
    v = int(round(eff_vol_0_64))
    v = max(0, min(64, v))
    return 16 + v

# ---------- sample creation ----------
def add_sample(instr, pcm_int16, name, loop_start=None, loop_len=None, flags_extra=0, volume=64, panning=128):
    pcm_bytes = pcm_int16.tobytes()
    call("sample_create_from_pcm", {"instrument":instr,"sample":0,"pcm":base64.b64encode(pcm_bytes).decode(),"encoding":"int16","name":name})
    args = {"instrument":instr,"sample":0,"volume":volume,"panning":panning}
    if loop_start is not None:
        args["loop_start"] = int(loop_start); args["loop_length"] = int(loop_len)
        args["flags"] = 16 + 1 + flags_extra  # 16-bit + forward loop
    else:
        args["flags"] = 16
    call("sample_set", args)
    call("instrument_set", {"instrument":instr,"name":name})

def looped_tone(kind, total_frames, attack_frames, sustain_level=0.6, decay_tau_s=0.5, chorus=0.0, attack_s=None, smooth=1):
    arr = synth_tone(kind=kind, n_frames=total_frames, attack_s=(attack_frames/SR if attack_s is None else attack_s),
                     decay_tau=decay_tau_s, sustain=sustain_level, chorus=chorus, smooth=smooth)
    loop_len = total_frames - attack_frames
    return arr, attack_frames, loop_len

# ---------- build module ----------
BPM = 150
SPEED = 6
NCH = 8
call("module_new", {"channels":NCH,"name":"KEYGEN"})
call("song_set", {"name":"KEYGEN","bpm":BPM,"speed":SPEED,"length":1,"loop_start":0,"channels":NCH})
# song length set later after orders known (placeholder updated at end, but XM saving order: set before save)

# Instrument allocation:
# 1 kick, 2 snare, 3 clap, 4 hat closed, 5 hat open,
# 6 bass saw (looped), 7 pad saw chorus (looped), 8 lead square (looped),
# 9 arp square pluck (no loop, short), 10 bass square sub (looped), 11 noise riser? (no loop, for transitions filtered noise sweep)
add_sample(1, make_kick(), "kick")
add_sample(2, make_snare(), "snare")
add_sample(3, make_clap(), "clap")
add_sample(4, make_hat(False), "hat", panning=144)
add_sample(5, make_hat(True, seed=23), "ohat", panning=144)

# bass saw: 1.0s total (8363 frames), attack 250 frames, loop rest with decay baked
bass, bls, bll = looped_tone('saw', 8363, 250, sustain_level=0.55, decay_tau_s=0.8)
# (looped_tone uses synth_tone defaults smooth=1)
add_sample(6, bass, "basssaw", bls, bll, volume=58)
# sub square
sub, sls, sll = looped_tone('square', 8363, 300, sustain_level=0.8, decay_tau_s=1.2)
add_sample(10, sub, "subsq", sls, sll, volume=52)
# pad: longer, chorus, slow attack
pad, pls, pll = looped_tone('sawsoft', 12544, 1200, sustain_level=0.7, decay_tau_s=1.4, chorus=0.4, smooth=1)
add_sample(7, pad, "pad", pls, pll, volume=34)
# lead square with vibrato baked? phase modulation: do custom below override
lead, lls, lll = looped_tone('sqsoft', 8363, 180, sustain_level=0.65, decay_tau_s=0.9)
add_sample(8, lead, "lead", lls, lll, volume=52, panning=100)
# arp pluck: short square, fast decay, no loop, 0.35s
arp = synth_tone(kind='square', n_frames=int(0.35*SR), attack_s=0.002, decay_tau=0.09, sustain=0.06, smooth=3)
add_sample(9, arp, "arp", volume=54, panning=156)

# noise riser for transitions: filtered noise swelling 1.6s (16 rows) — used at low vol in bar 15 etc.
rng = np.random.default_rng(41)
n_r = int(1.6*SR)
t_r = np.arange(n_r)/SR
nz = rng.standard_normal(n_r)
nz_hp = nz - np.convolve(nz, np.ones(5)/5, mode='same')
env_r = (t_r/1.6)**2 * np.exp(-t_r/1.2)
# instrument 11 created as sample via add_sample (no loop)
add_sample(11, norm(nz_hp*env_r, 16000), "riser", volume=40)

# ---------- patterns ----------
# Pattern plan (each 64 rows = 4 bars @ speed6):
#  P0 intro A: pads Am G F E, bass roots 8ths, hats 8ths, kick sparse
#  P1 verse groove: full drums, bass 16th groove, pads, arp sparse
#  P2 chorus: drums full, bass 8ths driving, pads, lead melody A, arp 16ths
#  P3 chorus B / variation: lead melody B, arp, claps
#  P4 break: pads + arp + hats only, bass sparse long
#  P5 build: riser + snare roll + hats accelerating(grade volume), bass
# Order: [0,1,2,3,1,2,3,4,5,2,3,0]  (12 patterns positions, loop_start=0)
# Channels: 0 kick,1 snare/clap(ch shared? snare ch1, clap on ch1 too alternate),2 hat,
#           3 bass, 4 pad-low,5 pad-high,6 lead,7 arp
# Use ch indexing 0..7 in API.

ROW_OFF = 97

def set_cells(pat, ch, row, note=None, instr=None, vol=None, eff=None, eparam=None):
    cell = {"pattern":pat,"row":row,"channel":ch}
    if note is not None: cell["note"] = note
    if instr is not None: cell["instrument"] = instr
    if vol is not None: cell["volume"] = vol
    if eff is not None: cell["effect"] = eff
    if eparam is not None: cell["effect_param"] = eparam
    if len(cell) > 3 or True:
        call("pattern_set_cell", cell)

def clear_pattern(p):
    call("pattern_clear", {"pattern":p})
    call("pattern_set_length", {"pattern":p,"rows":64})

for p in range(6):
    clear_pattern(p)

# Chords per bar (Am G F E): root note names
BAR_CHORDS = [
    # pad low (root+? ), pad high triad, bass root
    ("A2","E3","A3","C4","G#3"),  # Am bar: bass A2, pad low E3? We'll define per channel below more explicitly
]
# Explicit chord data: for each bar idx 0..3:
#  bass_root (tracker note name), pad_low_notes (2 notes? ch4 single note: root octave), pad_high (ch5 single: third/fifth alternating? need triad: use ch4 root, ch5 fifth, plus... only 2 pad channels => root+fifth power, third implied by lead/arp. Add arp chord tones. Acceptable.)
# Better: ch4 = root (e.g., A3), ch5 = third (C4 for Am, B3 for G...), and arp/lead provide fifth. Pad power-ish. We'll do root+third+fifth via arp arpeggiating chord in intro.
CHORDS = [
    {"root":"A2",  "pad_root":"A3", "pad_third":"C4", "fifth":"E4"},
    {"root":"G2",  "pad_root":"G3", "pad_third":"B3", "fifth":"D4"},
    {"root":"F2",  "pad_root":"F3", "pad_third":"A3", "fifth":"C4"},
    {"root":"E2",  "pad_root":"E3", "pad_third":"G#3","fifth":"B3"},
]

def drums(pat, bar_offset, style):
    """style: 'intro','verse','chorus','break','build'  bar_offset = first row of bar (multiple of 16).
    Percussion channels 0 kick,1 snare/clap,2 hat."""
    for r in range(bar_offset, bar_offset+16):
        rr = r - bar_offset  # 0..15
        # Hats
        if style == 'break':
            if rr % 4 == 2:
                g = 30 if rr<8 else 40
                set_cells(pat, 2, r, note=N("C5"), instr=4, vol=vol_param(g))
            if rr % 2 == 1 and rr >= 8:
                set_cells(pat, 2, r, note=N("C5"), instr=4, vol=vol_param(20))
        elif style == 'build':
            # accelerating: 8ths first half, 16ths second half
            if rr % 8 < 4:
                if rr % 2 == 0:
                    set_cells(pat, 2, r, note=N("C5"), instr=4, vol=vol_param(28 + rr*2))
            else:
                set_cells(pat, 2, r, note=N("C5"), instr=4, vol=vol_param(34 + (rr-8)*3))
            if rr == 12:
                set_cells(pat, 2, r, note=N("C5"), instr=5, vol=vol_param(38))
        else:
            # closed offbeat-ish 8ths + open at bar end for chorus
            if rr % 2 == 0:
                g = 44 if rr%4==2 else 30
                set_cells(pat, 2, r, note=N("C5"), instr=4, vol=vol_param(g))
            if style == 'chorus' and rr == 14:
                set_cells(pat, 2, r, note=N("C5"), instr=5, vol=vol_param(42))
        # Kick
        if style in ('verse','chorus'):
            if rr in (0,4,8,12):
                set_cells(pat, 0, r, note=N("C2"), instr=1, vol=vol_param(52))
            if style=='chorus' and rr==10:
                set_cells(pat, 0, r, note=N("C2"), instr=1, vol=vol_param(50))
        elif style == 'intro':
            if rr in (0,8):
                set_cells(pat, 0, r, note=N("C2"), instr=1, vol=vol_param(50))
        elif style == 'build':
            if rr in (0,4,8,12):
                set_cells(pat, 0, r, note=N("C2"), instr=1, vol=vol_param(58))
        # Snare/clap
        if style in ('verse','chorus','build'):
            if rr in (4,12):
                instr = 3 if (style=='chorus' and rr==12) else 2
                set_cells(pat, 1, r, note=N("C3"), instr=instr, vol=vol_param(52))
        if style == 'build' and rr >= 12:
            # snare roll last 4 rows each row
            set_cells(pat, 1, r, note=N("C3"), instr=2, vol=vol_param(36 + (rr-12)*8))

def bass_line(pat, bar_offset, chord_idx, style):
    chd = CHORDS[chord_idx]
    root = N(chd["root"])
    # melody-ish offsets (semitones from root): octave pop etc
    if style == 'intro':
        # half notes: root at 0, octave at 8
        set_cells(pat, 3, bar_offset+0, note=root, instr=6, vol=vol_param(52))
        set_cells(pat, 3, bar_offset+8, note=root, instr=6, vol=vol_param(50))
        set_cells(pat, 3, bar_offset+15, note=ROW_OFF)
    elif style == 'break':
        set_cells(pat, 3, bar_offset+0, note=root, instr=6, vol=vol_param(48))
        set_cells(pat, 3, bar_offset+15, note=ROW_OFF)
    elif style == 'build':
        # 8ths root-octave pumping
        for rr in range(0,16,2):
            nn = root+12 if rr in (4,12) else root
            set_cells(pat, 3, bar_offset+rr, note=nn, instr=6, vol=vol_param(58))
    elif style == 'verse':
        # 16th groove pattern (semitone offsets): driving
        offs = [0,0,12,0, 0,0,12,0, 0,0,12,0, 10,12,0,0]  # last bar uses +10 (b7) pickup-ish... keep diatonic-ish per chord? +10 from A = G (b7 in Am) ok; from G = F ok; from F=Eb bad! fix in code below per chord if needed
        # adjust: for F chord use +9 (A? F+9 = A (3rd)) at position 12
        if chord_idx == 2:
            offs[12] = 9
        for rr,off in enumerate(offs):
            g = 52 if rr%4==0 else (48 if rr%2==0 else 40)
            set_cells(pat, 3, bar_offset+rr, note=root+off, instr=6, vol=vol_param(g))
    elif style == 'chorus':
        # 8th note drive with octave bounce
        for rr in range(0,16,2):
            nn = root+12 if rr in (6,14) else root
            if rr==14: nn = root+7  # fifth lift at end (E chord: B ok)
            g = 50 if rr%4==0 else 46
            set_cells(pat, 3, bar_offset+rr, note=nn, instr=6, vol=vol_param(g))
        set_cells(pat, 3, bar_offset+15, note=root, instr=6, vol=vol_param(44))

def pads(pat, bar_offset, chord_idx, style):
    chd = CHORDS[chord_idx]
    pr = N(chd["pad_root"]); pt = N(chd["pad_third"])
    if style in ('intro','break'):
        g4, g5 = 40, 36
    else:
        g4, g5 = 34, 30
    set_cells(pat, 4, bar_offset+0, note=pr, instr=7, vol=vol_param(g4))
    set_cells(pat, 4, bar_offset+15, note=ROW_OFF)
    set_cells(pat, 5, bar_offset+0, note=pt, instr=7, vol=vol_param(g5))
    set_cells(pat, 5, bar_offset+15, note=ROW_OFF)

def arp_line(pat, bar_offset, chord_idx, style, density='16th'):
    chd = CHORDS[chord_idx]
    # chord tones octave 4-5: root, third, fifth, root+12 pattern (Am: A4 C5 E5 A5 ...)
    rt = N(chd["root"]) + 24  # e.g. A2 -> A4
    third = N(chd["pad_third"]) + 12
    fifth = N(chd["fifth"])
    seq = [rt, third, fifth, rt+12]
    if density == '16th':
        for rr in range(16):
            nn = seq[rr % 4] if (rr//4)%2==0 else seq[3-(rr%4)]
            g = 30 + (6 if rr%4==0 else 0)
            set_cells(pat, 7, bar_offset+rr, note=nn, instr=9, vol=vol_param(g))
    elif density == '8th':
        for rr in range(0,16,2):
            nn = seq[(rr//2) % 4]
            set_cells(pat, 7, bar_offset+rr, note=nn, instr=9, vol=vol_param(32))

def lead_line(pat, bars_notes):
    """bars_notes: list per bar (4 bars) of list of (row_in_bar, note_name_or_None, dur_rows)
    Uses channel 6, instr 8. Note-off inserted at start+dur."""
    for bi, notes in enumerate(bars_notes):
        base = bi*16
        for (rr, name, dur) in notes:
            if name is None:
                continue
            set_cells(pat, 6, base+rr, note=N(name), instr=8, vol=vol_param(50))
            endr = base+rr+dur
            if endr >= 63:
                endr = 62
            if endr < 64:
                set_cells(pat, 6, endr, note=ROW_OFF)

# ---- P0 intro ----
for bi in range(4):
    bo = bi*16
    drums(0, bo, 'intro')
    bass_line(0, bo, bi, 'intro')
    pads(0, bo, bi, 'intro')
    arp_line(0, bo, bi, 'intro', density='8th')

# ---- P1 verse ----
for bi in range(4):
    bo = bi*16
    drums(1, bo, 'verse')
    bass_line(1, bo, bi, 'verse')
    pads(1, bo, bi, 'verse')
    if bi in (1,3):
        arp_line(1, bo, bi, 'verse', density='16th')

# Lead melodies (per 4-bar pattern, Am G F E)
# Chorus A melody: singable, A harmonic minor colour (G# in E bar)
leadA = [
    # Am bar
    [(0,"A4",3),(4,"C5",2),(7,"B4",1),(8,"A4",3),(12,"E5",4)],
    # G bar
    [(0,"D5",4),(4,"B4",2),(6,"C5",2),(8,"D5",3),(12,"B4",4)],
    # F bar
    [(0,"C5",4),(4,"A4",2),(6,"B4",2),(8,"C5",3),(12,"A4",2),(14,"B4",2)],
    # E bar (climb to G#)
    [(0,"B4",2),(2,"G#4",2),(4,"A4",4),(8,"B4",2),(10,"C5",2),(12,"E5",2),(14,"D5",2)],
]
leadB = [
    [(0,"E5",2),(2,"C5",2),(4,"A4",4),(8,"C5",2),(10,"D5",2),(12,"E5",4)],
    [(0,"D5",3),(3,"B4",1),(4,"G4",2),(6,"A4",2),(8,"B4",4),(12,"D5",2),(14,"E5",2)],
    [(0,"F5",4),(4,"E5",2),(6,"D5",2),(8,"C5",3),(11,"A4",1),(12,"B4",4)],
    [(0,"G#4",2),(2,"A4",2),(4,"B4",2),(6,"C#5",2),(8,"D5",2),(10,"E5",2),(12,"A5",4)],
]

for bi in range(4):
    bo = bi*16
    drums(2, bo, 'chorus')
    bass_line(2, bo, bi, 'chorus')
    pads(2, bo, bi, 'chorus')
    arp_line(2, bo, bi, 'chorus', density='16th')
lead_line(2, leadA)
# second chorus pattern with leadB
for bi in range(4):
    bo = bi*16
    drums(3, bo, 'chorus')
    bass_line(3, bo, bi, 'chorus')
    pads(3, bo, bi, 'chorus')
    arp_line(3, bo, bi, 'chorus', density='16th')
lead_line(3, leadB)

# ---- P4 break ----
for bi in range(4):
    bo = bi*16
    drums(4, bo, 'break')
    bass_line(4, bo, bi, 'break')
    pads(4, bo, bi, 'break')
    arp_line(4, bo, bi, 'break', density='8th')

# ---- P5 build ----
for bi in range(4):
    bo = bi*16
    drums(5, bo, 'build')
    bass_line(5, bo, bi, 'build')
    pads(5, bo, bi, 'build')
    if bi == 0:
        arp_line(5, bo, bi, 'build', density='8th')
# riser notes on ch7 (starts bars 1,2,3 of build pattern; sample is 1.6s long)
for rr in (16, 32, 48):
    set_cells(5, 7, rr, note=N("C4"), instr=11, vol=vol_param(58))

# ---- order ----
order = [0,1,2,3,1,2,3,4,5,2,3,0]
for pos, pat in enumerate(order):
    call("order_set", {"position":pos,"pattern":pat})
call("song_set", {"name":"KEYGEN","bpm":BPM,"speed":SPEED,"length":len(order),"loop_start":0,"channels":NCH})

print("order", order)
call("module_save", {"path":OUT_XM, "format":"xm"})
call("module_render", {"path":"/workspace/work/compose1.wav","rate":44100,"bits":16,"amp":16,"loops":2})
print("saved", OUT_XM)
