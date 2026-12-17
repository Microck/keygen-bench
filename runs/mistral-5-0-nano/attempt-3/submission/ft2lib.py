import numpy as np, base64, json, os, subprocess, sys

SR = 44100
WORK = "/workspace/work"

def ft2_call(tool, args):
    r = subprocess.run(["ft2","call",tool,json.dumps(args)], capture_output=True, text=True)
    if r.returncode != 0:
        print("FT2 ERR", tool, r.stderr[-300:], r.stdout[-300:])
    return r.stdout

def ft2_batch_file(calls, chunk=300):
    outs=[]
    for i in range(0, len(calls), chunk):
        path = os.path.join(WORK, "_batch.json")
        json.dump(calls[i:i+chunk], open(path,"w"))
        r = subprocess.run(["ft2","batch",path], capture_output=True, text=True)
        if r.returncode != 0:
            print("FT2 BATCH ERR", r.stderr[-400:])
        outs.append(r.stdout)
    return outs

def delta_encode(xi):
    """Encode so that after the bridge's delta-encode, we get xi back.
    Bridge stores: out[0]=in[0], out[i]=in[i]-in[i-1].
    We want out == xi  =>  in[0]=xi[0], in[i]=xi[i]+in[i-1] => in = cumsum(xi)?? No:
    out[i] = in[i]-in[i-1] = xi[i]  => in[i] = xi[i] + in[i-1] => in = cumsum(xi).
    But cumsum can overflow int16. Instead we send the SECOND difference:
    We want the *decoded* signal (after the player's delta decode) to equal xi.
    Player decodes: sig[0]=out[0], sig[i]=sig[i-1]+out[i].
    So we need out = delta(xi). And bridge encodes in -> out = delta(in).
    Therefore delta(in) = delta(xi) => in = xi + const. So sending in = xi works!
    Wait: that means we should send xi directly (raw int16), and the bridge will delta-encode it,
    and the player will delta-decode it back to xi. Let's verify: out = delta(xi); player: sig[i]=sig[i-1]+out[i] => sig = cumsum(delta(xi)) = xi. YES!
    So: send raw xi as int16 PCM. Simple!
    """
    return np.asarray(xi, dtype=np.int16)

def make_sample(inst, slot, pcm_float, name="s", volume=64, panning=128, relnote=0,
                loop_start=0, loop_len=None, flags=16, finetune=0):
    x = np.asarray(pcm_float, dtype=np.float64)
    x = np.clip(x, -1.0, 1.0)
    xi = (x*32767).astype(np.int64)
    raw = xi.astype(np.int16)   # send raw; bridge delta-encodes; player delta-decodes -> xi
    b64 = base64.b64encode(raw.tobytes()).decode()
    if loop_len is None:
        loop_len = len(xi)
    calls = [
        {"name":"sample_create_from_pcm","arguments":{
            "instrument":inst,"sample":slot,"pcm":b64,"encoding":"int16","name":name}},
        {"name":"sample_set","arguments":{
            "instrument":inst,"sample":slot,"name":name,"volume":volume,
            "panning":panning,"finetune":finetune,"relative_note":relnote,
            "loop_start":loop_start,"loop_length":loop_len,"flags":flags}}
    ]
    ft2_batch_file(calls, chunk=2)
    return len(xi)

def set_cell(pat,row,ch,note=None,inst=None,vol=None,eff=None,param=None):
    args = {"pattern":pat,"row":row,"channel":ch}
    if note is not None: args["note"]=note
    if inst is not None: args["instrument"]=inst
    if vol is not None: args["volume"]=vol
    if eff is not None: args["effect"]=eff
    if param is not None: args["effect_param"]=param
    ft2_call("pattern_set_cell", args)

def set_cells(cells, chunk=300):
    calls = [{"name":"pattern_set_cell","arguments":c} for c in cells]
    ft2_batch_file(calls, chunk)

def render(path, rate=44100, bits=16, loops=1, amp=16):
    return ft2_call("module_render", {"path":path,"rate":rate,"bits":bits,"loops":loops,"amp":amp})

def analyze_wav(path):
    import wave
    w = wave.open(path)
    n = w.getnframes(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(n), dtype=np.int16)
    a = a.reshape(-1, ch).astype(np.float32)/32768.0
    return a, w.getframerate()

# DSP
def t_axis(dur, sr=SR): return np.arange(int(dur*sr))/sr
def sine(f, dur, sr=SR, phase=0.0): return np.sin(2*np.pi*f*t_axis(dur,sr)+phase)
def saw(f, dur, sr=SR):
    t=t_axis(dur,sr); return 2*((f*t)%1.0)-1
def square(f, dur, sr=SR, duty=0.5):
    t=t_axis(dur,sr); return np.where((f*t)%1.0<duty,1.0,-1.0)
def noise(dur, sr=SR, seed=0):
    rng=np.random.default_rng(seed); return rng.uniform(-1,1,int(dur*sr))
def lp(x, cutoff, sr=SR):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr)
    return np.fft.irfft(X/np.sqrt(1.0+(f/cutoff)**4), len(x))
def hp(x, cutoff, sr=SR):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr)
    return np.fft.irfft(X/np.sqrt(1.0+(cutoff/np.maximum(f,1e-9))**4), len(x))
def bp(x, lo, hi, sr=SR):
    X=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/sr)
    H=1.0/np.sqrt(1.0+(lo/np.maximum(f,1e-9))**4)/np.sqrt(1.0+(f/hi)**4)
    return np.fft.irfft(X*H, len(x))
def env_adsr(n,a=0.005,d=0.1,s=0.7,r=0.2,sr=SR):
    a_n=max(1,int(a*sr)); d_n=max(1,int(d*sr)); r_n=max(1,int(r*sr))
    sus_n=max(0,n-a_n-d_n-r_n)
    e=np.concatenate([np.linspace(0,1,a_n),np.linspace(1,s,d_n),np.full(sus_n,s),np.linspace(s,0,r_n)])
    if len(e)<n: e=np.concatenate([e,np.zeros(n-len(e))])
    return e[:n]
def expdec(n,tau=0.2,sr=SR): return np.exp(-np.arange(n)/(tau*sr))
def norm(x,peak=0.9):
    m=np.max(np.abs(x)); return x*(peak/m) if m>1e-9 else x
def fade(x,fin=0.002,fout=0.01,sr=SR):
    x=x.copy(); ni=int(fin*sr); no=int(fout*sr)
    if ni>0: x[:ni]*=np.linspace(0,1,ni)
    if no>0: x[-no:]*=np.linspace(1,0,no)
    return x

NOTES=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def midi_freq(m): return 440.0*2**((m-69)/12)
def note_str(m): return NOTES[m%12]+'-'+str(m//12-1)
def str_to_midi(s):
    s=s.replace('-','#')
    if s[1]=='#': name=s[:2]; octv=int(s[2:])
    else: name=s[0]; octv=int(s[1:])
    return (octv+1)*12+NOTES.index(name)
