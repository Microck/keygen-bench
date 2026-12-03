import json

cells = []
VOL_SCALE = 0.27
def add(p, row, ch, note=None, inst=None, vol=None, fx=None, fxp=None):
    c = {"pattern": p, "row": row, "channel": ch}
    if note is not None: c["note"] = note
    if inst is not None: c["instrument"] = inst
    if vol is not None: c["volume"] = 0x10 + max(1, min(64, int(round(vol*VOL_SCALE))))
    if fx is not None: c["effect"] = fx
    if fxp is not None: c["effect_param"] = fxp
    cells.append(("pattern_set_cell", c))

# instruments / channels
KICK, SNR, CH, OH, BASS, ARP, LEAD, PAD = 1, 2, 3, 4, 5, 6, 7, 8
CK, CS, CHAT, CB, CA, CL, CLH, CP1, CP2, CP3 = range(10)

# chords per bar (Am G F E), Andalusian loop
# (bass root, arp tones[4], pad triad[3])
AM = (22, [46,49,53,58], [46,49,53])
G  = (20, [44,48,51,56], [44,48,51])
F  = (18, [42,46,49,54], [42,46,49])
E  = (17, [41,45,48,53], [41,45,48])
PROG = [AM, G, F, E]

def bar_rows(bar):  # bar 0..3 -> row offset
    return bar*16

def pad_chords(p, vols=(None,None,None)):
    for bar in range(4):
        r = bar_rows(bar)
        tri = PROG[bar][2]
        add(p, r, CP1, tri[0], PAD, fx=8, fxp=74)
        add(p, r, CP2, tri[1], PAD, fx=8, fxp=128)
        add(p, r, CP3, tri[2], PAD, fx=8, fxp=182)

def kick_floor(p, rows=(0,4,8,12), bars=range(4), vol=None):
    for b in bars:
        for rr in rows:
            add(p, bar_rows(b)+rr, CK, 60, KICK, vol=vol)

def snare(p, hits, vols=()):
    for j,(b,rr) in enumerate(hits):
        v = vols[j] if j < len(vols) else None
        add(p, bar_rows(b)+rr, CS, 60, SNR, vol=v)

def hats(p, bars=range(4), open_bars=(), closed_even=True):
    for b in bars:
        base = bar_rows(b)
        if closed_even:
            for rr in range(0,16,2):
                add(p, base+rr, CHAT, 60, CH)
        if b in open_bars:
            add(p, base+14, CHAT, 60, OH)

def bass_line(p, bars=range(4), vol=None):
    for b in bars:
        base = bar_rows(b)
        R = PROG[b][0]
        seq = [(0,R,62),(2,R,None),(4,R+12,None),(6,R,None),
               (8,R,None),(10,R+12,None),(12,R,None)]
        fifth = R+7 if b != 3 else R+4  # E bar: G#
        seq.append((14, fifth, None))
        for rr,note,v in seq:
            vv = vol if vol is not None else v
            add(p, base+rr, CB, note, BASS, vol=vv)

def bass_whole(p, bars=range(4), vol=40):
    for b in bars:
        add(p, bar_rows(b), CB, PROG[b][0], BASS, vol=vol)

