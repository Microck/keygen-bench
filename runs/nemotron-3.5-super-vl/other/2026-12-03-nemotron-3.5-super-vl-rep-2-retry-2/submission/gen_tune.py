import numpy as np, base64, json, math

SR = 8363          # engine assumes this sample rate; generate at unity so note 49 = recorded pitch
def to_pcm(x):
    x = np.clip(x, -1, 1)
    return base64.b64encode((x*32767).astype(np.int16).tobytes()).decode()

def fade(x, fi_ms=5, fo_ms=80):
    n = len(x)
    fi = int(SR*fi_ms/1000); fo = int(SR*fo_ms/1000)
    x[:fi] *= np.linspace(0,1,fi)
    x[-fo:] *= np.linspace(1,0,fo)
    return x

samples = {}
t = np.arange(int(SR*0.35))/SR
samples[1] = fade(0.45*np.sign(np.sin(2*np.pi*440*t)))                      # square lead, 440 Hz
t = np.arange(int(SR*0.45))/SR
samples[2] = fade(0.4*((2*(t*110 % 1))-1), fo_ms=150)                        # saw bass, 110 Hz
rng = np.random.default_rng(42)
n = int(SR*0.25)
samples[3] = fade(0.5*rng.standard_normal(n)*np.exp(-np.arange(n)/(SR*0.055)), fi_ms=2, fo_ms=120)  # snare
n = int(SR*0.35)
t = np.arange(n)/SR
f = 170*(40/170)**(t/0.35)
samples[4] = fade(0.6*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-np.arange(n)/(SR*0.13)), fi_ms=2, fo_ms=200)  # kick
n = int(SR*0.12)
h = np.diff(np.concatenate([[0], 0.45*rng.standard_normal(n)*np.exp(-np.arange(n)/(SR*0.022))]))*0.7
samples[5] = fade(h, fi_ms=1, fo_ms=90)                                      # hihat
for k in samples:
    pk = np.abs(samples[k]).max()
    if pk > 0.9: samples[k] *= 0.9/pk

def note_for_hz(f, ref=110.0, refnote=49):
    return int(round(refnote + 12*math.log2(f/ref)))

calls = [
  {"name":"module_new","arguments":{"channels":6,"name":"keygen loop"}},
]
names = ["square lead","chord arp","bass saw","kick","snare","hihat"]
pan   = {1:90, 2:170, 3:128, 4:128, 5:128, 6:128}
for i in range(1,6):
    calls.append({"name":"instrument_set","arguments":{"instrument":i,"name":names[i-1]}})
    calls.append({"name":"sample_create_from_pcm","arguments":{"instrument":i,"sample":0,"pcm":to_pcm(samples[i]),"encoding":"int16","name":"s"+str(i)}})
    calls.append({"name":"sample_set","arguments":{"instrument":i,"sample":0,"volume":64,"relative_note":0,"finetune":0,"panning":pan[i]}})

calls.append({"name":"song_set","arguments":{"bpm":150,"speed":6,"length":2,"loop_start":0}})
calls.append({"name":"order_set","arguments":{"position":0,"pattern":0}})
calls.append({"name":"order_set","arguments":{"position":1,"pattern":1}})
calls.append({"name":"pattern_set_length","arguments":{"pattern":0,"rows":64}})
calls.append({"name":"pattern_set_length","arguments":{"pattern":1,"rows":64}})

# bass roots in note numbers (note 49 = A2 at 110 Hz)
roots0 = [49,49,47,45,44,44,45,47, 49,49,47,45,44,44,45,47]          # A A G F | E E F G x2
roots1 = [45,45,44,42,40,40,42,44, 45,45,44,42,40,40,44,49]          # F F E D | C C D E | F F E D | C C E A
ARP_MINOR = 0x37
def cell(pat,row,ch,note,instr,vol,eff=0,par=0):
    calls.append({"name":"pattern_set_cell","arguments":{"pattern":pat,"row":row,"channel":ch,"note":note,"instrument":instr,"volume":vol,"effect":eff,"effect_param":par}})

for pat, roots in ((0, roots0), (1, roots1)):
    for g in range(15 if pat == 1 else 16):
        r = roots[g]; row = g*4
        cell(pat, row, 2, r, 2, 58)                                 # bass
        if pat == 0:
            for k,ln in enumerate([r, r+3, r+7, r+12]):             # lead: minor arp up
                cell(pat, row+k, 0, ln, 1, 60)
        else:
            for k,ln in enumerate([r, r+7, r+12, r+7]):             # lead: open arp
                cell(pat, row+k, 0, ln, 1, 60)
        cell(pat, row, 1, r, 2, 42, 0, ARP_MINOR)                   # chord stab (minor triad)
for pat in (0, 1):
    for row in range(0, 64, 4):
        cell(pat, row, 3, 49, 4, 64)                                # kick
    for row in (8, 24, 40, 56):
        cell(pat, row, 4, 49, 5, 52)                                # snare
    for row in range(2, 64, 4):
        cell(pat, row, 5, 49, 6, 34)                                # hihat
# clean tail for seamless loop
for row in range(60, 64):
    for ch in range(6):
        calls.append({"name":"cell_clear","arguments":{"pattern":1,"row":row,"channel":ch}})

calls.append({"name":"song_set","arguments":{"bpm":150,"speed":6,"length":2,"loop_start":0}})
with open('/workspace/work/tune_batch.json','w') as f:
    json.dump(calls,f)
print("calls:", len(calls))
