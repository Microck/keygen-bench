"""Pitch mapping for this FT2 clone (empirically verified).

A sample whose content is a sine at f0 Hz, played at FT2 note value nv with
relative_note = r, produces:
    f = f0 * 2^((nv - 61 + r) / 12)
So the sample's "natural" note is C-5 (nv=61) when r=0.

Practical recipe: record each sample at C-4 pitch (f0 = freq of C-4 = 261.63 Hz)
and set relative_note = +12. Then playing note nv gives:
    f = f0 * 2^((nv - 49)/12)
which is exactly the equal-tempered pitch of note nv. 
"""
import re

NOTES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']

def note_value(name):
    """FT2 note value: C-0 = 1, C-4 = 49, C-5 = 61, B-7 = 96."""
    m = re.match(r'^([A-G])([#b]?)-?(-?\d+)$', name.strip())
    if not m: return None
    letter, acc, octv = m.group(1), m.group(2), int(m.group(3))
    semi = NOTES.index(letter)
    if acc == '#': semi += 1
    elif acc == 'b': semi -= 1
    return 12*octv + 1 + semi

def note_name(nv):
    octv = (nv - 1)//12
    semi = (nv - 1) % 12
    nm = NOTES[semi]
    if '#' in nm:
        return f"{nm}{octv}"
    return f"{nm}-{octv}"

def freq_of_note(nv):
    """Equal-tempered frequency of FT2 note value nv (A-4 = 440)."""
    # C-4 = 49 -> 261.6256
    return 261.6255653005986 * 2**((nv - 49)/12)

def midi_of(nv):
    return nv + 11   # C-4 (49) -> midi 60

def nv_of_midi(m):
    return m - 11

# Sample recipe: record at C-4 pitch, relative_note = +12
RELNOTE_C4 = 12

def sample_freq_for_note(nv):
    """If we want a sample to sound at the pitch of note nv when played at note nv,
    record the sample at freq_of_note(nv) and set relative_note = 61 - nv."""
    return freq_of_note(nv), 61 - nv
