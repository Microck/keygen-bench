NEON KEYGEN - original keygen tune (FastTracker II module)

FILE      tune.xm      the editable module (this is the submission)
          preview.wav  44.1 kHz / 16-bit stereo render of one full loop (41.1 s)
          make_samples.py  NumPy synthesis of all 14 original samples
          build_tune.py    builds the module through the FT2 tool API
          samples/         the generated 8-bit mono sample material

REBUILD   python3 make_samples.py && python3 -c "import build_tune as b; b.build(); b.compose()"
          then save the module as tune.xm (module_save, format xm).
          Rebuilding reproduces tune.xm byte for byte.

MUSIC
  Tempo    140 BPM, speed 6  ->  row 0.107 s, pattern (32 rows) 3.43 s, loop 41.1 s
  Channels 12, instruments 14, patterns 12 x 32 rows, order list 0..11, restart 0
  Key      A minor; one chord per pattern: Am - F - C - G (i - VI - III - VII)
  Loop     the last pattern (outroB, G major) ends on a B->A leading-tone bell and
           resolves straight back into pattern 0 (introA, A minor), so the module
           loops cleanly from its end to its restart position.

ARRANGEMENT
   0 introA   pad + bell, no drums
   1 introB   hats, kick, bass enters
   2 verseA   full drums, bass, arpeggio
   3 verseB   lead melody, drum fill
   4 chorusA  lead, chord stabs, open hats, impact
   5 chorusB  lead variation, clap, fill
   6 break    pad + bell, drums out
   7 build    snare roll + noise riser
   8 dropA    everything, syncopated kick, octave-jumping bass
   9 dropB    lead variation an octave up, fill
  10 outroA   thin out, closing lead phrase
  11 outroB   sparse, bell leading tone -> loops to introA

SOUND DESIGN (all original, synthesized with NumPy)
  kick       pitch-swept sine 166->46 Hz + click
  snare      high-passed noise burst + 180 Hz body
  hat/openhat/clap   shaped noise with different decays
  bass/sub   additive harmonics, 128-cycle seamless loops, plucky decay
  lead       bright additive saw-like loop with sustain
  pluck      fast-decaying odd-harmonic loop (arpeggios)
  pad        soft sustained additive loop (chords)
  stab       short bright chord loop
  bell       inharmonic partials (1, 2.76, 5.4, 8.93)
  riser      filtered noise with rising cutoff and amplitude
  impact     noise crash + 52 Hz thump
  Tonal samples are 8192-frame loops (128 cycles at 8363 Hz = 130.67 Hz at C-4),
  so they sustain seamlessly under tracker note control; drums are one-shots.
  All music is real tracker pattern data: notes, instruments, volume column,
  panning effect 8xx and note-off effect C00. No pre-rendered audio is used.

Mix check of preview.wav: peak -0.5 dBFS, RMS -15.9 dBFS, no clipped samples,
no silent gaps, stereo width from panned pad/stab voices, hats, arp and bell.
