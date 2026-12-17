import sys, os
sys.path.insert(0,'/workspace/work')
from xmwrite import Sample, Instrument, Pattern, write_xm, midi_to_note
import numpy as np

SAMPLES_DIR = '/workspace/work/samples3'

# instrument id -> (name, sample file, volume, pan, relnote)
INSTRUMENTS = [
 (1,  "Kick",      "kick",      34, 128,   0),
 (2,  "Snare",     "snare",     48, 128,   0),
 (3,  "Hat",       "hat",       54, 200,   0),
 (4,  "OpenHat",   "ohat",      46, 200,   0),
 (5,  "Clap",      "clap",      50, 150,   0),
 (6,  "BassSaw",   "bass_saw",  22, 128,   0),
 (7,  "SubBass",   "sub",       18, 128,   0),
 (8,  "Pluck",     "pluck",     50, 90,    0),
 (9,  "Lead",      "lead",      48, 128,   0),
 (10, "Pad",       "pad",       40, 128,   0),
 (11, "Stab",      "stab",      46, 128,   0),
 (12, "Bell",      "bell",      42, 180, -24),
 (13, "Riser",     "riser",     44, 128,   0),
 (14, "Impact",    "impact",    30, 128,   0),
 (15, "Wood",      "wood",      34, 80,    0),
 (16, "Tom",       "tom",       44, 170,   0),
 (17, "SineLead",  "sinelead",  48, 128,   0),
 (18, "Brass",     "brass",     46, 128,   0),
 (19, "Square",    "square",    42, 128,   0),
 (20, "Downlifter","downlifter",48, 128,   0),
]

def build_instruments():
    ins = []
    for (iid, name, fn, vol, pan, rel) in INSTRUMENTS:
        pcm = np.load(f'{SAMPLES_DIR}/{fn}.npy')
        ins.append(Instrument(name, [Sample(fn, pcm, len(pcm), volume=vol, pan=pan, relnote=rel, flags=0)]))
    return ins

if __name__ == "__main__":
    ins = build_instruments()
    print("instruments:", len(ins))
    print("total sample bytes:", sum(len(s.pcm) for i in ins for s in i.samples))
