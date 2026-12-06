# Skeleton Key - an original keygen tune

`tune.xm` is a real FastTracker II module: 10 channels, 10 patterns of 64 rows,
18 instruments (one 16-bit sample each), 140 BPM / speed 6 (16th-note rows),
D minor, 68.5 s from the start, then it loops from the end of pattern 9 back to
the restart position (pattern 1, the main theme) - 61.7 s per loop.

    order:  intro | A1 A2 A3 | break | B1 B2 | C1 C2 | outro  -> (loop) A1 ...

`preview.wav` is one pass rendered by the tracker engine (44.1 kHz, 16-bit).

Everything was made for this tune:

* `synth.py`  - all sound material, synthesised from oscillators, noise, FM and
  filters (kick, snare, clap, hats, crash, tom, bass, lead, chip arps, pad,
  bell, riser, sub drop, reverse cymbal, sub bass). No external samples.
* `song.py`   - the composition (melodies, chords, drum patterns, arrangement),
  the instrument/envelope setup and the module assembly.
* `xm.py`     - the .XM writer (patterns, instruments, delta-coded samples).
* `xmread.py` - an independent reader used to verify the written file.
* `analyze.py`, `verify.py`, `groups.py`, `bench.py` - render checks: levels,
  clipping, spectrum, per-instrument-group loudness and row-by-row pitch
  verification of lead, bass, arps, bells and pad against the pattern data.
* `build.sh`  - `sh build.sh` regenerates `../tune.xm`.

The tempo is also stated with Fxx on the first row of every pattern, so the
module plays at the intended speed regardless of which of the two header
conventions for BPM/speed a player follows.
