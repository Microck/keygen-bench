import numpy as np, wave, os, json, sys
SR=44100
SMP={'lead':'lead.wav','harm':'leadsoft.wav','arp1':'arp.wav','arp2':'arpsoft.wav','bass':'bass16.wav','bassl':'basslong.wav',
     'padL':'pad.wav','padR':'pad.wav','kick':'kick.wav','snare':'snare.wav','hatc':'hatc.wav','hato':'hato.wav',
     'crash':'crash.wav','riser':'riser.wav','impact':'impact.wav','stab':'stab.wav'}
DEF=dict(lead=0.68,harm=0.55,arp1=0.46,arp2=0.58,bass=0.58,bassl=0.66,padL=0.66,padR=0.66,kick=0.62,snare=0.62,
         hatc=0.85,hato=0.80,crash=0.60,riser=0.70,impact=0.65,stab=0.65)
def run(table=None):
    tab=dict(DEF); 
    if table: tab.update(json.loads(table) if isinstance(table,str) else table)
    done={}
    for k,f in SMP.items():
        s=tab[k]
        if f in done:
            src=done[f]
        else:
            w=wave.open('/workspace/proj/smp_orig/'+f,'rb')
            x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.float64)/32768
            w.close(); done[f]=x
        y=np.clip(x*s,-1,1)
        w=wave.open('/workspace/proj/smp/'+f,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((y*32767).astype('<i2').tobytes()); w.close()
    print("rescaled:",tab)
if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)>1 else None)
