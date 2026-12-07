# PHANTOM GRID — an original keygen tune

A fast, driving chiptune/keygen instrumental in A minor, composed and rendered
entirely through the FastTracker II (ft2-clone) MCP toolchain in this workspace.

## Song specs
- **Tempo:** 155 BPM, speed 6 → one pattern row = one 16th note
  (this engine's timing law: `row_seconds = 2.5 * speed / bpm`)
- **Length:** 27 patterns / 102 bars ≈ 2 min 38 s, loops cleanly back to pattern 0
  (`loop_start = 0`; the finale's impact/crash tail rides under the first intro bar,
  and the harmony resolves E7→Am across the loop point)
- **Channels:** 16 (lead, harmony, 2×arp, bass, long bass, stereo-ish pad pair,
  kick, snare, closed/open hats, crash, riser, impact, stab)
- **Instruments:** 16 single-sample instruments, all samples synthesized from
  scratch with NumPy (pulse lead with baked vibrato/detune, pluck arps, growl bass
  with filter-env blend, additive pads, swept-kick, noise-stack drums, risers, impacts)

## Arrangement
Intro groove → main riff (Am–F–C–G) → Andalusian melody sections (Am–G–F–E7) →
breakdown (pad/arp, no drums) → snare-roll + riser build → DROP with impact & hook →
full riff variants → high melody C → interlude → 2-bar build → 5-part climax with
dual lead lines → progressive outro → 2-bar finale (fill + big hit) → loop.

Melodies are either hand-written (hooks, climaxes) or generated from chord-tone
pools with diatonic safety rules (downbeats always chord tones; parallel thirds
computed over the A-minor scale for the harmony line). Bass lines use root/octave/
fifth 16th pumps with chromatic approach walks into each new chord. Arpeggios cycle
chord tones up/down/up-octave per bar. Drums: four-floor kicks, backbeats, ghost
notes, hat patterns per section, fills at phrase ends.

## Engine quirks discovered & worked around (all verified empirically)
- Pattern effects (vibrato/portamento/slides/retrigs…) behave unreliably in this
  build → the tune uses **no pattern effects at all**; expression comes from
  note/volume-column writing and sample design.
- Sample-header metadata (volume, panning) is **not persisted** by `module_save`
  → mix levels are baked directly into the sample waveform amplitudes instead.
- The renderer normalizes/limits loud output, so internal balance (relative layer
  levels via volume column + sample gains) is what was mixed, not absolute loudness.
- Note→pitch law calibrated by rendering: `f(note) = 440 * 2^((note-49)/12)`;
  songs are written in MIDI and mapped as `pattern_note = midi - 20`.
- Monophonic per channel; a new note kills the previous one; retrigger restarts
  the sample; sustained notes ring across pattern boundaries (used for the loop seam).

## Verification performed
- Full render (44.1 kHz/16-bit): 157.87 s, no gaps; section RMS profile matches the
  intended energy arc (quiet intro → build → drop → climax → decompressed outro).
- Save → `module_load` → render round-trip is byte-identical (md5), i.e. the
  submitted file reproduces exactly what was analyzed.
- Loop-seam test (order wrapped FINALE→INTRO): continuous energy, no discontinuity
  clicks (max sample delta near seam below the track's overall p99.9).
- Pitch accuracy checked at register extremes (bass F1 43.7 Hz, lead E6 region).
- Renders at 22.05/44.1/48 kHz preserve tempo & tuning.

## Files
- `tune.xm` — the module (final editable tracker file)
- `preview.wav` — full render of `tune.xm` (what a trusted render produces)
- `src/` — the Python sources used to build it:
  - `synth.py` (sample synthesis), `rescale.py` (per-instrument level baking),
    `gen.py` (arrangement/pattern generator + module assembly via the ft2 tools),
    `theory.py` (scale/third helpers), `fk.py` (batch client for the ft2 CLI),
    `mix.py` (render QC helper)
