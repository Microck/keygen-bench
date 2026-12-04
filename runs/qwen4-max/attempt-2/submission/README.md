# NEON KEYGEN

An original keygen / demoscene style tracker tune, written for FastTracker II.

* `tune.xm` — the editable module (16 channels, 18 instruments, 76 patterns / 76 order
  positions, 16 rows per pattern = one 4/4 bar each).
* `preview.wav` — 44.1 kHz 16-bit stereo render of one full pass.
* `src/` — the Python/NumPy sources that synthesise every sample and build the module.

## Music

* A minor, 132 BPM, speed 6 (one row = a 16th note).
* Form: 8-bar intro -> A (16) -> B (8) -> breakdown (8) -> A' with harmony (16) ->
  B' (8) -> climax over the descending Am-G-F-E (8) -> 4-bar outro, then loops
  back to the intro (restart position 0). 76 bars, 2:18.
* Harmony: Am F C G | Am F Dm E for the main theme, F G Em Am | F G C E for the
  B theme, Am F C E for the breakdown, Andalusian Am G F E for the climax.
* Everything is played by the tracker: ping-pong 16th arpeggios, syncopated chip
  bass, vibrato'd pulse lead with a detuned double and a chord-tone harmony line,
  glass-bell answers, noise/sine drum kit, risers and impacts.

## Sound

Every sample is synthesised from scratch in `src/sounds.py` (additive band-limited
pulse/saw waves, FM-free bell partials, swept-sine kick, filtered noise drums).
Samples are stored at 33452 Hz with relative note +24 so pattern note numbers map
1:1 to real pitches; 8-bit data uses 2nd-order noise-shaped dither. Looped voices
(lead, pad) have their attack baked into the pre-loop part of the sample data —
no envelopes are used. Levels live in the volume column, stereo in sample panning.

## Rebuild

    python3 src/tune.py out.xm        # writes the module
    ft2 call module_load '{"path":"out.xm"}'
    ft2 call module_render '{"path":"out.wav","rate":44100,"bits":16,"loops":1}'
