# SERIAL DREAMS — an original keygen tune (FastTracker II module)

`tune.xm` is a 16-channel, 15-pattern XM module (FastTracker II 2.14 format, linear
frequency table, 150 BPM musical tempo = FT2 BPM 100 / speed 4, 64 rows per pattern,
96 s per pass, loops from the last pattern back to position 0).

`preview.wav` is the module rendered once through with FT2 (44.1 kHz, 16-bit stereo).

## Form (4 bars per pattern)

| pos | section | chords | what happens |
|-----|---------|--------|--------------|
| 0 | intro A | Am F C G | arpeggios, pad, hats, bell motif |
| 1 | intro B | Am F C G | drums + bass enter, lead pickup |
| 2 | theme A1 | Am F C G | main hook (3+3+2 lead), crash |
| 3 | theme A2 | Am F Dm E | hook + harmony, full stop before the chorus |
| 4 | chorus 1a | F G Am C | anthem: four-on-the-floor, clap, harmony, bell echo |
| 5 | chorus 1b | F G E E | ends on the dominant |
| 6 | solo A | Am F C G | square-wave chip solo in 16ths |
| 7 | solo B | Am F G E | |
| 8 | bridge | Dm Am F G | half-time, FM bell melody, pads |
| 9 | build | Dm E F#7 F#7 | snare roll, riser, reverse crash, modulation |
| 10 | theme B1 | Bm G D A | main hook up a whole tone, sub drop |
| 11 | theme B2 | Bm G Em F# | |
| 12 | chorus 2a | G A Bm D | |
| 13 | chorus 2b | G A F# F# | |
| 14 | outro | Bm G A E7 | bell tag, tom fill, reverse crash into the loop |

The outro ends on E7 (dominant of A minor) with a one-row breath, so the loop back
into the intro's A minor resolves like a cadence.

## Sound

All 21 instruments are synthesised from scratch with NumPy (`src/synth.py`,
`src/synth2.py`) and stored as 16-bit one-shot samples; envelopes are baked into the
sample data, and instrument volume envelopes are only used for tick-accurate plucks
and key-off releases. The module uses note-offs, the volume column, `8xx` panning and
`Axy` volume slides.

## Rebuilding

    python3 src/build.py /workspace/submission/tune.xm
    src/render.sh /workspace/submission/tune.xm /workspace/submission/preview.wav 0

`src/score.py` holds the melodies, chords and form; `src/build.py` arranges them and
writes the XM through `src/xm.py`.
