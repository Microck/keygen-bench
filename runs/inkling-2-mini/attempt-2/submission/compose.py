import json, subprocess

def call(tool, args):
    r = subprocess.run(["ft2","call",tool, json.dumps(args)], capture_output=True, text=True)
    if r.returncode != 0:
        print('ERR', tool, r.stdout[:200])
    return r.stdout.strip()

# --- song setup ---
call("song_set", {"name":"NEON DRIVE","bpm":140,"speed":6,"length":2,"loop_start":0,"channels":8})

KICK, SNARE, HAT, BASS, PUNCH, ARP, STAB, PAD, LEAD, PLUCK = 1,2,3,4,5,6,7,8,9,10

chords = [
    ("Am", 44, 51, 56),
    ("F",  50, 57, 62),
    ("C",  56, 63, 68),
    ("G",  52, 59, 64),
]
pad_chords = [
    [66, 68, 70],
    [61, 66, 68],
    [57, 60, 64],
    [64, 67, 70],
]
arp_chords = [
    [66, 68, 70, 77],
    [61, 66, 68, 74],
    [68, 70, 76, 81],
    [64, 67, 70, 76],
]
# two lead phrases (different melodies)
lead_phrase_A = [
    [77, 81, 84, 81],
    [74, 77, 81, 77],
    [81, 84, 88, 84],
    [78, 82, 88, 78],
]
lead_phrase_B = [
    [77, 81, 84, 81],
    [74, 77, 81, 77],
    [76, 84, 88, 84],   # F5 E5 G5 E5 (less jump)
    [74, 77, 81, 88],   # F4 A4 C5 G5 (ascend)
]

def build_pattern(pat_idx, lead_phrase, kick_bar4_boost):
    call("pattern_clear", {"pattern": pat_idx})
    def put(row, ch, note, instr, vol=64):
        call("pattern_set_cell", {"pattern":pat_idx,"row":row,"channel":ch,"note":note,"instrument":instr,"volume":vol})

    for bar in range(4):
        r0 = bar*16
        name, root, fifth, octv = chords[bar]
        pad = pad_chords[bar]
        arp = arp_chords[bar]
        beat_notes = lead_phrase[bar]

        # KICK
        for pos in [0, 4, 8, 12]:
            put(r0+pos, 0, 48, KICK, 58)
        if bar >= 2:
            put(r0+13, 0, 48, KICK, 50)
            put(r0+15, 0, 48, KICK, 42)
            if bar == 3:
                for pos in [2, 6, 10]:
                    put(r0+pos, 0, 48, KICK, 44)

        # SNARE
        put(r0+4, 1, 60, SNARE, 62)
        put(r0+12, 1, 60, SNARE, 64)
        if bar >= 2:
            put(r0+14, 1, 60, SNARE, 55)

        # HAT
        for pos in [0,2,4,6,8,10,12,14]:
            put(r0+pos, 2, 62, HAT, 42)
        for pos in [1,3,5,7,9,11,13,15]:
            put(r0+pos, 2, 62, HAT, 20)

        # BASS
        for i, pos in enumerate([0,2,4,6,8,10,12,14]):
            if i%2==0:
                put(r0+pos, 3, root, BASS, 48)
            else:
                put(r0+pos, 3, octv, PUNCH, 50)

        # ARP
        seq = [arp[0], arp[1], arp[2], arp[3]] * 4
        for pos in range(16):
            put(r0+pos, 4, seq[pos], ARP, 38)

        # STAB
        for i, d in enumerate(pad):
            put(r0+8, 7, d, STAB, 32)

        # PAD
        for i, d in enumerate(pad):
            put(r0, 6, d, PAD, 26)

        # LEAD
        for i, lf in enumerate(beat_notes):
            put(r0 + i*4, 5, lf, LEAD, 64)
            if i >= 2 and lf+12 <= 97:
                put(r0 + i*4 + 2, 5, lf+12, LEAD, 32)  # octave-double offset on off-beat

build_pattern(0, lead_phrase_A, True)
build_pattern(1, lead_phrase_B, True)

# order: [0, 1] loop back to 0
call("order_set", {"position":0, "pattern":0})
call("order_set", {"position":1, "pattern":1})
print("done")
