# Full composition builder - writes batch JSON for ft2
import json

def midi_to_name(m):
    names=["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"]
    return f"{names[m%12]}-{m//12-1}"

PATTERN_CHORDS=[
 ["Am","Am","F","E"],
 ["Am","Am","F","G"],
 ["Am","F","C","G"],
 ["Dm","Dm","Am","E"],
 ["Am","F","C","G"],
 ["Am","Am","F","E"],
]
ROOT_MIDI={"Am":69,"F":65,"C":60,"G":67,"Dm":62,"E":64}
BASS_ROOT_MIDI={"Am":57,"F":53,"C":48,"G":55,"Dm":50,"E":52}  # bass one octave below pad (bass sample sounds octave-high, so written 55-65Hz sounds 110-130Hz)
# Pad single-note (root, octave up for audibility): pad sample 130Hz, tracker midi 60=130Hz. Root+12 => 260Hz-ish pedal. Use root midi as below (sounds 110-164Hz range? root 69 => 220Hz? Wait pad sample 130Hz at midi60, midi69 = 130*2^(9/12)=219Hz. That's high for pad root. Use root-12 (midi 48-57) => 65-110Hz, too low/muddy with bass. Compromise: pad root at midi root (60-69) sounds 130-220Hz, good mid pad.)
# Chord tones for arp (midi):
ARP_MIDI={
 "Am": [69,72,76,81],
 "F": [65,69,72,77],
 "C": [60,64,67,72],
 "G": [67,71,74,79],
 "Dm": [62,65,69,74],
 "E": [64,68,71,76],
}
# Lead melodies per pattern: list of (bar, row_in_bar, midi, vol_level, vibrato_bool)
# Lead sample 261Hz, midi60=261Hz, midi72=523Hz, midi81=880Hz. Melody range midi 72-84 (C5-C6, 523-1046Hz) - bright chip lead.
# Am pentatonic-ish: A C D E G. F major: F G A C. Etc. Write singable riff, 4 bars.
LEAD_MEL={
 0: [  # intro: sparse call
   (0,0,81,50,False),(0,4,79,50,False),(0,8,76,48,False),(0,12,74,48,False),
   (1,0,76,52,True),(1,6,72,50,False),(1,10,74,50,False),
   (2,0,77,50,False),(2,4,81,50,False),(2,8,79,52,True),
   (3,0,76,50,False),(3,4,71,50,False),(3,8,68,52,True),(3,12,71,48,False),
 ],
 1: [  # verse A: driving riff
   (0,0,81,54,False),(0,2,81,54,False),(0,4,79,54,False),(0,6,76,54,False),(0,8,74,54,False),(0,10,76,54,False),(0,12,79,54,True),
   (1,0,81,54,False),(1,4,76,54,False),(1,8,74,54,False),(1,12,72,54,True),
   (2,0,77,54,False),(2,2,77,54,False),(2,4,81,54,False),(2,6,79,54,False),(2,8,76,54,False),(2,10,77,54,False),(2,12,72,54,True),
   (3,0,79,54,False),(3,2,74,54,False),(3,4,71,54,False),(3,6,67,54,False),(3,8,71,54,False),(3,10,74,54,False),(3,12,79,54,True),
 ],
 2: [  # verse B: higher, answer phrase
   (0,0,84,54,False),(0,4,81,54,False),(0,8,79,54,False),(0,12,81,54,True),
   (1,0,77,54,False),(1,4,81,54,False),(1,8,84,54,False),(1,12,81,54,True),
   (2,0,79,54,False),(2,4,76,54,False),(2,8,79,54,False),(2,12,84,54,True),
   (3,0,83,56,False),(3,2,79,56,False),(3,4,74,56,False),(3,6,79,56,False),(3,8,83,56,False),(3,12,86,58,True),
 ],
 3: [  # breakdown: long notes
   (0,0,74,48,True),(0,8,77,48,True),
   (1,0,81,48,True),(1,8,79,48,True),
   (2,0,81,48,True),(2,8,76,48,True),
   (3,0,71,50,True),(3,8,68,50,True),
 ],
 4: [  # chorus: peak, octave up, denser
   (0,0,81,58,False),(0,1,81,58,False),(0,2,84,58,False),(0,4,81,58,False),(0,6,79,58,False),(0,8,76,58,False),(0,10,79,58,False),(0,12,81,58,True),
   (1,0,77,58,False),(1,2,81,58,False),(1,4,84,58,False),(1,6,81,58,False),(1,8,79,58,False),(1,10,81,58,False),(1,12,84,58,True),
   (2,0,79,58,False),(2,2,79,58,False),(2,4,84,58,False),(2,6,79,58,False),(2,8,76,58,False),(2,10,79,58,False),(2,12,84,58,True),
   (3,0,86,58,False),(3,2,83,58,False),(3,4,79,58,False),(3,6,83,58,False),(3,8,86,58,False),(3,10,83,58,False),(3,12,88,60,True),
 ],
 5: [  # outro: echo intro, ends on E leading back to Am
   (0,0,81,50,False),(0,4,79,50,False),(0,8,76,48,False),
   (1,0,74,48,True),(1,8,76,48,False),
   (2,0,77,50,False),(2,4,76,50,False),(2,8,72,48,False),
   (3,0,71,50,False),(3,4,68,50,False),(3,8,71,52,True),(3,12,73,48,False),
 ],
}

