# offline activation

Original keygen tune, FastTracker II module. 32 channels, 24 patterns, 150 BPM, speed 6, 2:33.6 per pass.
Restart position is 0: the last bar turns B minor into E7, which resolves into the A minor of the first pattern.

| pos   | bars  | section |
|-------|-------|---------|
| 0-1   | 1-8   | intro: filtered riff, 8-bit kit, bell plays the chorus melody over the theme's chords |
| 2-5   | 9-24  | theme A, Am C G D/F# F C/E Dm7 E7 (falling bass), twin lead in the last four bars |
| 6-7   | 25-32 | theme B, half time, bass climbs a full octave scale |
| 8-11  | 33-48 | chorus |
| 12-13 | 49-56 | break: chorus melody at half speed, reharmonised |
| 14-15 | 57-64 | fake drop: theme A on an 8-bit kit |
| 16-19 | 65-80 | solo round the circle of fifths, Am -> Em -> Bm |
| 20-23 | 81-96 | last chorus a tone up, turnaround |

- `tune.xm` - the module (editable, every sound is an instrument, every note is in the patterns)
- `preview.wav` - one pass, rendered by FT2 at its default amplification
- `src/` - everything that made it: `python3 build.py` needs NumPy and the `ft2` command; it synthesises the
  samples (`synth.py`, `insts.py`), writes the score (`song.py`, `dsl.py`) and packs the XM (`xmlib.py`)
