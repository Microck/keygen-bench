#!/usr/bin/env python3
"""Build KEYFORGE: samples, instruments, patterns, order, loop."""
import sys, json, subprocess
import numpy as np
sys.path.insert(0, '/workspace/work')
from sfx import get, SR

SAMPLE_NATIVE = {
    'kick': 58,
    'snare': 58,
    'open_snare': 58,
    'closed_hat': 58,
    'open_hat': 58,
    'crash': 58,
    'perc': 58,
    'bass': 34,   # A-2 native
    'arp': 70,    # A-5 native (880 Hz)
    'lead': 58,   # A-4 native (440 Hz)
    'pad': 46,    # A-3 native (220 Hz)
}

def write_wav(path, samples, sr=SR):
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16)
    n = len(pcm)
    data = pcm.tobytes()
    import struct
    hdr = struct.pack('<4sI4s4sIHHIIHH4sI',
        b'RIFF', 36 + len(data), b'WAVEfmt ',
        b'fmt ', 16, 1, 1, sr, sr*2, 2, 16,
        b'data', len(data))
    # NOTE: careful: above header uses explicit fmt chunk
    with open(path, 'wb') as f:
        f.write(hdr)
        f.write(data)

def init():
    subprocess.run(['rm','-rf','/workspace/work/samples'], check=False)
    subprocess.run(['mkdir','-p','/workspace/work/samples'], check=True)
    spec = [
        (1, 'kick', 'KICK', 64),
        (2, 'snare', 'SNARE', 58),
        (3, 'closed_hat', 'CHAT', 40),
        (4, 'open_hat', 'OHAT', 40),
        (5, 'crash', 'CRASH', 64),
        (6, 'perc', 'PERC', 34),
        (7, 'bass', 'BASS', 58),
        (8, 'arp', 'ARP', 46),
        (9, 'pad', 'PAD', 40),
        (10, 'lead', 'LEAD', 64),
    ]
    for inst, name, iname, vol in spec:
        path = f'/workspace/work/samples/{name}.wav'
        write_wav(path, get(name))
        r = subprocess.run(['ft2','call','sample_load',
            json.dumps({'path':path,'instrument':inst,'sample':0})], capture_output=True, text=True)
        print('load', name, '->', r.stdout.strip()[:160] or r.stderr.strip()[:160])
        r = subprocess.run(['ft2','call','instrument_set',
            json.dumps({'instrument':inst,'name':iname})], capture_output=True, text=True)
        rel = SAMPLE_NATIVE.get(name, 58)
        r = subprocess.run(['ft2','call','sample_set',
            json.dumps({'instrument':inst,'sample':0,'name':iname,'volume':vol,
                        'panning':32,'relative_note':rel})], capture_output=True, text=True)
        print('   set', name, '->', r.stdout.strip()[:120] or r.stderr.strip()[:120])

if __name__ == '__main__':
    init()
