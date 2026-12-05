# Keygen tune design

## Verified FT2 facts
- Sample playback sr = 8363 Hz always..relative_note must stay 0 (default). Sample tuned to C4 (261.6256 Hz sine at 8363) plays C4 at note C-4, correct pitch for all notes (probe: C3 130.7, C5 523.3, A4 440).
- Note numbers: C-4=49 etc, API accepts "C-4", "C#4", flats "Eb4" -> D#4. Note int range 0..97, 0 = instrument-only / empty. No note-off value via API (255 rejected). Use short samples + ECx note-off (effect14 param 0xCx) for gating, or rely on sample decay.
- Effects (decimal in API = hex in XM):
  0 arp (param xy semitones), 1 pitch up, 2 pitch down, 3 portamento (note cell WITHOUT instrument, after a playing note), 4 vibrato (appears weak/none in this clone - avoid relying), 7 tremolo (weak), 8 pan slide, 10 vol slide (high nibble up, low down; 0x40 up saturates, 0x04 down), 11 pos jump, 12 set volume (param 0..64 hex? 0x20 gave half volume - param is 0-64 decimal value in hex byte), 13 pattern break (param = order position hex), 14 extended, 15 set speed.
  Extended (14): 0xAx set finetune, 0xBx pattern loop (A = no loop, B = loop to row x), 0xCx note off after x ticks, 0xDx note delay x ticks, 0xEx retrig (BUGGY in clone: E2/E3 etc truncate/silence - AVOID E x entirely), 0xFx pattern delay.
  Volume field in cell: 0..64 (64 = full). Sample volume 0..64, panning 0..255 (128 center, 0 hard L, 255 hard R-ish).
  Loop: sample_set flags=1 (forward loop) + loop_start/loop_length sustains indefinitely. flags 2/3 also loop (pingpong likely). Use flags=1.
- module_render loops param IGNORED (always renders song_length patterns once). Duration = song_length * 64 rows * row_dur. Row dur at bpm B speed S: ticks per row = S, tick = (60/B)/4 / S? Measured: bpm120 speed6 64 rows = 7.993s => row 0.1249s. Formula: row = 60/B * (4/ ? ) Let's compute: beat (quarter) = 60/120=0.5s. Row = 0.1249 = beat/4. So 64 rows = 16 beats = 4 bars of 4/4. In general total = song_len * 64 * (15/B) * (6/S)? Check: 15/120=0.125 close (0.1249 due to tick quantization  ... samples?). At bpm140 speed6 64 rows = 6.85s => row 0.10707 = 15/140=0.10714 close. Good: row_dur ~= 15/(BPM) * (6/speed)? Wait speed6 gives factor 1. Actually row = 2.5 * (6/S) / B *? Let's just use row = 15/BPM at speed 6. Speed changes scale inversely.
- Stereo: sample panning works, centre = 128. Channels themselves have no inherent pan (need pan slide effect 8 or sample pan or multiple instruments with different pans). Effect 8 pan slide: param high nibble right, low left (0x80 pan right). 
- Batch tool works and is fast (0.04s). Use batch JSON for building.
- One sample per instrument effectively (slot1 ignored in note mapping). Use separate instruments per sound.
- Porter: vibrato/tremolo seem not implemented / very weak. Don't rely. Arp, portamento, vol slide, pitch bend, note off/delay, pan slide, set vol, finetune all work.

## Music design: "KEYGEN // residue" - energetic keygen loop
- Tempo: BPM 160, speed 6. Row = 93.75ms. 64 rows = 6.0s per pattern. 8 patterns = 48s loop. Good length.
- Channels: 12 (even, allows more polyphony; tracker purists use 8/16/24 - 12 is fine, FT2 allows up to 32). Use 12? Let's use 16 for chiptune room? More channels = more noise in render mixing? Keep 12: balance.
  Actually choose 16 channels for stereo width and layered leads. Hmm - keygen tunes often 4-8 channels. 12 is a nice middle. Decide: 12 channels.
- Key: A minor (A C D E F G). Keygen vibe: minor, chromatic passing tones, tritone stabs.
- Structure (8 patterns, order 0..7, loop_start 0):
  P0: Intro - sparse arps + bass pulse, establish key. Lead pentatonic motif.
  P1: Verse A - bass line develops, lead melody 1
  P2: Verse B / build - denser hats, arp variation, lead melody 2 (call)
  P3: Chorus / drop - full drums, bass riff, lead chorus
  P4: Verse A' - variation, new lead counter-melody
  P5: Breakdown / bridge - half-time feel, pad-ish detuned saws, echo delays (note delay EDx)
  P6: Build - riser (pitch bend up), drum rolls (retrig via repeated notes), lead returns
  P7: Final chorus + outro turnaround - loops back to P0 (last bars lead into first chord)
  Loop point: order 0. Ensure P7 last chord = Am (same as P0 first chord) for clean loop.
