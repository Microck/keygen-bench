KEYGEN LOOP - A MINOR (original keygen tune, FT2/XM)
Tempo: 140 BPM, speed 6. Loop: 6 patterns x 64 rows (24 bars, ~41s), order 0-5, loop_start 0.
Harmony: A minor. Chords per bar:
  P0: Am Am F E (intro build)
  P1: Am Am F G (verse)
  P2: Am F C G (verse variation)
  P3: Dm Dm Am E (breakdown, riser into chorus)
  P4: Am F C G (chorus, peak energy)
  P5: Am Am F E (outro, bass porta E->A into loop, final row faded/muted for clean loop)
Channels (8): 0 kick, 1 snare, 2 hats (closed/open, off-center), 3 bass (octave-down, porta slides),
  4 lead (vibrato on held notes), 5 arp 16ths (chord tones, ping-pong pan fx 08),
  6 pad root pedal (looped, volume swell/fade), 7 crash/riser.
Instruments (12, one sample each, all original synthesis in Python/NumPy):
  1 kick (pitch-drop sine), 2 snare (noise+body), 3 hat closed, 4 hat open,
  5 bass (filtered saw+square @65Hz), 6 bass2 (brighter), 7 lead (harmonic stack, looped),
  8 lead2 (square, looped), 9 arp (triangle sparkle @523Hz), 10 pad (detuned saws @130Hz, looped),
  11 crash, 12 riser (noise sweep).
Effects used (repeated every row as required by this FT2 build): porta (03) bass slides,
  vibrato (04) lead, panning (08) arp. Dynamics via volume column (16+level).
Build: python3 src/make_samples_v2.py && python3 src/make_lead_v4.py (samples -> src/samples/),
  then python3 src/compose.py generates tune_batch.json; ft2 batch tune_batch.json; ft2 module_save.
Preview: preview.wav is module_render at 44100Hz/16-bit/amp32 (peak 0.985, no clipping).
Note: samples in src/samples/ are the WAVs loaded by the build (paths in compose.py point to
  /workspace/work/samples2/ - adjust to src/samples/ when rebuilding elsewhere).
