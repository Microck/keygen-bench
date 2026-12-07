import sys, json, numpy as np
sys.path.insert(0,'/workspace/src')
import mcp
import wavtool as W, wave, math

c = type("C",(),{"call":staticmethod(mcp.call)})()
print(W and '')
# --- timing test: clicks on each row of an 8-row pattern
rate=44100
click = np.zeros(int(rate*0.004)); click[:int(rate*0.0005)] = 0.9
w=wave.open('/tmp/click.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
w.writeframes((click*32767).astype('<i2').tobytes()); w.close()
c.call('module_new', channels=2, name='calib')
c.call('song_set', bpm=150, speed=6, length=1)
c.call('sample_load', path='/tmp/click.wav', instrument=1, sample=0)
for r in range(8):
    c.call('pattern_set_cell', pattern=0, row=r, channel=0, note='C-5', instrument=1, volume=64)
c.call('pattern_set_length', pattern=0, rows=8)
c.call('order_set', position=0, pattern=0)
c.call('module_render', path='/workspace/tmp/timing.wav', rate=44100, bits=16, amp=16, loops=1)
a, fs, ch = W.read_wav('/workspace/tmp/timing.wav')
o, sm = W.onsets(a, fs, thresh=0.1)
print('onsets(s):', np.round(o,4)[:12])
print('deltas:', np.round(np.diff(o),4)[:12])
print('total frames', len(a)/fs)
