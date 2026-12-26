# Crimson Register — keygen tune (FastTracker II .XM)

`tune.xm` — original module, 12 channels, 8 patterns x 64 rows, 160 BPM, speed 6
(one pattern = 4 bars of 4/4 = 6.0 s, total loop = 48.0 s, order 0..7, restart 0).

`tune_preview.wav` — 48 s preview rendered from `tune.xm` with the FT2 renderer
(44.1 kHz / 16-bit, amp 16 -> peak ~28.2 k, no clipping).

## Music
* Key: D minor.  Form: intro (build) | A | A' | B | B' | breakdown | A'' | A'''
  * A sections: Dm | Bb | F | C
  * B sections: Gm | Bb | C | A (V)
  * breakdown:  Dm | Bb | F | A
  * last bar of A''' ends on A major and resolves back into the intro (seamless loop)
* 160 BPM, 16th-note arpeggios, 4-on-the-floor kick + backbeat snare + 16th hats,
  octave-jumping chip bass, 25 % pulse lead with vibrato, dotted-8th delay echoes,
  off-beat pluck stabs, triangle pad, chip-arpeggio chords in the breakdown,
  noise riser into each new section.

## Channels
0 kick · 1 snare · 2 hats (closed/open) · 3 bass · 4 lead · 5 arp (16ths)
6 arp / chip-arpeggio · 7 crash + riser · 8 off-beat pluck stabs · 9 pad
10 lead echo (3 rows) · 11 lead echo (6 rows)

## Instruments (all samples synthesised from scratch with NumPy)
LEAD25, ARP125, BASS, PADTRI (single-cycle looped waves, 32 samples = C-4 at
note 49), LEAD50, KICK, SNARE, HAT, OPENHAT, CRASH, PLUCK, RISER.

## Sources (`src/`)
* `xmwrite.py` — minimal .XM writer (patterns, instruments, delta-coded samples)
* `sounds.py`  — oscillator / drum / fx sample synthesis
* `compose.py` — pattern helpers (drums, bass, arps, leads, chip arps, echo)
* `song.py`    — the actual score; `python3 song.py` rebuilds `tune.xm`
* `verify.py`  — harmonic checker (chord/scale membership of every note)
* `measure.py` — renders each channel solo through FT2 to check the mix balance