def vol(level): return 16+int(level)

batch=[]
def B(name,args): batch.append({"name":name,"arguments":args})

B("module_new",{"channels":8,"name":"KEYGEN LOOP - A MINOR"})
B("instrument_set",{"instrument":1,"name":"KICK"})
B("sample_load",{"path":"/workspace/work/samples2/kick.wav","instrument":1,"sample":0})
B("sample_set",{"instrument":1,"sample":0,"volume":30})
B("instrument_set",{"instrument":2,"name":"SNARE"})
B("sample_load",{"path":"/workspace/work/samples2/snare.wav","instrument":2,"sample":0})
B("sample_set",{"instrument":2,"sample":0,"volume":26})
B("instrument_set",{"instrument":3,"name":"HATC"})
B("sample_load",{"path":"/workspace/work/samples2/hatc.wav","instrument":3,"sample":0})
B("sample_set",{"instrument":3,"sample":0,"volume":38,"panning":96})
B("instrument_set",{"instrument":4,"name":"HATO"})
B("sample_load",{"path":"/workspace/work/samples2/hato.wav","instrument":4,"sample":0})
B("sample_set",{"instrument":4,"sample":0,"volume":38,"panning":160})
B("instrument_set",{"instrument":5,"name":"BASS"})
B("sample_load",{"path":"/workspace/work/samples2/bass.wav","instrument":5,"sample":0})
B("sample_set",{"instrument":5,"sample":0,"volume":39})
B("instrument_set",{"instrument":6,"name":"BASS2"})
B("sample_load",{"path":"/workspace/work/samples2/bass2.wav","instrument":6,"sample":0})
B("sample_set",{"instrument":6,"sample":0,"volume":39})
B("instrument_set",{"instrument":7,"name":"LEAD"})
B("sample_load",{"path":"/workspace/work/samples2/lead.wav","instrument":7,"sample":0})
B("sample_set",{"instrument":7,"sample":0,"volume":35})
B("sample_set",{"instrument":7,"sample":0,"loop_start":2205,"loop_length":41895,"flags":18})
B("instrument_set",{"instrument":8,"name":"LEAD2"})
B("sample_load",{"path":"/workspace/work/samples2/lead2.wav","instrument":8,"sample":0})
B("sample_set",{"instrument":8,"sample":0,"volume":35})
B("sample_set",{"instrument":8,"sample":0,"loop_start":2205,"loop_length":37485,"flags":18})
B("instrument_set",{"instrument":9,"name":"ARP"})
B("sample_load",{"path":"/workspace/work/samples2/arp.wav","instrument":9,"sample":0})
B("sample_set",{"instrument":9,"sample":0,"volume":38})
B("instrument_set",{"instrument":10,"name":"PAD"})
B("sample_load",{"path":"/workspace/work/samples2/pad.wav","instrument":10,"sample":0})
B("sample_set",{"instrument":10,"sample":0,"volume":38})
B("sample_set",{"instrument":10,"sample":0,"loop_start":13230,"loop_length":61740,"flags":18})
B("instrument_set",{"instrument":11,"name":"CRASH"})
B("sample_load",{"path":"/workspace/work/samples2/crash.wav","instrument":11,"sample":0})
B("sample_set",{"instrument":11,"sample":0,"volume":32})
B("instrument_set",{"instrument":12,"name":"RISER"})
B("sample_load",{"path":"/workspace/work/samples2/riser.wav","instrument":12,"sample":0})
B("sample_set",{"instrument":12,"sample":0,"volume":42})

