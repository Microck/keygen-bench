# NEON CIRCUIT — an original keygen tune

FastTracker II module (`.xm`): 14 channels, 13 instruments, 15 patterns,
150 BPM / speed 6 (one pattern row = one 16th note), 832 rows ≈ 83 s,
A minor, loop start = order 0 so the module repeats cleanly.

## Structure (16 rows = 1 bar)

| # | pattern | bars | content |
|---|---------|------|---------|
| 0 | hook     | 2 | kick/hats + pulse arp + pad, crash, riser into the drop |
| 1 | mainA    | 4 | full drive: kick/snare/hats/clap, 16th bass, arp, lead, fill |
| 2 | mainB    | 4 | same groove, bass + lead variations |
| 3 | mainC    | 4 | + chord stabs, 4th motif |
| 4 | break    | 4 | drums out: Dm–Am–F–E, pad + arp + stabs |
| 5 | build    | 2 | E dominant, noise riser, snare roll |
| 6-8| climax1-3| 12| biggest section: 16th hats, octave-down harmony line |
| 9-10| mid, mid2| 8 | groove returns, stabs, fills |
| 11-12| break2, build2| 6| second breakdown + roll |
| 13 | final    | 4 | loudest pass, harmony line |
| 14 | outro    | 2 | fill + crash that rings across the loop point back into the hook |

Harmony: Am–Am–F–G / Am–Am–F–E vamps (A minor, with E major as the dominant
pull before each drop). Bass plays driving 16ths with octave/fifth jumps,
the arp cycles chord tones, and five lead motifs rotate through the sections.

## Instruments

One sample per instrument, no envelopes and no note→sample mapping in this
build, so every sound is shaped inside the sample data itself:

kick (pitch-swept sine + click, soft-clipped), snare (noise + tone),
closed/open hat (band-shaped noise), clap, crash, noise riser,
bass (saw + sub + octave, tanh crunch), lead (detuned saw, band-limited),
arp (25% pulse), pad (3 detuned saws, slow attack), minor-triad stab,
power-chord stab.

All sample roots are 261.63 Hz (C4), so the engine's note→pitch transposition
keeps every instrument in tune at every note.

## Files

- `tune.xm` — the module (the submission)
- `preview.wav` — 44.1 kHz / 16-bit stereo render at amp 32
- `sgen.py` — generates the 13 samples into `samples/` (NumPy only)
- `build.py` — composes the arrangement and writes `tune.xm` via the FT2 MCP tools

Rebuild: `python3 sgen.py && python3 build.py`
