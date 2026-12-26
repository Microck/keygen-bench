import sys, json, subprocess, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

# Add a second lead instrument (same sample, panned left) for doubling/echo.
# We'll handle it manually in the build calls because common.INSTRUMENTS doesn't include it.
LEAD2_INST = 22

CH_KICK, CH_SNARE, CH_HAT, CH_PERC, CH_SH, CH_BASS, CH_ARP, CH_LEAD, CH_PAD1, CH_PAD2, CH_PAD3, CH_STAB, CH_FX, CH_LEAD2, CH_CLAP, CH_SPARE = range(16)

# Global mix multiplier (tune after measuring render peak)
MIX = 0.73

# Chord definitions: bass sounding root MIDI, pad notes (sounding), arp high/low sequences (sounding), stab instrument key
CHORDS = {
    'Am': dict(bass=45, pad=[57, 60, 64], stab='stabAm',
               arp_high=[69,72,76,81,84,88,84,81, 76,81,84,88,84,81,76,72],
               arp_low =[57,60,64,69,72,76,72,69, 64,69,72,76,72,69,64,60]),
    'F':  dict(bass=41, pad=[53, 57, 60], stab='stabF',
               arp_high=[65,69,72,77,81,84,81,77, 72,77,81,84,81,77,72,69],
               arp_low =[53,57,60,65,69,72,69,65, 60,65,69,72,69,65,60,57]),
    'C':  dict(bass=48, pad=[60, 64, 67], stab='stabC',
               arp_high=[72,76,79,84,88,91,88,84, 79,84,88,91,88,84,79,76],
               arp_low =[60,64,67,72,76,79,76,72, 67,72,76,79,76,72,67,64]),
    'G':  dict(bass=43, pad=[55, 59, 62], stab='stabG',
               arp_high=[67,71,74,79,83,86,83,79, 74,79,83,86,83,79,74,71],
               arp_low =[55,59,62,67,71,74,71,67, 62,67,71,74,71,67,62,59]),
    'Dm': dict(bass=50, pad=[50, 53, 57], stab='stabDm',
               arp_high=[62,65,69,74,77,81,77,74, 69,74,77,81,77,74,69,65],
               arp_low =[50,53,57,62,65,69,65,62, 57,62,65,69,65,62,57,53]),
    'E':  dict(bass=40, pad=[52, 56, 59], stab='stabE',
               arp_high=[64,68,71,76,80,83,80,76, 71,76,80,83,80,76,71,68],
               arp_low =[52,56,59,64,68,71,68,64, 59,64,68,71,68,64,59,56]),
}

PROG_A = ['Am','F','C','G']
PROG_B1 = ['F','G','Am','Am']
PROG_B2 = ['F','G','E','E']

