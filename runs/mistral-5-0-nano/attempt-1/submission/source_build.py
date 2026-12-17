"""Final build of the keygen tune - run in a fresh ft2 process state."""
import numpy as np, sys
sys.path.insert(0,'/workspace/work')
from ft2lib import *
from instruments2 import *
from pitchmap import note_value, freq_of_note, note_name

BPM = 140
SPEED = 6
ROWS = 64
NCH = 16

def nv(n): return note_value(n)
def nn(v): return note_name(v)

CHORDS = {
    'Am': ["A-3","C-4","E-4"],
    'F':  ["F-3","A-3","C-4"],
    'C':  ["C-4","E-4","G-4"],
    'G':  ["G-3","B-3","D-4"],
    'Dm': ["D-3","F-3","A-3"],
    'Em': ["E-3","G-3","B-3"],
}
def chord_notes(name, oct_shift=0):
    return [nv(n)+12*oct_shift for n in CHORDS[name]]

CH_LEAD = 0
CH_ARP  = 1
CH_BASS = 2
CH_HAT  = 3
CH_KICK = 4
CH_SNARE= 5
CH_PAD1 = 6
CH_PAD2 = 7
CH_PAD3 = 8
CH_LEAD2= 9
CH_SUB  = 10
CH_CRASH= 11
CH_OHAT = 12
CH_LEAD_DUP = 13
CH_ARP_DUP = 14
CH_PAD_DUP = 15

def pad_chord(p, row, chord, vol=40, oct_shift=0):
    notes = chord_notes(chord, oct_shift)
    for i, n in enumerate(notes):
        ch = [CH_PAD1, CH_PAD2, CH_PAD3][i % 3]
        put(p, row, ch, note=nn(n), instrument=3, volume=vol)