- Instruments (all synthesized at 8363Hz, tuned C4 unless noted):
  1 SOLO LEAD (square-ish with vibrato baked? No - use pulse with harmonics, short attack, medium decay, looped sustain portion? For lead melody with retriggered notes, use non-loop percussive envelope 0.35s, plus a second lead instrument with looped sustain for long notes/portamento)
  Let's define:
  1: LeadSquare - pulse 25% + slight detuned second oscillator, env: attack 5ms, decay to sustain 0.6 over 0.12s, release? Non-loop, 0.5s. For most lead notes. Also used with arp/portamento.
  2: LeadSaw - sawtooth blend (sine + harmonics decreasing), brighter, for chorus. Non-loop 0.6s.
  3: BassSquare - square with lowpass-ish (sine + 3rd harmonic), short pluck 0.25s, loud.
  4: BassSub - sine + octave, for sub reinforcement in choruses (same notes as bass, different channel/instrument)
  5: PluckArp - triangle-ish pluck, fast decay 0.18s, for 16th arps. Bright.
  6: PadCheese - detuned saws (two saws detuned ±6 cents + slow tremolo baked in? tremolo baked at 6Hz in sample with loop - looped 0.5s loop segment to sustain), for breakdown chords. Looped.
  7: Kick - sine pitch drop 150->50Hz + click, 0.28s, non-loop.
  8: Snare - noise burst bandpass-ish + tone 180Hz, 0.18s.
  9: HatClosed - highpassed noise short 0.05s.
  10: HatOpen - noise longer 0.25s with decay.
  11: Clap/FX - noise + stabs? Or RiserFX - noise sweep up + sine sweep, 1.5s non-loop.
  12: Stab - chord stab (multiple harmonics? single sample tuned C4 containing Am chord partials? Better: stab as short saw chord cluster - sample contains Am triad frequencies, played at root notes gives chord. Risky pitch: sample with 3 freqs, when pitched, chord transposes correctly. Use for chorus stabs.)
  That's 12 instruments. Each one sample slot0.
  Drums: kick/snare/hats each own instrument/channel. Noise samples: generate white noise with envelopes + simple filters (one-pole HP/LP in numpy).
  Note: noise samples tuned to C4 as well (pitch doesn't matter much for noise, but keep consistent; hat at C4 playback = original rate, good).
- Rhythm grid: 64 rows = 16 beats = 4 bars. Sixteenth notes = every 4 rows? Wait row = 16th note (since 4 rows per beat). So: beat = 4 rows, 8th = 2 rows, 16th = 1 row. Patterns written in 16th grid. 
- Harmony:
  Verse: Am - F - C - G (vi? in Am: i - VI - III - VII) classic pop progression, keygen-appropriate.
  Chorus: Am - Am - F - E (i - i - VI - V) with E major (G#) lift.
  Bridge: Dm - Am - F - E.
  Bass: roots with octave jumps, 8th note pulse in verses, 16th syncopation in chorus.
- Lead motifs: 
  Motif A (P1): A4 C5 E5 D5 C5 A4 G4 A4 ... 
  Motif B (P2): E5 G5 A5 G5 E5 D5 E5 ... 
  Chorus (P3/P7): A5 G5 E5 D5 C5 D5 E5 A4 ... climax.
  Bridge (P5): sparse long notes with delay.
  All original, simple singable lines, mostly stepwise + thirds.
- Techniques to showcase (all verified working):
  Arpeggio (0xy) on pluck channel for 16th/8th arps.
  Portamento (3) on lead for slides between phrases (note without instrument).
  Volume slide (A) for swells, set volume (C) for accents, volume field for velocity.
  Pitch bend up (1) for riser FX.
  Note delay (EDx via 14/0xD?) Wait extended encoding: effect=14 param=0xD3 = delay 3 ticks. Verified D3 delays note by 3 ticks. Use for echo ghosts on bridge (delayed notes at low volume? Volume field + delay: does volume apply? Test in build - assume yes. If not, use second channel with quieter instrument.)
  Note off (ECx) to gate long notes / stabs precisely.
  Pan slide (8) on lead/arp for stereo movement.
  Set finetune (EAx: effect14 param 0xA?) - probe16: eff14 0xA3 gave plain (no effect?) Hmm EA = set finetune: param low nibble = finetune? 0xA3 didn't change. Maybe finetune via sample finetune instead for detune layers. Avoid EA.
  Pattern loop (EBx) - avoid? Could use for drum fills but risky with loop structure. Avoid pattern break/jump/set speed - keep structure in order list.
- Mixing: keep sample amps moderate (drums loud, bass medium, lead medium, arp quieter). Render amp 16. Check clipping: analyze max, adjust sample volumes / cell volumes. Target peak ~ -3dB in render, no hard clipping (render may clip if sum >32767 - check).
- Loop cleanliness: last pattern ends with kick on last beat? And P0 starts with kick - continuous pulse. Lead in P7 ends on A4/E5 resolving to P0 A4. Pad chords: P7 last bar Am, P0 first bar Am. Bass P7 last note A2 -> P0 A2. Good.

## Sample synthesis plan (8363 Hz, int16)
All samples: generate float, normalize to peak amp per instrument, convert int16. Keep lengths short (except pad loop, riser).
- LeadSquare: pulse via phase table: 25% duty, plus 5% detuned copy at -4 cents? Simpler: sum harmonics: sine + 0.6*sine2? Pulse approximation: use np.sign(sin) smoothed? At 8363Hz, square harmonics alias above Nyquist for high notes (C6 1046Hz fundamental, harmonics up to 4181Hz only 4 harmonics). Generate with additive synthesis limited harmonics to avoid alias: harmonics 1,3,5,7 with amps 1, 0.5, 0.25, 0.12 (square-ish). Env: attack 0.005, exp decay to 0.45 sustain, total 0.55s, then release fade 0.05s to zero (avoid click). Peak 14000.
- LeadSaw: harmonics 1..12 amps 1/n (saw), brighter, env similar 0.7s. Peak 13000. Slight detune second voice +3 cents at 0.3 amp for chorus width (additive: freq*1.0017).
- BassSquare: harmonics 1,3,5 amps 1,0.4,0.15, env pluck: attack 0.003, decay exp tau 0.09s, total 0.30s. Peak 15000.
- BassSub: sine + 0.3 sine octave up, env sustain-ish 0.35s decay tau 0.15. Peak 12000.
- PluckArp: triangle approx harmonics 1,3,5 amps 1,0.11,0.05 (odd only decreasing fast) + a bit of 2nd? Env fast: attack 0.002, tau 0.05s, total 0.22s. Peak 12000.
- PadCheese: looped. Length 8363 (1s) loop whole sample. Two saw voices detuned: f and f*1.003, plus f*0.997, harmonics up to 8. Slow AM baked: (0.75+0.25*sin(2pi*5*t))? Loop must be seamless: AM freq must be integer cycles per loop (5 cycles per 1s = 5Hz, good), detuned voices: freqs not integer cycles -> loop click. Choose loop length = 32 samples per period * 261 periods = 8352 samples, freq = 8363/32 = 261.34375Hz for fundamental (C4 -1.7 cents, inaudible). Detuned voices at 261.34*1.002 etc will not loop seamlessly. Alternative: pad as non-loop long sample 2s with fade in/out, retrigger per chord (2 bars). Simpler and safe: 2.0s sample, env: attack 0.3s, sustain, release 0.4s. Chords retriggered every bar anyway. Do non-loop. Peak 10000 (chords stack 3 notes -> 3x).
- Kick: sine freq sweep 160->48Hz exp over 0.12s, amp env exp tau 0.09, total 0.30s, plus click: first 5ms noise burst hp. Peak 20000.
- Snare: noise * env (attack 0.001, tau 0.06, total 0.20s) filtered: simple: noise - lowpass(noise) for body + 190Hz sine decay. Peak 15000.
- HatClosed: noise hp (noise - lp), env tau 0.012, total 0.06s. Peak 11000.
- HatOpen: same tau 0.09, total 0.30s. Peak 10000. Slight metallic: add square 8000Hz? At 8363 sr, 8000 near Nyquist - avoid. Use noise only.
- RiserFX: noise lp sweep up (cutoff rising) + sine sweep 400->2400Hz, env swell 1.2s, total 1.5s. Peak 12000. For P6 build (played with pitch bend? Riser sample already sweeps; play at C4).
- Stab: additive chord: freqs ratios for Am triad relative to root: 1, 6/5 (minor 3rd 1.189), 3/2 (perfect 5th), plus octave 2. Harmonics each 1,2 with decay. Env: attack 0.003, tau 0.07, total 0.35s. When played at note N, chord transposes (ratios preserved). But for F major chord need major 3rd 5/4 - stab sample is minor triad only. Use stab only on Am/Dm chords, or accept minor color. Alternative: skip stab instrument, use pad/pluck chords via simultaneous notes on 3 channels (more tracker-authentic). DECIDE: no stab instrument; chords via multi-channel notes. Riser + 11 instruments total. Keep 12th slot for "EchoLead" - same as LeadSquare but quieter sample volume for delayed ghosts? Ghosts can reuse LeadSquare with low cell volume. Instead 12th: "Tom" - sine 120Hz decay for fills. Nice.
- Tom: sine 140->90Hz, tau 0.08, 0.25s. Peak 14000.
Total instruments: 1 LeadSq, 2 LeadSaw, 3 BassSq, 4 BassSub, 5 PluckArp, 6 Pad, 7 Kick, 8 Snare, 9 HatC, 10 HatO, 11 Riser, 12 Tom.
Channels (12): 0 Lead, 1 Lead2/Harmony (chorus octave), 2 Arp/Pluck, 3 Pad, 4 Bass, 5 Sub, 6 Kick, 7 Snare, 8 Hats, 9 FX/Riser/Tom, 10 Echo ghost lead, 11 extra arp / counter lead.
