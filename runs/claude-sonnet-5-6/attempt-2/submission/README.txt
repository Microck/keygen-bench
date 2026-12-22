crack of dawn  -  an original keygen tune
=========================================

tune.xm        FastTracker II module: 18 channels, 27 instruments, 17 patterns,
               140 BPM / speed 6 (one row = 16th note), B minor, about 1:57.
               Restart position 2: after the intro the song loops from Theme A.
preview.wav    Render of tune.xm from the FT2 clone (44.1 kHz, 16 bit).
source/        Python that generated it (all samples synthesized with NumPy):
               synth.py = sounds, compose.py = music, xmlib.py = XM writer.
               "python3 compose.py" rebuilds the module (tune_rebuild.xm).

Form (order positions)
  0-1    intro         boot-up arpeggio, plucks and pads, drums and bass arrive
  2-5    theme A       the hook (3+3+2), 2nd half with harmony, answering arp, Esus4->E
  6      pre-chorus    rising sequence, retrigger stutter, riser
  7-10   chorus        IV-V-iii-vi, 2nd half with harmony and an A7 lift
  11-12  break         triangle melody, trance-gated pads, build
  13-14  chorus 2      climax with 16th counter-arpeggios
  15-16  solo          chip runs over a broken beat, triplet run, loops back to theme A

Channels
  1 kick      2 snare     3 hats      4 clap/shaker/toms   5 bass      6 chip arp
  7 2nd arp   8 lead      9 lead echo 10 harmony          11 pluck    12 pluck echo
  13 pad L    14 fx       15 fx 2     16 counter          17 pad R    18 wide/double