def build_intro(p, full=False):
    set_pattern(p, ROWS)
    for row, chord in [(0,'Am'), (8,'Am'), (16,'Am'), (24,'Am'), (32,'F'), (40,'F'), (48,'F'), (56,'F')]:
        pad_chord(p, row, chord, vol=40)
    arp_seq = ['Am','Am','F','F','C','C','G','G']
    for i in range(16):
        row = i*4
        chord = arp_seq[(i//2) % 8]
        notes = chord_notes(chord, 1)
        put(p, row, CH_ARP, note=nn(notes[i % 3]), instrument=7, volume=56)
        put(p, row, CH_ARP_DUP, note=nn(notes[i % 3]), instrument=7, volume=48)
    intro_melody = [(0,'E-5'),(8,'G-5'),(16,'A-5'),(24,'G-5'),(32,'E-5'),(40,'D-5'),(48,'C-5'),(56,'D-5')]
    for row, n in intro_melody:
        put(p, row, CH_LEAD, note=n, instrument=2, volume=48)
        put(p, row, CH_LEAD_DUP, note=n, instrument=2, volume=48)
    for i, row in enumerate([0,8,16,24,32,40,48,56]):
        chord = 'Am' if i < 4 else 'F'
        put(p, row, CH_BASS, note=nn(chord_notes(chord)[0]-12), instrument=1, volume=64 if i%2==0 else 52)
    for row in range(0, ROWS, 4):
        put(p, row, CH_HAT, note="C-6", instrument=6, volume=56)
    for row, chord in [(0,'Am'), (16,'Am'), (32,'F'), (48,'F')]:
        put(p, row, CH_PAD_DUP, note=nn(chord_notes(chord)[0]), instrument=3, volume=48)
    if full:
        for row in range(0, ROWS, 8):
            put(p, row, CH_KICK, note="C-2", instrument=4, volume=64)
        for row in [8, 24, 40, 56]:
            put(p, row, CH_SNARE, note="C-4", instrument=5, volume=64)
        for row in [6, 14, 22, 30, 38, 46, 54, 62]:
            put(p, row, CH_OHAT, note="C-6", instrument=11, volume=52)
        put(p, 0, CH_CRASH, note="C-4", instrument=10, volume=64)

def build_main(p, lead_instr=2, lead_vol=64, crash=False):
    set_pattern(p, ROWS)
    bass_seq = ['Am','Am','F','F','C','C','G','G']
    for i in range(8):
        row = i*8
        chord = bass_seq[i]
        root = chord_notes(chord)[0] - 12
        put(p, row, CH_BASS, note=nn(root), instrument=1, volume=64)
        put(p, row+4, CH_BASS, note=nn(root), instrument=1, volume=52)
    for row in range(0, ROWS, 8):
        put(p, row, CH_KICK, note="C-2", instrument=4, volume=64)
    for row in [8, 24, 40, 56]:
        put(p, row, CH_SNARE, note="C-4", instrument=5, volume=64)
    for row in range(0, ROWS, 4):
        put(p, row, CH_HAT, note="C-6", instrument=6, volume=44 if row % 8 else 56)
    melody = [
        (0,  'E-5'), (4,  'G-5'), (8,  'A-5'), (12, 'G-5'),
        (16, 'E-5'), (20, 'D-5'), (24, 'C-5'), (28, 'D-5'),
        (32, 'E-5'), (36, 'G-5'), (40, 'A-5'), (44, 'C-6'),
        (48, 'B-5'), (52, 'G-5'), (56, 'E-5'), (60, 'D-5'),
    ]
    for row, n in melody:
        put(p, row, CH_LEAD, note=n, instrument=lead_instr, volume=lead_vol)
        put(p, row, CH_LEAD_DUP, note=n, instrument=lead_instr, volume=lead_vol)
        v = nv(n)
        chord = bass_seq[(row//8) % 8]
        cn = chord_notes(chord, 1)
        best = None
        for cnote in cn:
            if cnote > v and (best is None or cnote < best):
                best = cnote
        if best is not None and best - v <= 5:
            put(p, row, CH_LEAD2, note=nn(best), instrument=8, volume=48)
    for row, chord in [(0,'Am'), (8,'Am'), (16,'F'), (24,'F'), (32,'C'), (40,'C'), (48,'G'), (56,'G')]:
        pad_chord(p, row, chord, vol=40)
        put(p, row, CH_PAD_DUP, note=nn(chord_notes(chord)[0]), instrument=3, volume=40)
    arp_seq = ['Am','Am','F','F','C','C','G','G']
    for i in range(16):
        row = i*4
        chord = arp_seq[(i//2) % 8]
        notes = chord_notes(chord, 1)
        put(p, row, CH_ARP, note=nn(notes[i % 3]), instrument=7, volume=56)
        put(p, row, CH_ARP_DUP, note=nn(notes[i % 3]), instrument=7, volume=56)
    for i in range(8):
        row = i*8
        chord = arp_seq[i]
        put(p, row, CH_SUB, note=nn(chord_notes(chord)[0]-24), instrument=9, volume=64)
    for row in [6, 14, 22, 30, 38, 46, 54, 62]:
        put(p, row, CH_OHAT, note="C-6", instrument=11, volume=56)
    if crash:
        put(p, 0, CH_CRASH, note="C-4", instrument=10, volume=64)
    for i, row in enumerate([56, 58, 60, 62]):
        put(p, row, CH_SNARE, note="C-4", instrument=5, volume=48 + i*4)

def build_breakdown(p):
    set_pattern(p, ROWS)
    put(p, 0, CH_CRASH, note="C-4", instrument=10, volume=48)
    for row, chord in [(0,'Dm'), (8,'Dm'), (16,'Am'), (24,'Am'), (32,'F'), (40,'F'), (48,'G'), (56,'G')]:
        pad_chord(p, row, chord, vol=44)
    arp_seq = ['Dm','Am','F','G']
    for i in range(16):
        row = i*4
        chord = arp_seq[(i//4) % 4]
        notes = chord_notes(chord, 1)
        put(p, row, CH_ARP, note=nn(notes[i % 3]), instrument=7, volume=56)
        put(p, row, CH_ARP_DUP, note=nn(notes[i % 3]), instrument=7, volume=48)
    bd_melody = [(0,'A-4'),(8,'C-5'),(16,'D-5'),(24,'C-5'),(32,'A-4'),(40,'G-4'),(48,'F-4'),(56,'G-4')]
    for row, n in bd_melody:
        put(p, row, CH_LEAD, note=n, instrument=2, volume=52)
        put(p, row, CH_LEAD_DUP, note=n, instrument=2, volume=52)
    for i, row in enumerate([0,8,16,24,32,40,48,56]):
        chord = arp_seq[(i//2) % 4]
        put(p, row, CH_BASS, note=nn(chord_notes(chord)[0]-12), instrument=1, volume=64 if i%2==0 else 52)

def build_buildup(p):
    set_pattern(p, ROWS)
    put(p, 0, CH_CRASH, note="C-4", instrument=10, volume=56)
    for i in range(16):
        row = i*4
        vol = 32 + i*2
        put(p, row, CH_SNARE, note="C-4", instrument=5, volume=min(vol, 64))
    for i in range(8):
        row = i*8
        put(p, row, CH_BASS, note=nn(nv("A-2")+i*2), instrument=1, volume=64)
        put(p, row, CH_LEAD, note=nn(nv("A-4")+i*2), instrument=2, volume=52)
        put(p, row, CH_LEAD_DUP, note=nn(nv("A-4")+i*2), instrument=2, volume=52)
    for row in range(0, ROWS, 8):
        put(p, row, CH_KICK, note="C-2", instrument=4, volume=64)
    for row in range(0, ROWS, 2):
        put(p, row, CH_HAT, note="C-6", instrument=6, volume=56)
    for row, chord in [(0,'Am'), (8,'Am'), (16,'Am'), (24,'Am'), (32,'G'), (40,'G'), (48,'G'), (56,'G')]:
        pad_chord(p, row, chord, vol=40)

def build_main_b(p, crash=False):
    set_pattern(p, ROWS)
    bass_seq = ['Am','F','C','G']
    for i in range(16):
        row = i*4
        chord = bass_seq[(i//4) % 4]
        root = chord_notes(chord)[0] - 12
        put(p, row, CH_BASS, note=nn(root), instrument=1, volume=64 if i%2==0 else 48)
    for row in range(0, ROWS, 8):
        put(p, row, CH_KICK, note="C-2", instrument=4, volume=64)
    for row in [8, 24, 40, 56]:
        put(p, row, CH_SNARE, note="C-4", instrument=5, volume=62)
    for row in range(0, ROWS, 4):
        put(p, row, CH_HAT, note="C-6", instrument=6, volume=56)
    melody = [
        (0,  'A-5'), (4,  'C-6'), (8,  'E-6'), (12, 'C-6'),
        (16, 'A-5'), (20, 'G-5'), (24, 'E-5'), (28, 'G-5'),
        (32, 'F-5'), (36, 'A-5'), (40, 'C-6'), (44, 'A-5'),
        (48, 'G-5'), (52, 'B-5'), (56, 'D-6'), (60, 'B-5'),
    ]
    for row, n in melody:
        put(p, row, CH_LEAD2, note=n, instrument=8, volume=64)
        put(p, row, CH_LEAD_DUP, note=n, instrument=8, volume=64)
    arp_seq = ['Am','F','C','G']
    for i in range(16):
        row = i*4
        chord = arp_seq[(i//4) % 4]
        notes = chord_notes(chord, 1)
        put(p, row, CH_ARP, note=nn(notes[i % 3]), instrument=7, volume=56)
        put(p, row, CH_ARP_DUP, note=nn(notes[i % 3]), instrument=7, volume=56)
    for row, chord in [(0,'Am'), (8,'Am'), (16,'F'), (24,'F'), (32,'C'), (40,'C'), (48,'G'), (56,'G')]:
        pad_chord(p, row, chord, vol=36)
    if crash:
        put(p, 0, CH_CRASH, note="C-4", instrument=10, volume=64)
    for i, row in enumerate([56, 58, 60, 62]):
        put(p, row, CH_SNARE, note="C-4", instrument=5, volume=48 + i*4)

def build_outro(p):
    set_pattern(p, ROWS)
    for row, chord in [(0,'Am'), (8,'Am'), (16,'F'), (24,'F'), (32,'C'), (40,'C'), (48,'Am'), (56,'Am')]:
        pad_chord(p, row, chord, vol=40)
    for row, chord in [(0,'Am'), (16,'F'), (32,'C'), (48,'Am')]:
        put(p, row, CH_PAD_DUP, note=nn(chord_notes(chord)[0]), instrument=3, volume=48)
    arp_seq = ['Am','F','C','Am']
    for i in range(16):
        row = i*4
        chord = arp_seq[(i//4) % 4]
        notes = chord_notes(chord, 1)
        put(p, row, CH_ARP, note=nn(notes[i % 3]), instrument=7, volume=48)
        put(p, row, CH_ARP_DUP, note=nn(notes[i % 3]), instrument=7, volume=48)
    for i, row in enumerate([0, 8, 16, 24, 32, 40, 48, 56]):
        chord = arp_seq[(i//2) % 4]
        put(p, row, CH_BASS, note=nn(chord_notes(chord)[0]-12), instrument=1, volume=64 if i%2==0 else 52)
    for row in range(0, ROWS, 8):
        put(p, row, CH_KICK, note="C-2", instrument=4, volume=64)
    for row in [16, 48]:
        put(p, row, CH_SNARE, note="C-4", instrument=5, volume=64)
    out_melody = [(0,'E-5'),(16,'D-5'),(32,'C-5'),(48,'A-4')]
    for row, n in out_melody:
        put(p, row, CH_LEAD, note=n, instrument=2, volume=52)
        put(p, row, CH_LEAD_DUP, note=n, instrument=2, volume=52)
    put(p, 0, CH_CRASH, note="C-4", instrument=10, volume=64)
    put(p, 52, CH_CRASH, note="C-4", instrument=10, volume=56)
    put(p, 52, CH_PAD1, note=nn(nv("A-3")), instrument=3, volume=48)
    put(p, 52, CH_PAD2, note=nn(nv("C-4")), instrument=3, volume=48)
    put(p, 52, CH_PAD3, note=nn(nv("E-4")), instrument=3, volume=48)
    put(p, 52, CH_BASS, note=nn(nv("A-2")), instrument=1, volume=64)
    all_ch = [CH_PAD1, CH_PAD2, CH_PAD3, CH_BASS, CH_ARP, CH_ARP_DUP, CH_HAT,
              CH_KICK, CH_SNARE, CH_CRASH, CH_LEAD, CH_LEAD_DUP, CH_PAD_DUP, CH_OHAT]
    # fade only the transient channels; keep the looped pad ringing
    transient_ch = [CH_ARP, CH_ARP_DUP, CH_HAT, CH_KICK, CH_SNARE, CH_CRASH,
                    CH_LEAD, CH_LEAD_DUP, CH_OHAT, CH_BASS]
    for i, row in enumerate([54, 55, 56]):
        v = 0x50 - (i+1)*0x10
        for ch in transient_ch:
            put(p, row, ch, volume=v)
    # at row 62, cut the transients; keep pad
    for ch in transient_ch:
        put(p, 62, ch, effect=0x0C, param=0x00)
    # at the very last row, cut everything including pad for a clean loop seam
    for ch in all_ch:
        put(p, 63, ch, effect=0x0C, param=0x00)

def build():
    new_module(NCH, "Keygen Cracktro")
    specs = [
        (1, make_bass, "C-2", 0.55, 128),
        (2, make_lead, "C-4", 0.55, 100),
        (3, make_pad, "C-3", 1.0, 128),
        (4, make_kick, "C-2", 0.28, 128),
        (5, make_snare, "C-4", 0.16, 128),
        (6, make_hat, "C-6", 0.05, 160),
        (7, make_arp, "C-4", 0.22, 190),
        (8, make_lead2, "C-4", 0.50, 110),
        (9, make_sub, "C-2", 0.55, 128),
        (10, make_crash, "C-4", 0.9, 128),
        (11, lambda f,nv_,dur: make_hat(f,nv_,dur,open_=True), "C-6", 0.18, 170),
    ]
    for idx, fn, home, dur, pan in specs:
        nvv = nv(home); f0 = freq_of_note(nvv)
        x, rel, nm = fn(f0, nvv, dur)
        if idx == 3:  # pad: loop it so chords sustain
            make_sample(idx, 0, x, nm, relative_note=rel, panning=pan, volume=64,
                        loop=True, loop_start=0, loop_length=len(x))
        else:
            make_sample(idx, 0, x, nm, relative_note=rel, panning=pan, volume=64)
    build_intro(0); build_intro(1, full=True)
    build_main(2, crash=True); build_main(3, crash=True)
    build_breakdown(4); build_buildup(5)
    build_main_b(6, crash=True); build_main_b(7, crash=True)
    build_outro(8)
    NPAT = 9
    set_song(name="Keygen Cracktro", bpm=BPM, speed=SPEED, length=NPAT, loop_start=0)
    for i in range(NPAT): set_order(i, i)
    return NPAT

if __name__ == '__main__':
    npats = build()
    save('/workspace/work/final.xm')
    print("saved, patterns:", npats)
    print("info:", call('module_info', {}))