B("song_set",{"bpm":140,"speed":6,"length":6,"loop_start":0})

cells=[]
def add(pattern,row,channel,note=None,instrument=None,volume=None,effect=None,effect_param=None):
    c={"pattern":pattern,"row":row,"channel":channel}
    if note is not None: c["note"]=note
    if instrument is not None: c["instrument"]=instrument
    if volume is not None: c["volume"]=volume
    if effect is not None: c["effect"]=effect
    if effect_param is not None: c["effect_param"]=effect_param
    cells.append(c)

def drums(pattern, style):
    for bar in range(4):
        b=bar*16
        if style=="intro":
            if bar<2:
                add(pattern,b+0,0,"C-4",1,vol(28))
                add(pattern,b+8,0,"C-4",1,vol(28))
            else:
                for r in [0,4,8,12]: add(pattern,b+r,0,"C-4",1,vol(28))
            if bar>=2:
                add(pattern,b+4,1,"C-4",2,vol(28)); add(pattern,b+12,1,"C-4",2,vol(28))
            for r in [2,6,10,14]: add(pattern,b+r,2,"C-4",3,vol(24))
        elif style=="verse":
            for r in [0,4,8,12]: add(pattern,b+r,0,"C-4",1,vol(28))
            for r in [4,12]: add(pattern,b+r,1,"C-4",2)
            for r in [2,6,10,14]: add(pattern,b+r,2,"C-4",3,vol(34))
            if bar%2==1:
                for r in [1,3,5,7,9,11,13,15]: add(pattern,b+r,2,"C-4",3,vol(16))
            add(pattern,b+14,2,"C-4",4,vol(28))
        elif style=="chorus":
            for r in [0,4,8,12]: add(pattern,b+r,0,"C-4",1,vol(28))
            add(pattern,b+14,0,"C-4",1,vol(34))
            for r in [4,12]: add(pattern,b+r,1,"C-4",2)
            add(pattern,b+15,1,"C-4",2,vol(26))
            for r in range(16):
                v=vol(38) if r%4==2 else vol(22)
                add(pattern,b+r,2,"C-4",3,v)
            add(pattern,b+14,2,"C-4",4,vol(28))
        elif style=="break":
            add(pattern,b+0,0,"C-4",1,vol(28)); add(pattern,b+8,1,"C-4",2,vol(28))
            for r in [4,12]: add(pattern,b+r,2,"C-4",3,vol(22))
        elif style=="outro":
            if bar<3:
                for r in [0,4,8,12]: add(pattern,b+r,0,"C-4",1,vol(28))
                for r in [4,12]: add(pattern,b+r,1,"C-4",2)
                for r in [2,6,10,14]: add(pattern,b+r,2,"C-4",3,vol(34))
            else:
                # last bar: strip to kick + hats, lead into loop
                add(pattern,b+0,0,"C-4",1,vol(28)); add(pattern,b+8,0,"C-4",1,vol(28))
                for r in [2,6,10,14]: add(pattern,b+r,2,"C-4",3,vol(24))

def bassline(pattern, style):
    for bar in range(4):
        b=bar*16
        ch=PATTERN_CHORDS[pattern][bar]
        r=BASS_ROOT_MIDI[ch]
        if style=="intro":
            if bar<2:
                add(pattern,b+0,3,midi_to_name(r),5,vol(28))
                add(pattern,b+8,3,midi_to_name(r+12),5,vol(28))
            else:
                for i,off in enumerate([0,0,12,0,0,7,12,0]):
                    add(pattern,b+i*2,3,midi_to_name(r+off),5,vol(36 if i%2==0 else 30))
        elif style in ("verse","chorus"):
            inst=6 if style=="chorus" else 5
            for i,off in enumerate([0,0,12,0,0,7,12,0]):
                add(pattern,b+i*2,3,midi_to_name(r+off),inst,vol(38 if i%2==0 else 30))
            if bar==3:
                add(pattern,b+15,3,midi_to_name(r+12),inst,vol(28))
        elif style=="break":
            add(pattern,b+0,3,midi_to_name(r),5,vol(44))
            add(pattern,b+10,3,midi_to_name(r+7),5,vol(28))
        elif style=="outro":
            if bar<3:
                for i,off in enumerate([0,0,12,0,0,7,12,0]):
                    add(pattern,b+i*2,3,midi_to_name(r+off),5,vol(52 if i%2==0 else 42))
            else:
                add(pattern,b+0,3,midi_to_name(r),5,vol(44))
                add(pattern,b+8,3,midi_to_name(r+12),5,vol(38))
                # slide to next loop's Am root? Porta to A-4 (69) from E-4 (64): target midi 69 at row 15? Bass root E=64, target Am root 69 is +5 semitones. Porta effect repeated rows 12-15? Simplify: add porta note at row12 targeting A.
                add(pattern,b+12,3,midi_to_name(57),0,effect=3,effect_param=0x10)
                add(pattern,b+13,3,effect=3,effect_param=0x10)
                add(pattern,b+14,3,effect=3,effect_param=0x10)
                add(pattern,b+15,3,effect=3,effect_param=0x10)