def arp(p, mode="16", bars=range(4), octave_up=False, base_vol=46, alt_vol=34):
    seq = [0,1,2,3,2,1,2,3]
    step = 1 if mode=="16" else 2
    for b in bars:
        base = bar_rows(b)
        tones = PROG[b][1]
        for rr in range(0,16,step):
            idx = seq[(rr//step) % 8]
            note = tones[idx] + (12 if octave_up else 0)
            v = base_vol if rr%4==0 else alt_vol
            add(p, base+rr, CA, note, ARP, vol=v)

PHRASE_A = [
    [(0,58),(2,61),(4,65),(8,68),(10,65),(12,61)],
    [(0,63),(2,60),(4,68),(8,65),(12,63)],
    [(0,58),(2,61),(4,66),(8,65),(12,63)],
    [(0,60),(2,57),(4,60),(6,65),(8,64),(12,60),(14,57)],
]
PHRASE_A2 = [
    PHRASE_A[0],
    PHRASE_A[1],
    [(0,58),(2,61),(4,66),(8,70),(12,68)],
    [(0,65),(2,64),(4,60),(8,57),(12,53)],
]
PHRASE_B = [
    [(0,65),(2,70),(4,73),(8,72),(10,70),(12,65)],
    [(0,63),(2,68),(4,72),(8,70),(12,68)],
    [(0,66),(2,70),(4,73),(8,70),(12,66)],
    [(0,65),(2,69),(4,72),(8,72),(10,69),(12,60)],
]
PHRASE_B2 = [
    PHRASE_B[0],
    PHRASE_B[1],
    [(0,66),(2,70),(4,73),(8,73),(12,70)],
    [(0,65),(2,69),(4,72),(8,72),(10,69),(12,64)],
]

def lead(p, phrase, vol=52, harmony=True, harm_vol=34, vib=(4,86)):
    for b in range(4):
        base = bar_rows(b)
        for rr,note in phrase[b]:
            add(p, base+rr, CL, note, LEAD, vol=vol, fx=vib[0], fxp=vib[1])
            if harmony:
                add(p, base+rr, CLH, note-3, LEAD, vol=harm_vol, fx=vib[0], fxp=vib[1])

def full_drums(p, open_bars=(1,3), even_hats=True):
    kick_floor(p)
    snare(p, [(b,rr) for b in range(4) for rr in (4,12)])
    hats(p, open_bars=open_bars)

# ---------- P0 : INTRO (pad + sparse arp + lead pickup) ----------
p = 0
pad_chords(p)
arp(p, mode="8", base_vol=36, alt_vol=30)
add(p, 48, CL, 65, LEAD, vol=44, fx=4, fxp=86)   # E5 pickup into P1
# ---------- P1 : intro + groove (kick, hats, bass, arp, late snare) ----------
p = 1
pad_chords(p); kick_floor(p); hats(p); bass_line(p); arp(p, mode="16")
snare(p, [(3,4),(3,12)], vols=(42,48))
# ---------- P2 : MAIN (full, no lead) ----------
p = 2
pad_chords(p); full_drums(p, open_bars=(1,3)); bass_line(p); arp(p, mode="16")
# ---------- P3 : MAIN + LEAD (soft) ----------
p = 3
pad_chords(p); full_drums(p, open_bars=(1,3)); bass_line(p); arp(p, mode="16")
lead(p, PHRASE_A, vol=42, harmony=False)
# ---------- P4 : MAIN + LEAD ----------
p = 4
pad_chords(p); full_drums(p, open_bars=(1,3)); bass_line(p); arp(p, mode="16")
lead(p, PHRASE_A, vol=52, harmony=True)
# ---------- P5 : MAIN A' variation ----------
p = 5
pad_chords(p); full_drums(p, open_bars=(0,1,2,3)); bass_line(p); arp(p, mode="16")
lead(p, PHRASE_A2, vol=52, harmony=True)
# ---------- P6 : BREAKDOWN (half-time) ----------
p = 6
pad_chords(p)
for b in range(4):
    base = bar_rows(b)
    add(p, base, CK, 60, KICK, vol=48)
    add(p, base+8, CS, 60, SNR, vol=42)
    for rr in range(0,16,4):
        add(p, base+rr, CHAT, 60, CH, vol=24)
bass_whole(p, vol=42)
arp(p, mode="8", base_vol=34, alt_vol=28)
# ---------- P7 : BUILD ----------
p = 7
pad_chords(p)
kick_floor(p, bars=range(4))
hats(p, open_bars=(3,))
bass_line(p, vol=52)
arp(p, mode="8", bars=range(2), base_vol=36, alt_vol=30)
arp(p, mode="16", bars=range(2,4), base_vol=40, alt_vol=32)
snare(p, [(0,4),(0,12),(1,4),(1,12),(2,4),(2,12),(3,4)], vols=(44,44,48,48,52,52,56))
# bar 4 snare acceleration: 8ths then 16ths
for j,rr in enumerate([48+8+0, 48+8+2, 48+8+4, 48+8+6]):  # rows 56..62 area handled below
    pass
for i,rr in enumerate(range(48,60,2)):
    add(p, rr, CS, 60, SNR, vol=38+ (i*2))
for i,rr in enumerate(range(60,64,1)):
    add(p, rr, CS, 60, SNR, vol=48+ i*5)
# ---------- P8 : MAINB + LEAD B ----------
p = 8
pad_chords(p); full_drums(p, open_bars=(0,1,2,3)); bass_line(p); arp(p, mode="16")
lead(p, PHRASE_B, vol=52, harmony=True)
# ---------- P9 : MAINB2 (arp octave up) ----------
p = 9
pad_chords(p); full_drums(p, open_bars=(0,1,2,3)); bass_line(p); arp(p, mode="16", octave_up=True)
lead(p, PHRASE_B, vol=54, harmony=True, harm_vol=36)
# ---------- P10 : MAINB' (variation) ----------
p = 10
pad_chords(p); full_drums(p, open_bars=(1,3)); bass_line(p); arp(p, mode="16")
lead(p, PHRASE_B2, vol=54, harmony=True, harm_vol=36)
# ---------- P11 : FINAL (fill) ----------
p = 11
pad_chords(p); full_drums(p, open_bars=(0,1,2)); bass_line(p); arp(p, mode="16")
lead(p, PHRASE_B, vol=56, harmony=True, harm_vol=38)
snare(p, [(3,12),(3,13),(3,14),(3,15)], vols=(52,56,60,64))
# ---------- P12 : TAIL (resolve into loop) ----------
p = 12
pad_chords(p)
bass_whole(p, bars=range(3), vol=42)
arp(p, mode="8", bars=range(3), base_vol=32, alt_vol=26)
kick_floor(p, rows=(0,), bars=(0,1), vol=46)
# silent bass retrigger: XM code 0x10 = set volume 0 -> stops the ringing looped bass
add(p, 48, CB, 22, BASS, vol=None, fx=None)
cells[-1] = (cells[-1][0], dict(cells[-1][1], volume=0x10))

calls = []
for _, c in cells:
    calls.append({"name": "pattern_set_cell", "arguments": c})
# order positions
order = [0,1,2,3,4,5,6,7,8,9,10,11,12]
for i,pat in enumerate(order):
    calls.append({"name": "order_set", "arguments": {"position": i, "pattern": pat}})
calls.append({"name": "song_set", "arguments": {"length": len(order), "loop_start": 0, "bpm": 150, "speed": 6}})
with open("/workspace/build/batch.json","w") as f:
    json.dump(calls, f, indent=0)
print("cells:", len(cells), "calls:", len(calls))