# ---------------- melodies (sounding MIDI) ----------------
# event = (bar, row_in_bar, midi, length_rows, base_volume)
MEL_A1 = [
 (0, 0, 76, 4, 24), (0, 4, 81, 2, 24), (0, 6, 79, 2, 24), (0, 8, 76, 4, 24), (0, 12, 72, 2, 24), (0, 14, 74, 2, 24),
 (1, 0, 77, 4, 24), (1, 4, 81, 2, 24), (1, 6, 79, 2, 24), (1, 8, 77, 4, 24), (1, 12, 76, 2, 24), (1, 14, 72, 2, 24),
 (2, 0, 76, 4, 24), (2, 4, 79, 2, 24), (2, 6, 77, 2, 24), (2, 8, 76, 4, 24), (2, 12, 74, 2, 24), (2, 14, 72, 2, 24),
 (3, 0, 74, 4, 24), (3, 4, 79, 2, 24), (3, 6, 77, 2, 24), (3, 8, 76, 2, 24), (3, 10, 74, 2, 24), (3, 12, 71, 4, 24),
]
MEL_A2 = [
 (0, 0, 81, 4, 24), (0, 4, 79, 2, 24), (0, 6, 76, 2, 24), (0, 8, 72, 2, 24), (0, 10, 76, 2, 24), (0, 12, 81, 4, 24),
 (1, 0, 81, 4, 24), (1, 4, 79, 2, 24), (1, 6, 77, 2, 24), (1, 8, 72, 2, 24), (1, 10, 77, 2, 24), (1, 12, 81, 4, 24),
 (2, 0, 79, 4, 24), (2, 4, 76, 2, 24), (2, 6, 79, 2, 24), (2, 8, 84, 4, 24), (2, 12, 83, 2, 24), (2, 14, 79, 2, 24),
 (3, 0, 81, 2, 24), (3, 2, 79, 2, 24), (3, 4, 74, 4, 24), (3, 8, 71, 2, 24), (3, 10, 74, 2, 24), (3, 12, 79, 4, 24),
]
# A2 with a 16th pickup run at the very end to drive into the next pattern
MEL_A2B = MEL_A2[:-1] + [(3, 12, 79, 2, 24), (3, 14, 81, 1, 24), (3, 15, 83, 1, 24)]
MEL_B1 = [
 (0, 0, 72, 4, 25), (0, 4, 77, 4, 25), (0, 8, 81, 4, 25), (0, 12, 79, 2, 25), (0, 14, 77, 2, 25),
 (1, 0, 74, 4, 25), (1, 4, 79, 4, 25), (1, 8, 83, 4, 25), (1, 12, 81, 2, 25), (1, 14, 79, 2, 25),
 (2, 0, 76, 4, 25), (2, 4, 81, 4, 25), (2, 8, 84, 4, 25), (2, 12, 83, 2, 25), (2, 14, 81, 2, 25),
 (3, 0, 76, 2, 25), (3, 2, 81, 2, 25), (3, 4, 79, 2, 25), (3, 6, 76, 2, 25), (3, 8, 74, 2, 25), (3, 10, 76, 2, 25), (3, 12, 81, 4, 25),
]
MEL_B2 = [
 (0, 0, 81, 2, 25), (0, 2, 79, 2, 25), (0, 4, 77, 4, 25), (0, 8, 72, 2, 25), (0, 10, 77, 2, 25), (0, 12, 81, 4, 25),
 (1, 0, 83, 2, 25), (1, 2, 81, 2, 25), (1, 4, 79, 4, 25), (1, 8, 74, 2, 25), (1, 10, 79, 2, 25), (1, 12, 83, 4, 25),
 (2, 0, 80, 4, 25), (2, 4, 83, 4, 25), (2, 8, 88, 4, 25), (2, 12, 86, 2, 25), (2, 14, 83, 2, 25),
 (3, 0, 80, 2, 25), (3, 2, 83, 2, 25), (3, 4, 76, 4, 25), (3, 8, 71, 2, 25), (3, 10, 74, 2, 25), (3, 12, 76, 4, 25),
]
# breakdown slow melody (8 rows each)
MEL_BRK1 = [
 (0, 0, 76, 8, 22), (0, 8, 81, 8, 22),
 (1, 0, 77, 8, 22), (1, 8, 81, 8, 22),
 (2, 0, 79, 8, 22), (2, 8, 76, 8, 22),
 (3, 0, 74, 8, 22), (3, 8, 71, 8, 22),
]
MEL_BRK2 = [
 (0, 0, 72, 8, 22), (0, 8, 76, 8, 22),
 (1, 0, 77, 8, 22), (1, 8, 79, 8, 22),
 (2, 0, 76, 8, 22), (2, 8, 79, 8, 22),
 (3, 0, 74, 8, 22), (3, 8, 76, 8, 22),
]

def add_lead(p, events, vol_scale=1.0, double=False, double_vol=0.42, vibrato=True, echo=False,
             echo_rows=4, echo_vol=0.38, inst='lead', ch=CH_LEAD):
    """Place a monophonic melody and optional doubling/echo on CH_LEAD2."""
    # sort by absolute row
    abs_events = sorted([(bar*16 + r, m, l, v*vol_scale) for (bar, r, m, l, v) in events])
    for i, (row, midi, length, v) in enumerate(abs_events):
        eff = 4 if (vibrato and length >= 4) else None
        ep = 0x24 if eff == 4 else None
        p.note(row, ch, sounding_note(midi, ROOT['lead']), INST[inst], v, effect=eff, effect_param=ep)
        # gap note-off
        next_row = abs_events[i+1][0] if i+1 < len(abs_events) else 64
        end = row + length
        if end < next_row and end < 64:
            p.off(end, ch)
        if double:
            p.note(row, CH_LEAD2, sounding_note(midi, ROOT['lead']), LEAD2_INST, v * double_vol)
            if end < next_row and end < 64:
                p.off(end, CH_LEAD2)
    if echo:
        # echo channel: create delayed monophonic sequence from original events
        ev = []
        for (bar, r, m, l, v) in events:
            row = bar*16 + r + echo_rows
            if row < 64:
                ev.append((row, m, l, v*vol_scale*echo_vol))
        ev.sort()
        for i, (row, midi, length, v) in enumerate(ev):
            p.note(row, CH_LEAD2, sounding_note(midi, ROOT['lead']), LEAD2_INST, v)
            next_row = ev[i+1][0] if i+1 < len(ev) else 64
            end = row + length
            if end < next_row and end < 64:
                p.off(end, CH_LEAD2)