def padline(pattern, style):
    # Pad mono root pedal on CH6, one note per bar, retrigger each bar. Volume swell + fade.
    for bar in range(4):
        b=bar*16
        ch=PATTERN_CHORDS[pattern][bar]
        r=ROOT_MIDI[ch]  # pad sample 130Hz: r sounds 130*2^((r-60)/12). r=69 => 219Hz good.
        base=14 if style in ("intro","break") else 18
        add(pattern,b+0,6,midi_to_name(r),10,vol(base))
        add(pattern,b+4,6,volume=vol(base+6))
        add(pattern,b+8,6,volume=vol(base+10))
        add(pattern,b+12,6,volume=vol(base+12))
        add(pattern,b+14,6,volume=vol(base+6))
        add(pattern,b+15,6,volume=vol(base-4))

def arpline(pattern, style):
    # 16th arpeggio on CH5, chord tones cycling up-down. Volume varies, panning ping-pong via effect 8? Effect 8 param is absolute pan (0x40 left, 0xC0 right). Alternate per note: even notes pan left (0x60), odd pan right (0xA0)? That would be fast ping-pong, keygen-like. Test: effect 8 with note retrigger each row - pan set at note start persists until next note (1 row). Good.
    for bar in range(4):
        b=bar*16
        ch=PATTERN_CHORDS[pattern][bar]
        tones=ARP_MIDI[ch]  # 4 tones
        seq=[0,1,2,3,2,1,0,1,2,3,2,1,0,1,2,3]  # indices into tones, 16 steps
        if style=="intro":
            # only bars 2-3, 8ths
            if bar<2: continue
            for step in range(0,16,2):
                idx=seq[step]
                midi=tones[idx]
                pan=0x40 if (step//2)%2==0 else 0xC0
                add(pattern,b+step,5,midi_to_name(midi),9,vol(34),effect=8,effect_param=pan)
        elif style=="break":
            # sparse arp, quarter notes
            for step in [0,4,8,12]:
                midi=tones[seq[step]]
                add(pattern,b+step,5,midi_to_name(midi),9,vol(34))
        else:
            # full 16ths
            for step in range(16):
                midi=tones[seq[step]]
                v=vol(34) if step%4==0 else vol(26)
                pan=0x35 if step%2==0 else 0xCB
                if style=="chorus":
                    v=vol(38) if step%4==0 else vol(28)
                add(pattern,b+step,5,midi_to_name(midi),9,v,effect=8,effect_param=pan)

def leadline(pattern, style):
    for (bar,row_in_bar,midi,vlevel,vib) in LEAD_MEL[pattern]:
        inst=8 if style=="chorus" else 7
        if pattern in (1,2) and bar>=2:
            inst=8
        b=bar*16+row_in_bar
        # vibrato: effect 4 param 0x64 (depth 6, rate 4?) repeated for 4 rows after note (or until next note). Add vibrato cells.
        if vib:
            add(pattern,b,4,midi_to_name(midi),inst,vol(vlevel-16),effect=4,effect_param=0x64)
            for rr in [1,2,3]:
                # only if no other lead note in between - our melodies have gaps >=4 rows for vib notes, safe
                add(pattern,b+rr,4,effect=4,effect_param=0x64)
        else:
            add(pattern,b,4,midi_to_name(midi),inst,vol(vlevel-16))

def fxline(pattern, style):
    # CH7: crash at section starts, riser before chorus
    if pattern==0 and style=="intro":
        add(pattern,0,7,"C-4",11,vol(26))
    if pattern==1:
        add(pattern,0,7,"C-4",11,vol(28))
    if pattern==4:
        add(pattern,0,7,"C-4",11,vol(28))
    if pattern==3:
        # riser in last bar of breakdown (starts bar3 row0, 1.5s ~14 rows)
        add(pattern,48,7,"C-4",12,vol(30))
    if pattern==5:
        add(pattern,0,7,"C-4",11,vol(26))

# --- V2 additions: P5 loop fade, P3 fill, hat panning ---
def hat_pan(pattern):
    # Alternate hat pan per note (effect 8). Hats are on CH2; add pan effect cells? Effect must be in same cell as note to take effect at note start? Earlier paneff test: effect in note cell worked. Effect-only cells after note may also work (effect repeated pattern). Simplest: modify hat cells to include effect? Our drums() already added hat notes without effect. Adding separate effect-only cells at same row would OVERWRITE note cell (pattern_set_cell sets whole cell). So cannot add pan via separate cell at same row. Alternative: set hat SAMPLE panning (instr 3/4) to mild off-center (e.g., 100 and 156) for slight stereo offset. Do that in batch via sample_set panning after sample_load. Handled below by extra batch calls.
    pass

STYLES=["intro","verse","verse","break","chorus","outro"]
for p in range(6):
    drums(p, STYLES[p])
    bassline(p, STYLES[p])
    padline(p, STYLES[p])
    arpline(p, STYLES[p])
    leadline(p, STYLES[p])
    fxline(p, STYLES[p])

# P5 final fade: rows 62-63 volume mutes/fades on all channels (pattern 5 = index 5, rows 62,63)
# CH0 kick silent already (no notes after row56), CH1 snare silent, CH2 hats: mute at 62,63 to avoid hat tail? Hats at rows 62? P5 outro hats at b+2,6,10,14 per bar, last bar no hats (outro bar3 only kick). So CH0-2 already quiet.
# CH3 bass porta 60-63: fade volume at 62,63 (volume-only cells overwrite porta effect cells at those rows! Porta repeats at 61,62,63 currently. Overwriting 62,63 with volume-only would stop porta progression for last 2 rows (porta would freeze). Instead fade AFTER porta completes? Porta target reached by row62? Porta speed 0x10, distance 5 semitones, needs ~? Earlier porta 0x20 reached octave in 2 rows. 0x10 slower, maybe 3-4 rows. Fading at 62-63 (last 2 rows) may freeze porta short of target. Alternative: keep porta to end (row63), accept bass tail at loop (bass sample at low pitch, amplitude moderate, loop to P0 bass note retrigger cuts it - cut click minimal if bass amplitude low at end? Bass porta note sustains (loop? No, bass sample non-looping 0.45s, porta started at row60 (0.64s before loop), sample would have ended naturally 0.45s after start (row ~64) - actually bass sample launched at row48 (note) + porta shifts pitch but sample position continues? Porta changes playback rate, sample end time shifts. Complex. Simplest robust loop: mute bass/lead/pad/arp at row63 only (last row, 0.107s silence) - porta frozen 1 row early (target nearly reached, inaudible difference), lead faded 1 row, pad faded, arp muted. Loop plays clean from near-silence.
# Implement: volume=16 (mute) at row63 for CH3,4,5,6. CH7 riser/crash silent. CH0 kick: add mute at row63 (no notes, but mute ensures no tail).
for ch in [0,3,4,5,6]:
    add(5,63,ch,volume=16)
# Also fade CH3/4 at row62 to partial (vol 30) for smooth decay (overwrites porta/vib effect at row62 - acceptable, effects already mostly complete)
add(5,62,3,volume=30)
add(5,62,4,volume=30)
add(5,62,6,volume=22)

# P3 fill: add lead ghost notes in gaps (bars 0-1 rows 4,12) to reduce silence dips
# P3 lead currently: (0,0),(0,8),(1,0),(1,8),(2,0),(2,8),(3,0),(3,8). Add quiet echoes at +4 rows.
fill_notes=[(0,4,72,36),(0,12,74,36),(1,4,76,36),(1,12,74,36)]
for (bar,rw,midi,vl) in fill_notes:
    add(3,bar*16+rw,4,midi_to_name(midi),7,vol(vl),effect=4,effect_param=0x64)

for c in cells:
    B("pattern_set_cell",c)
for p in range(6):
    B("pattern_set_length",{"pattern":p,"rows":64})
    B("order_set",{"position":p,"pattern":p})

with open("/workspace/work/tune_batch.json","w") as f:
    json.dump(batch,f)
print(f"batch calls: {len(batch)} cells: {len(cells)}")
# Save cells for inspection
import collections
print(collections.Counter([c["pattern"] for c in cells]))

