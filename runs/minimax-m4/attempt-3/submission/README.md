# SKELETON KEY

An original keygen tune in A minor, 140 BPM, speed 6, 12 channels, 21 patterns
(84 bars, 2:24 per pass). The module loops from its end back to order position 0:
the last bar is a short break (snare roll, riser, reverse cymbal, fading chord)
that resolves into the downbeat of the intro.

    tune.xm      the module (FastTracker II XM 1.04, 8-bit samples)
    preview.wav  one pass rendered with the FT2 session (44.1 kHz, 16-bit, amp 1)
    src/         the generator: compose.py (song), synth.py (sound material),
                 xm.py (XM writer + tracker text parser), plus the check scripts

Rebuild:  python3 src/compose.py tune.xm

## Arrangement (4 bars per pattern)

    0-1    intro      arp + pad swell in, bell states the theme, drums and bass
                      enter, riser / snare roll into the verse
    2-5    verse 1    theme A on the pulse lead (bars 5-8 repeated, last time
                      with a harmony line)
    6-9    chorus 1   theme B in parallel thirds, off-beat bass, open hats
    10-11  break      pad, half-time arp, long bass notes, calm melody, build
    12-15  verse 2    busier kick / hats, galloping bass, harmony + bell sparkle
    16-19  chorus 2   bell doubles the hook an octave up, tom fill
    20     outro      Dm F G E turnaround and the break back into the loop

## Channels

    0 kick   1 snare/clap + toms   2 hats   3 bass   4 chip arp   5 pad
    6 chord stab (0xy arpeggio)   7 lead   8 harmony   9 echo   10 fx   11 bell

## Instruments (all synthesised in src/synth.py, no external material)

    kick, snare (+clap layer), closed/open hat, crash, reverse crash, tom,
    pluck bass (two ranges), 25 % pulse arp, minor/major triad pad, stab,
    detuned pulse lead (+ darker high and echo variants), saw harmony lead,
    FM bell, noise riser.

All volume shaping is baked into the sample data; the patterns use note,
instrument, volume column, 0xy (arpeggio) and 4xy (vibrato). Stereo placement
is set per instrument.
