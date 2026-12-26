import json, subprocess, os
from pathlib import Path

NOTE_NAMES = ['C-','C#','D-','D#','E-','F-','F#','G-','G#','A-','A#','B-']

def ft_note_string(ft_idx):
    """ft_idx: 1..96 (1=C-0)."""
    if ft_idx < 1 or ft_idx > 96:
        raise ValueError(f'ft note out of range: {ft_idx}')
    n = ft_idx - 1
    octave = n // 12
    sem = n % 12
    return f'{NOTE_NAMES[sem]}{octave}'

def sounding_to_ft(sounding_midi, root_midi):
    """Written FT note index (1=C-0) such that a sample whose native pitch is
    root_midi (when C-4 is played) sounds at sounding_midi."""
    return 49 + (sounding_midi - root_midi)

def sounding_note(sounding_midi, root_midi):
    return ft_note_string(sounding_to_ft(sounding_midi, root_midi))

def vol(v):
    """XM volume column byte for absolute volume 0..64."""
    v = int(max(0, min(64, v)))
    return 0x10 + v

def note_off():
    return 97

# Instrument table: id, key, wav, name, loop_start, loop_len, pan, volume
INSTRUMENTS = [
    (1,  'kick',     'kick.wav',     'KICK',     None, None, 128, 64),
    (2,  'snare',    'snare.wav',    'SNARE',    None, None, 128, 64),
    (3,  'clap',     'clap.wav',     'CLAP',     None, None, 128, 64),
    (4,  'hat',      'hat.wav',      'HAT',      None, None, 170, 64),
    (5,  'openhat',  'openhat.wav',  'OPENHAT',  None, None,  80, 64),
    (6,  'crash',    'crash.wav',    'CRASH',    None, None, 128, 64),
    (7,  'revcrash', 'revcrash.wav', 'REVCRASH', None, None, 128, 64),
    (8,  'shaker',   'shaker.wav',   'SHAKER',   None, None, 200, 64),
    (9,  'bass',     'bass.wav',     'BASS',     None, None, 128, 64),
    (10, 'arp',      'arp.wav',      'ARP',      None, None,  64, 64),
    (11, 'lead',     'lead.wav',     'LEAD',     700, 22050, 128, 64),
    (12, 'padL',     'pad.wav',      'PAD L',    4000, 44100,  40, 64),
    (13, 'padC',     'pad.wav',      'PAD C',    4000, 44100, 128, 64),
    (14, 'padR',     'pad.wav',      'PAD R',    4000, 44100, 216, 64),
    (15, 'stabAm',   'stab_Am.wav',  'STAB AM',  None, None, 180, 64),
    (16, 'stabF',    'stab_F.wav',   'STAB F',   None, None, 180, 64),
    (17, 'stabC',    'stab_C.wav',   'STAB C',   None, None, 180, 64),
    (18, 'stabG',    'stab_G.wav',   'STAB G',   None, None, 180, 64),
    (19, 'stabDm',   'stab_Dm.wav',  'STAB DM',  None, None, 180, 64),
    (20, 'stabE',    'stab_E.wav',   'STAB E',   None, None, 180, 64),
    (21, 'riser',    'riser.wav',    'RISER',    None, None, 128, 64),
]

INST = {key: i for (i, key, *_ ) in INSTRUMENTS}

# Native sounding root MIDI note for pitched samples (C-4 plays this note at native rate)
ROOT = {
    'bass': 45,   # A2
    'arp': 81,    # A5
    'lead': 81,   # A5
    'padL': 57, 'padC': 57, 'padR': 57,  # A3
    # chord stabs and drums are triggered at C-4 native
}

def build_sample_calls(sample_dir=None):
    if sample_dir is None:
        sample_dir = Path(__file__).resolve().parent / 'samples'
    calls = []
    for (i, key, wav, name, ls, ll, pan, volume) in INSTRUMENTS:
        calls.append({'name': 'sample_load', 'arguments': {
            'path': str(Path(sample_dir) / wav), 'instrument': i, 'sample': 0}})
        args = {'instrument': i, 'sample': 0, 'name': name, 'volume': volume, 'panning': pan,
                'flags': 0x11 if ls is not None else 0x10}
        if ls is not None:
            args['loop_start'] = ls
            args['loop_length'] = ll
        calls.append({'name': 'sample_set', 'arguments': args})
        calls.append({'name': 'instrument_set', 'arguments': {'instrument': i, 'name': name}})
    return calls

class Pattern:
    def __init__(self, channels=13, rows=64):
        self.channels = channels
        self.rows = rows
        # cells[(row, channel)] = dict(note=..., instrument=..., volume=..., effect=..., effect_param=...)
        self.cells = {}

    def set(self, row, ch, note=None, inst=None, volume=None, effect=None, effect_param=None):
        if not (0 <= row < self.rows):
            return
        d = {}
        if note is not None:
            d['note'] = note
        if inst is not None:
            d['instrument'] = inst
        if volume is not None:
            d['volume'] = volume
        if effect is not None:
            d['effect'] = effect
        if effect_param is not None:
            d['effect_param'] = effect_param
        self.cells[(row, ch)] = d

    def note(self, row, ch, note, inst, volume=64, effect=None, effect_param=None):
        self.set(row, ch, note=note, inst=inst, volume=vol(volume), effect=effect, effect_param=effect_param)

    def off(self, row, ch):
        self.set(row, ch, note=note_off())

    def calls(self, pattern_index):
        out = []
        for (row, ch), d in sorted(self.cells.items()):
            args = {'pattern': pattern_index, 'row': row, 'channel': ch}
            args.update(d)
            out.append({'name': 'pattern_set_cell', 'arguments': args})
        return out

def write_batch(path, calls):
    with open(path, 'w') as f:
        json.dump(calls, f, separators=(',', ':'))

def run_batch(path):
    r = subprocess.run(['ft2', 'batch', str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        print('BATCH FAILED', r.returncode)
        print(r.stdout[-2000:])
        print(r.stderr[-2000:])
        raise SystemExit(1)
    return r.stdout

def call_tool(name, args):
    import subprocess, json
    r = subprocess.run(['ft2', 'call', name, json.dumps(args)], capture_output=True, text=True)
    if r.returncode != 0:
        print('CALL FAILED', name, r.stdout, r.stderr)
        raise SystemExit(1)
    return r.stdout
