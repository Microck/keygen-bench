# KEYGEN DREAM — source

Original keygen-style tracker tune composed in FastTracker II XM format.

Files:
- `synth.py` — NumPy synthesis of every sample (drums, bass, arp, lead, pad, stabs, FX) into `samples/`.
- `common.py` — instrument table, note/volume helpers, FT2 batch helpers.
- `compose.py` — arrangement, melodies, patterns and FT2 batch generation (`compose_batch.json`).
- `stems.py` — optional stem renderer used to check the mix balance.

Rebuild from scratch (with the FT2 MCP service running):
```sh
python3 synth.py
python3 compose.py
ft2 batch compose_batch.json
ft2 call module_save '{"path":"tune.xm","format":"xm"}'
ft2 call module_render '{"path":"preview.wav","rate":44100,"bits":16,"amp":32}'
```

Song data: 150 BPM, speed 6, 16 channels, 16 patterns/orders, 22 instruments,
A minor, 64 bars (~102.4 s), loop restart at order 0.
