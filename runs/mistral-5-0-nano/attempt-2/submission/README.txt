KEYGEN TUNE - "Neon Keygen" (original composition)
==================================================

File: tune.xm  (FastTracker II module, 8 channels, 20 instruments, 25 patterns)
Preview: tune.wav (rendered at 22050 Hz, 16-bit stereo)

Musical content
---------------
Tempo:      140 BPM, speed 6  (row = 0.1071 s, 4 rows per beat, 16 rows per 4/4 bar)
Length:     25 bars = 42.9 s, loops seamlessly (loop_start = 0)
Key:        A minor
Progression: Am - F - C - G  (i - VI - III - VII), one chord per bar

Arrangement (bar numbers)
  0-1   intro      kick + hats + sub bass
  2-3   build      + pad, arp, full drums, noise riser
  4-7   main A     lead melody (A minor pentatonic hook)
  8-11  main A'    same with snare/tom fill and impact on the last bar
  12-13 breakdown  pad + bell + sparse arp, no drums
  14-17 main B     lead an octave up, arp an octave up
  18-21 main B'    same with fill and impact
  22    outro      C bar with lead
  23    turnaround G bar, sparse, downlifter, fades for a clean loop

Instruments (all samples synthesised from scratch with NumPy)
   1 Kick        2 Snare       3 Hat          4 OpenHat      5 Clap
   6 BassSaw     7 SubBass     8 Pluck        9 Lead        10 Pad
  11 Stab       12 Bell        13 Riser       14 Impact      15 Woodblock
  16 Tom        17 SineLead    18 Brass       19 Square      20 Downlifter

Channels
   0 kick   1 snare/clap   2 hats   3 bass   4 lead/impact/riser/downlifter
   5 pad    6 arp/bell     7 sub bass

Effects used: note cut (0xEC) for percussive note lengths, extended note cut for
the pad at bar ends, and volume/panning set per instrument.

Source scripts (in this directory)
  make_samples.py       - synthesises every sample (writes samples3/*.npy)
  build_instruments.py  - instrument table (names, volumes, panning, relative notes)
  xmwrite.py            - minimal XM writer (patterns, instruments, delta-encoded 8-bit samples)
  compose.py            - the arrangement; run it to regenerate tune.xm

Note on tuning: this FT2 build plays XM note byte N at
    freq = sample_freq * 2^((N - 65.784)/12)
so all pitched samples were authored at 689.8 Hz, which makes every note play in
standard equal temperament (verified by FFT measurement of rendered audio).
Unpitched drums/FX are triggered on MIDI 77 (XM byte 66) so they play at rate 1.0.
