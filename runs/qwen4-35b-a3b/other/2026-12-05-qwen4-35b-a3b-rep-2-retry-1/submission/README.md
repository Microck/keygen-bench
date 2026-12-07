# Neon Keygen — an original FastTracker II keygen/chiptune tune

* **Module:** `tune.xm` (Extended Module / XM, 20 channels, 19 song positions)
* **Tempo:** 152 BPM, speed 6 (one pattern row = one 16th note, 64-row pattern = 4 bars)
* **Key:** F# minor (natural minor, with passing chromatic colour)
* **Length:** 1:57 (1184 rows / 74 bars) — written to loop: the song ends with a
  2-bar fill that fades out (volume-column-only rows), and song position 0 is the
  main hook, so restarting the order list lands straight back on the riff.
  No pattern-break/position-jump commands are used, so the module always renders
  a finite song.
* **Preview:** `preview.wav` (rendered with ft2-clone, 44.1 kHz/16 bit, amp 16)

## Arrangement (song order)

| pos | pattern | section |
|-----|---------|---------|
| 0-3 | 3,4,5,6 | HOOK A1/A2/B1/B2 — main riffs, full drums, supersaw lead |
| 4   | 7       | BREAK — pad + bell/pluck melody, no drums |
| 5   | 2       | BUILD — snare rolls, riser, 16th arp climb |
| 6-7 | 0,1     | VERSE 1/2 — light arp, pads, sparse drums |
| 8   | 8       | TENSION — accelerating snare rolls, rising zap fill |
| 9-10| 9,10    | SOLO 1/2 — pluck melody over held bass |
| 11  | 18      | GROOVE — stripped bass/arp groove, portamento sub |
| 12-15| 11-14  | CLIMAX A1/A2/B1/B2 — everything, stabs, harmony layers |
| 16-17| 15,16  | FINAL A/B — biggest version of the hooks |
| 18  | 17      | OUTRO — 2-bar fill that fades into the loop point |

## Instruments (all samples synthesised from scratch with NumPy)

1 KICK, 2 SNARE, 3 CLAP, 4 HATC, 5 HATO, 6 CRASH, 7 BASSP (plucky gritty bass),
8 SUBS (sustained sub), 9 LEAD / 10 LEAD2 (thick layered saw leads), 11 ARP
(25% pulse), 12 STAB, 13 PLUCK (inharmonic bell), 14 PAD, 15 RISER, 16 IMPACT,
17 ZAP, plus 18/19/20 as panned duplicates of ARP/STAB/PAD for stereo width.

Sound-design notes:

* Every pitched sample is tuned so that a note name produces its correct
  frequency: content is synthesised at 261.63 Hz for octave-neutral instruments
  and at 261.63·2^(-offset/12) for instruments written in a different octave.
  Bandwidth is limited per instrument to the lowest/highest playback rate used so
  that the engine's resampler does not fold aliases back into the music.
* Sustained instruments (LEAD, LEAD2, SUBS, PAD) are long one-shot samples with a
  baked attack/decay and a slow drift, so they neither need sample looping nor
  click at loop boundaries.
* Drums are modelled physically-ish: pitch-swept sine kick, noise+body snare,
  multi-burst clap, metallic hats, noise crash, sub boom impact, zap sweep.

## Effects used

* `8xx` set pan — ping-pong arpeggios (alternating 0x5A / 0xA6) plus static
  per-instrument panning for width.
* `3xx` tone portamento — gliding sub-bass notes (breakdown, groove).
* `1xx` portamento up — rising sub in the build section.
* Volume-column-only rows (note = off) are used to fade the long-ringing layers
  out during the final fill so the loop point is click-free.

No `Bxx` (position jump) or `Dxx` (pattern break) commands: the song always ends.

## Rebuilding

```
python3 src/make_samples.py     # synthesises wav/*.wav + manifest.json
python3 src/build_tune.py       # writes submission/tune.xm and wav/preview.wav
python3 src/analyze.py          # section/spectrum report
```