def add_pad(p, bar, chord, vol=16, scale=1.0):
    notes = CHORDS[chord]['pad']
    b = bar*16
    for ch, m, key in [(CH_PAD1, notes[0], 'padL'), (CH_PAD2, notes[1], 'padC'), (CH_PAD3, notes[2], 'padR')]:
        p.note(b, ch, sounding_note(m, ROOT[key]), INST[key], vol*scale)

def add_arp(p, bar, chord, style='high', vol=22, scale=1.0, density='16', accent=1.15):
    seq = CHORDS[chord]['arp_' + style]
    b = bar*16
    if density == '16':
        steps = list(range(16))
    elif density == '8':
        steps = list(range(0,16,2))
    elif density == 'off8':
        steps = [2,6,10,14]
    else:
        steps = list(range(16))
    for r in steps:
        m = seq[r]
        v = vol * (accent if r % 4 == 0 else 1.0)
        pan = 50 if (((b + r) // 2) % 2 == 0) else 206
        p.note(b+r, CH_ARP, sounding_note(m, ROOT['arp']), INST['arp'], v*scale, effect=8, effect_param=pan)

def add_bass_A(p, bar, chord, scale=1.0):
    root = CHORDS[chord]['bass']
    b = bar*16
    # 8th-note groove with octave/fifth jumps
    seq = [(0,0,20),(2,0,16),(4,12,18),(6,0,16),(8,0,20),(10,12,18),(12,0,17),(14,7,18),(15,12,14)]
    for (r, off, v) in seq:
        p.note(b+r, CH_BASS, sounding_note(root+off, ROOT['bass']), INST['bass'], v*scale)

def add_bass_B(p, bar, chord, scale=1.0, vol=1.0):
    root = CHORDS[chord]['bass']
    b = bar*16
    # 16th rolling pattern
    offs = [0,0,12,0, 0,0,12,0, 0,0,12,0, 0,7,12,7]
    for r, off in enumerate(offs):
        if r % 4 == 0:
            v = 19
        elif r % 2 == 0:
            v = 16
        else:
            v = 13
        p.note(b+r, CH_BASS, sounding_note(root+off, ROOT['bass']), INST['bass'], v*vol*scale)

def add_bass_break(p, bar, chord, scale=1.0):
    root = CHORDS[chord]['bass']
    b = bar*16
    # slow pulsing 8th notes at low volume
    for r in range(0, 16, 4):
        p.note(b+r, CH_BASS, sounding_note(root, ROOT['bass']), INST['bass'], 14*scale)

def add_bass_build(p, bar, chord, scale=1.0, level=1.0):
    root = CHORDS[chord]['bass']
    b = bar*16
    if bar < 2:
        # 8th notes with rising volume
        for i, r in enumerate(range(0,16,2)):
            v = (12 + i*1.3) * level
            p.note(b+r, CH_BASS, sounding_note(root, ROOT['bass']), INST['bass'], v*scale)
    else:
        # 16th rolling pattern, rising energy
        offs = [0,0,12,0, 0,0,12,0, 0,0,12,0, 0,7,12,7]
        for i, off in enumerate(offs):
            v = (13 + i*0.5) * level
            p.note(b+i, CH_BASS, sounding_note(root+off, ROOT['bass']), INST['bass'], v*scale)

def add_stabs(p, bar, chord, rhythm='light', scale=1.0):
    inst = INST[CHORDS[chord]['stab']]
    b = bar*16
    if rhythm == 'light':
        pat = [(6, 28), (14, 25)]
    elif rhythm == 'med':
        pat = [(0, 31), (6, 28), (10, 26), (14, 28)]
    elif rhythm == 'busy':
        pat = [(0, 31), (3, 25), (6, 28), (8, 29), (11, 25), (14, 28)]
    else:
        return
    for r, v in pat:
        p.note(b+r, CH_STAB, ft_note_string(49), inst, v*scale)

def add_drums(p, bar, style, scale=1.0):
    b = bar*16
    c4 = ft_note_string(49)
    if style in ('A', 'Avar', 'Aprime'):
        kick_steps = [0,4,8,12]
        if bar in (1,3): kick_steps += [10]
        if style == 'Avar' and bar == 3: kick_steps += [14]
        if style == 'Aprime': kick_steps += [10]
        if style == 'Aprime' and bar == 3: kick_steps += [14]
        for r in kick_steps:
            p.note(b+r, CH_KICK, c4, INST['kick'], 24*scale)
        snare_steps = [4,12]
        if style in ('Avar','Aprime') and bar == 3: snare_steps += [15]
        for r in snare_steps:
            p.note(b+r, CH_SNARE, c4, INST['snare'], 37*scale)
        clap_v = 15 if style == 'A' else (16 if style == 'Avar' else 18)
        for r in [4,12]:
            p.note(b+r, CH_CLAP, c4, INST['clap'], clap_v*scale)
        for r in range(16):
            if r % 4 == 2: v = 29
            elif r % 2 == 0: v = 25
            else: v = 21
            p.note(b+r, CH_HAT, c4, INST['hat'], v*scale)
        for r in [2,6,10,14]:
            p.note(b+r, CH_PERC, c4, INST['openhat'], 24*scale)
        if style == 'Aprime':
            for r in range(0,16,2):
                pan = 70 if (((b + r) // 2) % 2 == 0) else 190
                p.note(b+r, CH_SH, c4, INST['shaker'], 22*scale, effect=8, effect_param=pan)
    elif style in ('B', 'Bvar'):
        kick_steps = [0,4,8,12]
        if style == 'Bvar' and bar in (1,3): kick_steps += [14]
        for r in kick_steps:
            p.note(b+r, CH_KICK, c4, INST['kick'], 24*scale)
        snare_steps = [4,12]
        if style == 'Bvar' and bar == 3: snare_steps += [14,15]
        for r in snare_steps:
            p.note(b+r, CH_SNARE, c4, INST['snare'], 37*scale)
        clap_v = 17 if style == 'B' else 19
        for r in [4,12]:
            p.note(b+r, CH_CLAP, c4, INST['clap'], clap_v*scale)
        for r in range(16):
            if r % 4 == 2: v = 29
            elif r % 2 == 0: v = 24
            else: v = 20
            p.note(b+r, CH_HAT, c4, INST['hat'], v*scale)
        for r in [2,6,10,14]:
            p.note(b+r, CH_PERC, c4, INST['openhat'], 24*scale)
        for r in range(0,16,2):
            pan = 70 if (((b + r) // 2) % 2 == 0) else 190
            p.note(b+r, CH_SH, c4, INST['shaker'], 21*scale, effect=8, effect_param=pan)
    elif style == 'break1':
        # no kick, soft hats and shaker, maybe soft snare on 12
        for r in range(0,16,2):
            p.note(b+r, CH_HAT, c4, INST['hat'], 17*scale)
        for r in [2,6,10,14]:
            p.note(b+r, CH_PERC, c4, INST['openhat'], 17*scale)
        for r in range(0,16,2):
            pan = 70 if (((b + r) // 2) % 2 == 0) else 190
            p.note(b+r, CH_SH, c4, INST['shaker'], 17*scale, effect=8, effect_param=pan)
    elif style == 'build':
        kick_steps = [0,4,8,12]
        for r in kick_steps:
            p.note(b+r, CH_KICK, c4, INST['kick'], 23*scale)
        for r in range(16):
            v = 26 if r%4==2 else (22 if r%2==0 else 17)
            p.note(b+r, CH_HAT, c4, INST['hat'], v*scale)
        for r in [2,6,10,14]:
            p.note(b+r, CH_PERC, c4, INST['openhat'], 22*scale)
        # snare on 2 & 4, plus build roll in later bars handled by add_fill
        for r in [4,12]:
            p.note(b+r, CH_SNARE, c4, INST['snare'], 34*scale)
        if bar == 2:
            for r, v in [(8, 17), (10, 19), (12, 21), (14, 23)]:
                p.note(b+r, CH_SNARE, c4, INST['snare'], v*scale)
        for r in [4,12]:
            p.note(b+r, CH_CLAP, c4, INST['clap'], 16*scale)
        for r in range(0,16,2):
            pan = 70 if (((b + r) // 2) % 2 == 0) else 190
            p.note(b+r, CH_SH, c4, INST['shaker'], 21*scale, effect=8, effect_param=pan)

def add_fill(p, bar, scale=1.0, intensity=1.0):
    """Tom/snare fill over the last half of the bar (rows 8..15)."""
    b = bar*16
    # use snare sample pitched down for toms, rising volumes
    seq = [(8, 49, 23), (9, 49, 25), (10, 49, 27), (11, 46, 28),
           (12, 46, 31), (13, 44, 33), (14, 42, 35), (15, 40, 37)]
    for i, (r, note, v) in enumerate(seq):
        p.note(b+r, CH_SNARE, ft_note_string(note), INST['snare'], v*scale*intensity)

def add_crash(p, row, scale=1.0, vol=22, inst='crash'):
    p.note(row, CH_FX, ft_note_string(49), INST[inst], vol*scale)

def add_riser(p, row, scale=1.0, vol=20):
    p.note(row, CH_FX, ft_note_string(49), INST['riser'], vol*scale)

# ---------------- pattern builders ----------------
def build_pattern(idx, prog, drums_style, bass_style, arp_style, arp_density, pad_vol,
                  lead_events, lead_scale=1.0, lead_double=False, lead_echo=False,
                  stab_rhythm='light', stab_scale=1.0, fill_bar=None, fill_intensity=1.0,
                  crash_row0=False, extra_crash=None, riser_row=None, revcrash_row=None, arp_vol=20):
    p = Pattern(16, 64)
    for bar in range(4):
        chord = prog[bar]
        add_drums(p, bar, drums_style, scale=MIX)
        add_pad(p, bar, chord, vol=pad_vol, scale=MIX)
        add_arp(p, bar, chord, style=arp_style, vol=arp_vol*1.1, scale=MIX, density=arp_density)
        if bass_style == 'A':
            add_bass_A(p, bar, chord, scale=MIX)
        elif bass_style == 'B':
            add_bass_B(p, bar, chord, scale=MIX)
        elif bass_style == 'break':
            add_bass_break(p, bar, chord, scale=MIX)
        elif bass_style == 'build':
            add_bass_build(p, bar, chord, scale=MIX, level=0.7 + 0.1*bar)
        if stab_rhythm:
            add_stabs(p, bar, chord, rhythm=stab_rhythm, scale=MIX)
    if fill_bar is not None:
        add_fill(p, fill_bar, scale=MIX, intensity=fill_intensity)
    if lead_events is not None:
        add_lead(p, lead_events, vol_scale=lead_scale*MIX, double=lead_double, echo=lead_echo)
    if crash_row0:
        add_crash(p, 0, scale=MIX)
    if extra_crash is not None:
        for row, vol in extra_crash:
            add_crash(p, row, scale=MIX, vol=vol)
    if riser_row is not None:
        add_riser(p, riser_row, scale=MIX)
    if revcrash_row is not None:
        add_crash(p, revcrash_row, scale=MIX, vol=22, inst='revcrash')
    return p

def make_patterns():
    patterns = []
    # P0: A main, A1
    patterns.append(build_pattern(0, PROG_A, 'A', 'A', 'high', '16', 9, MEL_A1,
                                  stab_rhythm='light', crash_row0=True))
    # P1: A main, A2
    patterns.append(build_pattern(1, PROG_A, 'A', 'A', 'high', '16', 9, MEL_A2,
                                  stab_rhythm='light'))
    # P2: A variation, A1
    patterns.append(build_pattern(2, PROG_A, 'Avar', 'A', 'high', '16', 9, MEL_A1,
                                  stab_rhythm='med'))
    # P3: A variation, A2B, fill, revcrash into B
    patterns.append(build_pattern(3, PROG_A, 'Avar', 'A', 'high', '16', 9, MEL_A2B,
                                  stab_rhythm='med', fill_bar=3, fill_intensity=1.0,
                                  revcrash_row=46))
    # P4: B1
    patterns.append(build_pattern(4, PROG_B1, 'B', 'B', 'high', '16', 10, MEL_B1,
                                  stab_rhythm='med', crash_row0=True))
    # P5: B2
    patterns.append(build_pattern(5, PROG_B2, 'B', 'B', 'high', '16', 10, MEL_B2,
                                  stab_rhythm='med'))
    # P6: B1 variation, double
    patterns.append(build_pattern(6, PROG_B1, 'Bvar', 'B', 'high', '16', 10, MEL_B1,
                                  lead_double=True, stab_rhythm='busy'))
    # P7: B2 variation, double, fill, riser into A'
    patterns.append(build_pattern(7, PROG_B2, 'Bvar', 'B', 'high', '16', 10, MEL_B2,
                                  lead_double=True, stab_rhythm='busy', fill_bar=3,
                                  riser_row=44))
    # P8: A' A1 + double
    patterns.append(build_pattern(8, PROG_A, 'Aprime', 'B', 'high', '16', 10, MEL_A1,
                                  lead_double=True, stab_rhythm='med', crash_row0=True))
    # P9: A' A2 + double
    patterns.append(build_pattern(9, PROG_A, 'Aprime', 'B', 'high', '16', 10, MEL_A2,
                                  lead_double=True, stab_rhythm='med'))
    # P10: A' A1 + double + busy stabs
    patterns.append(build_pattern(10, PROG_A, 'Aprime', 'B', 'high', '16', 10, MEL_A1,
                                  lead_double=True, stab_rhythm='busy'))
    # P11: A' A2B + double + fill + revcrash into breakdown
    patterns.append(build_pattern(11, PROG_A, 'Aprime', 'B', 'high', '16', 10, MEL_A2B,
                                  lead_double=True, stab_rhythm='busy', fill_bar=3,
                                  revcrash_row=46))
    # P12: breakdown 1 (no kick), slow melody, low arp, high pad, echo
    patterns.append(build_pattern(12, PROG_A, 'break1', 'break', 'high', '8', 17, MEL_BRK1,
                                  lead_scale=0.95, lead_echo=True, stab_rhythm=None, arp_vol=15))
    # P13: breakdown/build 2, kick returns, rising bass, slow melody, riser into return
    patterns.append(build_pattern(13, PROG_A, 'build', 'build', 'high', '16', 17, MEL_BRK2,
                                  lead_scale=1.0, lead_echo=True, stab_rhythm=None, arp_vol=16,
                                  fill_bar=3, fill_intensity=0.9, riser_row=44))
    # P14: return A1 + double
    patterns.append(build_pattern(14, PROG_A, 'A', 'A', 'high', '16', 10, MEL_A1,
                                  lead_double=True, stab_rhythm='med', crash_row0=True))
    # P15: return A2B + double + fill + revcrash to loop
    patterns.append(build_pattern(15, PROG_A, 'Avar', 'A', 'high', '16', 10, MEL_A2B,
                                  lead_double=True, stab_rhythm='med', fill_bar=3,
                                  revcrash_row=46))
    return patterns


def main():
    calls = [{'name': 'module_new', 'arguments': {'channels': 16, 'name': 'KEYGEN DREAM'}}]
    calls += build_sample_calls()
    # extra lead instrument (lead2) using lead.wav, panned left
    calls.append({'name': 'sample_load', 'arguments': {'path': str(Path(__file__).resolve().parent / 'samples' / 'lead.wav'), 'instrument': LEAD2_INST, 'sample': 0}})
    calls.append({'name': 'sample_set', 'arguments': {'instrument': LEAD2_INST, 'sample': 0, 'name': 'LEAD 2',
                                                       'volume': 64, 'panning': 170, 'finetune': 120, 'flags': 0x11,
                                                       'loop_start': 700, 'loop_length': 22050}})
    calls.append({'name': 'instrument_set', 'arguments': {'instrument': LEAD2_INST, 'name': 'LEAD 2'}})

    patterns = make_patterns()

    # song / orders / pattern lengths
    calls.append({'name': 'song_set', 'arguments': {'bpm': 150, 'speed': 6, 'length': len(patterns), 'loop_start': 0}})
    for i in range(len(patterns)):
        calls.append({'name': 'order_set', 'arguments': {'position': i, 'pattern': i}})
        calls.append({'name': 'pattern_set_length', 'arguments': {'pattern': i, 'rows': 64}})
    for i, p in enumerate(patterns):
        calls += p.calls(i)

    write_batch(str(Path(__file__).resolve().parent / 'compose_batch.json'), calls)
    print('patterns', len(patterns), 'total calls', len(calls))

if __name__ == '__main__':
    main()
