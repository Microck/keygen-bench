# KEYFORGE

An original keygen-style techno loop (A minor, 140 BPM, 8 channels), built
with FastTracker II tools from synthesized samples.

## Structure
- 3 patterns (32 rows / 4 bars each), played in order [P0 Main A, P1 Main B, P2 Break] with loop_start=0.
- Key: A minor - Chord progression: Am -> F -> C -> G (1 bar per chord)
- Voices (8 channels):
  - ch0 lead (A-4 lead, native 440 Hz)
  - ch1 bass (native 110 Hz)
  - ch2 arp (native 880 Hz)
  - ch3 pad (native 220 Hz)
  - ch4 kick
  - ch5 snare
  - ch6 hats (closed/open, native)
  - ch7 fx (crash/perc, native)

## Sources
- sfx.py: sample synthesis (kick, snare, hats, crash, perc, bass, arp, lead, pad)
- build.py: creates samples + instruments (loaded via sample_load)
- compose_build.py: writes pattern cells + order + loop start
- preview.wav: rendered proxy preview (synthesizes tones, samples not played here)

The final tune is tuned and looped in place. The rendered preview does not
closely mirror the trusted render, which embeds the samples in the XM.
