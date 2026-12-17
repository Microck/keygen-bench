import sys, os, json, numpy as np
sys.path.insert(0,'/workspace/work')
import mk, synth as S
import subprocess

SR = 44100
BPM = 132
SPEED = 6
ROWS = 16
TICK = 2.5/BPM
ROW_DUR = SPEED*TICK
BAR_DUR = ROWS*ROW_DUR   # 1.8181818 s

def midi_to_xm(m):
    names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    return names[m%12]+'-'+str(m//12-1)
def midi_freq(m): return 440.0*2**((m-69)/12)
def step_of_xm(n): return S.STEP0 * 2**((n-48)/12)
def xm_octave_of_midi(m): return (m-12)//12

def build_instruments():
    inst = {}
    # ---- Lead saw: baked at A-4 (XM 57), duration 0.42s at A-4 ----
    cf = S.content_freq_for(440.0, 'A-4')
    L = int(0.42 * SR * step_of_xm(57))
    t = np.arange(L)/SR
    x = 2*((cf*t)%1.0)-1
    x = S.lp(x, min(cf*10, 14000))
    x *= np.exp(-t/0.30)
    fo=min(int(0.06*SR), L//4); x[-fo:]*=np.linspace(1,0,fo)
    x = S.norm(x, 0.85)
    mk.make_sample(1,0,x,'lead_saw',volume=64,panning=128,loop_start=0,loop_len=L,flags=16); inst['lead']=1
    # ---- Pluck arp: baked at A-4, duration 0.22s at A-4 ----
    cf = S.content_freq_for(440.0, 'A-4')
    L = int(0.22 * SR * step_of_xm(57))
    t = np.arange(L)/SR
    x=np.zeros(L)
    for k in range(1,8):
        amp=(0.55**(k-1))/k
        tau=0.06/(1+0.6*(k-1))
        x += amp*np.sin(2*np.pi*cf*k*t)*np.exp(-t/tau)
    fo=min(int(0.04*SR), L//4); x[-fo:]*=np.linspace(1,0,fo)
    x = S.norm(x, 0.75)
    mk.make_sample(2,0,x,'pluck',volume=32,panning=96,loop_start=0,loop_len=L,flags=16); inst['pluck']=2
    # ---- Bass: per-XM-octave samples, duration 0.24s at each octave root ----
    def make_bass(inst_id, name, ref_xm, target_freq, dur, volume=40, pan=128):
        cf = target_freq / step_of_xm(ref_xm)
        L = int(dur * SR * step_of_xm(ref_xm))
        t = np.arange(L)/SR
        x = np.sin(2*np.pi*cf*t)+0.35*np.sin(2*np.pi*2*cf*t)+0.15*np.sin(2*np.pi*3*cf*t)
        x *= np.exp(-t/(dur*0.8))
        fo=min(int(0.03*SR), L//4); x[-fo:]*=np.linspace(1,0,fo)
        x = S.norm(x, 0.9)
        mk.make_sample(inst_id,0,x,name,volume=volume,panning=pan,loop_start=0,loop_len=L,flags=16)
    make_bass(3,'bass_o2',24,65.41,0.24)
    make_bass(4,'bass_o3',36,130.81,0.24)
    make_bass(5,'bass_o4',48,261.63,0.24)
    inst['bass_o2']=3; inst['bass_o3']=4; inst['bass_o4']=5
    # ---- Pad: per-XM-octave samples, retriggered on quarter notes, duration 0.44s ----
    def make_pad(inst_id, name, ref_xm, target_freq, dur, volume, kind='saw', pan=128):
        cf = target_freq / step_of_xm(ref_xm)
        L = int(dur * SR * step_of_xm(ref_xm))
        t = np.arange(L)/SR
        if kind=='saw':
            x=np.zeros(L)
            for d in [-0.006,0.0,0.006]:
                f=cf*(1+d)
                x += 2*((f*t+0.13)%1.0)-1
            x/=3.0
            x = S.lp(x, min(cf*8, 8000))
        elif kind=='tri':
            p=(cf*t)%1.0
            x = 4*np.abs(p-0.5)-1
            x = S.lp(x, min(cf*5, 6000))
        else:
            x = np.sin(2*np.pi*cf*t) + 0.5*np.sin(2*np.pi*2*cf*t) + 0.25*np.sin(2*np.pi*3*cf*t)
        a=int(0.03*SR); x[:a]*=np.linspace(0,1,a)
        fo=min(int(0.06*SR), L//4); x[-fo:]*=np.linspace(1,0,fo)
        x = S.norm(x, 0.55)
        mk.make_sample(inst_id,0,x,name,volume=volume,panning=pan,loop_start=0,loop_len=L,flags=16)
    make_pad(6,'pad_o4',48,261.63,0.44,48,'saw',pan=64)
    make_pad(7,'pad_o5',60,523.25,0.44,48,'saw',pan=192)
    make_pad(8,'tri_o4',48,261.63,0.44,44,'tri',pan=160)
    make_pad(9,'tri_o5',60,523.25,0.44,44,'tri',pan=96)
    make_pad(10,'sub_o3',36,130.81,0.44,40,'sine',pan=128)
    make_pad(11,'sub_o4',48,261.63,0.44,40,'sine',pan=128)
    inst['pad_o4']=6; inst['pad_o5']=7; inst['tri_o4']=8; inst['tri_o5']=9
    inst['sub_o3']=10; inst['sub_o4']=11
    # ---- Drums: baked at C-4, durations scaled by STEP0 ----
    x = S.norm(S.make_kick(dur=0.30*S.STEP0), 0.95)
    mk.make_sample(12,0,x,'kick',volume=60,panning=128,loop_start=0,loop_len=len(x),flags=16); inst['kick']=12
    x = S.norm(S.make_snare(dur=0.25*S.STEP0), 0.8)
    mk.make_sample(13,0,x,'snare',volume=52,panning=128,loop_start=0,loop_len=len(x),flags=16); inst['snare']=13
    x = S.norm(S.make_hat(dur=0.08*S.STEP0), 0.6)
    mk.make_sample(14,0,x,'hat',volume=36,panning=160,loop_start=0,loop_len=len(x),flags=16); inst['hat']=14
    x = S.norm(S.make_crash(dur=1.2*S.STEP0), 0.7)
    mk.make_sample(15,0,x,'crash',volume=44,panning=128,loop_start=0,loop_len=len(x),flags=16); inst['crash']=15
    # ---- Bell: baked at E-5 (XM 64), duration 0.5s ----
    cf = S.content_freq_for(659.25, 'E-5')
    L = int(0.5 * SR * step_of_xm(64))
    t = np.arange(L)/SR
    x = np.sin(2*np.pi*cf*t)*np.exp(-t/0.2) + 0.4*np.sin(2*np.pi*2.01*cf*t)*np.exp(-t/0.12) + 0.2*np.sin(2*np.pi*3.02*cf*t)*np.exp(-t/0.06)
    fo=min(int(0.08*SR), L//4); x[-fo:]*=np.linspace(1,0,fo)
    x = S.norm(x, 0.7)
    mk.make_sample(16,0,x,'bell',volume=44,panning=192,loop_start=0,loop_len=L,flags=16); inst['bell']=16
    # ---- Riser ----
    n=int(1.0*SR)
    nz = S.noise(1.0, SR, 11)
    lo = S.bp(nz, 300, 2000); hi = S.bp(nz, 2000, 9000)
    w = np.linspace(0,1,n)
    x = (lo*(1-w) + hi*w)*np.linspace(0,1,n)**2
    x = S.norm(x, 0.5)
    mk.make_sample(17,0,x,'riser',volume=36,panning=64,loop_start=0,loop_len=len(x),flags=16); inst['riser']=17
    # ---- Square lead: baked at A-4, duration 0.42s ----
    cf = S.content_freq_for(440.0, 'A-4')
    L = int(0.42 * SR * step_of_xm(57))
    t = np.arange(L)/SR
    x = np.where((cf*t)%1.0<0.35, 1.0, -1.0)
    x = S.lp(x, min(cf*6, 9000))
    x *= np.exp(-t/0.30)
    fo=min(int(0.06*SR), L//4); x[-fo:]*=np.linspace(1,0,fo)
    x = S.norm(x, 0.6)
    mk.make_sample(18,0,x,'square_lead',volume=40,panning=96,loop_start=0,loop_len=L,flags=16); inst['square']=18
    return inst

def bass_inst_for_midi(m):
    o = xm_octave_of_midi(m)
    if o <= 2: return 'bass_o2'
    if o == 3: return 'bass_o3'
    return 'bass_o4'

def pad_inst_for_midi(m, kind):
    o = xm_octave_of_midi(m)
    if kind=='pad': return 'pad_o4' if o <= 4 else 'pad_o5'
    if kind=='tri': return 'tri_o4' if o <= 4 else 'tri_o5'
    if kind=='sub': return 'sub_o3' if o <= 3 else 'sub_o4'

CH_LEAD, CH_ARP, CH_BASS, CH_PAD = 0,1,2,3
CH_KICK, CH_SNARE, CH_HAT, CH_PERC = 4,5,6,7
CH_SUB, CH_BELL, CH_RISER = 8,9,10
CH_LEAD2, CH_PAD2 = 11,12

PROG = [
    ('Am', 57), ('F', 53), ('C', 48), ('G', 55),
    ('Am', 57), ('F', 53), ('C', 48), ('G', 55),
]
CHORD_TONES = {'Am':[57,60,64], 'F':[53,57,60], 'C':[48,52,55], 'G':[55,59,62]}

MELODY = {
    0: [(0, 76, 2), (2, 72, 2), (4, 69, 4), (8, 72, 2), (10, 76, 2), (12, 79, 4)],
    1: [(0, 77, 2), (2, 76, 2), (4, 72, 4), (8, 69, 2), (10, 72, 2), (12, 76, 4)],
    2: [(0, 76, 2), (2, 74, 2), (4, 72, 4), (8, 67, 2), (10, 72, 2), (12, 74, 4)],
    3: [(0, 74, 2), (2, 71, 2), (4, 67, 4), (8, 71, 2), (10, 74, 2), (12, 79, 4)],
    4: [(0, 81, 2), (2, 79, 2), (4, 76, 4), (8, 72, 2), (10, 76, 2), (12, 81, 4)],
    5: [(0, 77, 2), (2, 76, 2), (4, 72, 4), (8, 69, 2), (10, 72, 2), (12, 77, 4)],
    6: [(0, 76, 2), (2, 74, 2), (4, 72, 4), (8, 67, 2), (10, 72, 2), (12, 76, 4)],
    7: [(0, 74, 2), (2, 71, 2), (4, 67, 4), (8, 71, 2), (10, 74, 2), (12, 71, 4)],
}

def build_patterns(inst):
    pats=[]
    for bar in range(8):
        cells={}
        chord_name, root = PROG[bar]
        tones = CHORD_TONES[chord_name]
        # Bass: quarter notes (rows 0,4,8,12)
        bass_pat = [0, 0, 12, 7]
        for i, off in enumerate(bass_pat):
            r = i*4
            m = root - 12 + off
            cells[(r, CH_BASS)] = {"note": midi_to_xm(m), "instrument": inst[bass_inst_for_midi(m)], "volume": 40}
        # Pad: quarter notes (rows 0,4,8,12), per-octave instruments
        pad_notes = [tones[0]+12, tones[2]+12, tones[0]+12, tones[2]+12]
        for i, m in enumerate(pad_notes):
            r = i*4
            cells[(r, CH_PAD)] = {"note": midi_to_xm(m), "instrument": inst[pad_inst_for_midi(m,'pad')], "volume": 48}
        tri_notes = [tones[1]+12]*4
        for i, m in enumerate(tri_notes):
            r = i*4
            cells[(r, CH_PAD2)] = {"note": midi_to_xm(m), "instrument": inst[pad_inst_for_midi(m,'tri')], "volume": 44}
        sub_notes = [tones[0]]*4
        for i, m in enumerate(sub_notes):
            r = i*4
            cells[(r, CH_SUB)] = {"note": midi_to_xm(m), "instrument": inst[pad_inst_for_midi(m,'sub')], "volume": 40}
        # Arp: 12 notes (rows 0..11)
        arp_seq = [tones[0]+12, tones[1]+12, tones[2]+12, tones[1]+12]*3
        for i, m in enumerate(arp_seq):
            cells[(i, CH_ARP)] = {"note": midi_to_xm(m), "instrument": inst['pluck'], "volume": 32}
        # Lead melody
        for (r, m, ln) in MELODY[bar]:
            cells[(r, CH_LEAD)] = {"note": midi_to_xm(m), "instrument": inst['lead'], "volume": 64}
        # Drums: kick only on rows 0 and 8 (beats 1 and 3)
        for r in [0, 8]:
            cells[(r, CH_KICK)] = {"note": "C-4", "instrument": inst['kick'], "volume": 60}
        for r in [4, 12]:
            cells[(r, CH_SNARE)] = {"note": "C-4", "instrument": inst['snare'], "volume": 52}
        for r in range(0,14,2):
            cells[(r, CH_HAT)] = {"note": "C-4", "instrument": inst['hat'], "volume": 36}
        if bar in (0,4):
            cells[(0, CH_PERC)] = {"note": "C-4", "instrument": inst['crash'], "volume": 44}
        pats.append(cells)
    return pats

def main():
    subprocess.run(['ft2','call','module_new',json.dumps({'channels':16,'name':'Keygen Tune'})],capture_output=True)
    inst = build_instruments()
    pats = build_patterns(inst)
    for p in range(8):
        mk.ft2_call('pattern_set_length', {'pattern':p, 'rows': ROWS})
    allcells=[]
    for p, cells in enumerate(pats):
        for (row,ch), c in cells.items():
            args = {"pattern":p,"row":row,"channel":ch}; args.update(c)
            allcells.append(args)
    mk.set_cells(allcells, chunk=300)
    mk.ft2_call('song_set', {'bpm':BPM,'speed':SPEED,'length':8,'loop_start':0})
    for i in range(8):
        mk.ft2_call('order_set', {'position':i,'pattern':i})
    mk.ft2_call('module_save', {'path':'/workspace/work/tune_v15.xm'})
    mk.render('/workspace/work/tune_v15.wav')
    a,sr = mk.analyze_wav('/workspace/work/tune_v15.wav')
    n=a.shape[0]
    print('dur', n/sr, 'peak', np.abs(a).max(), 'rms', np.sqrt((a**2).mean()))
    print('last sample', a[-1,0], 'first sample', a[0,0], 'discontinuity', abs(a[-1,0]-a[0,0]))
    print('last 0.1s rms', np.sqrt((a[-int(0.1*sr):,0]**2).mean()))
    for b in range(8):
        seg = a[int(b*BAR_DUR*sr):int((b+1)*BAR_DUR*sr),0]
        Sp=np.abs(np.fft.rfft(seg*np.hanning(len(seg)), n=1<<18))
        fr=np.fft.rfftfreq(1<<18,1/sr)
        def energy(t):
            i=np.argmin(np.abs(fr-t))
            return float(Sp[max(0,i-4):i+5].max())
        notes = [m for (r,m,ln) in MELODY[b]]
        exp = sorted(set(round(midi_freq(m),1) for m in notes))
        got = [(e, round(energy(e),0)) for e in exp]
        print('bar',b, PROG[b][0], 'melody exp', exp, 'energy', got)

if __name__=='__main__':
    main()
