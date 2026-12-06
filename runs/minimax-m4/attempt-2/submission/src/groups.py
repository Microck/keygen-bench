import sys, json, subprocess
sys.path.insert(0,'/workspace/src')
import numpy as np, song, analyze
groups = {
 'drums': (1, 2, 3, 4, 5, 6, 7),
 'bass': (8, 18),
 'arp1': (11,), 'arp2': (12,),
 'lead': (9, 10), 'pad': (13,), 'bell': (14,),
 'fx': (15, 16, 17),
}
allk = [k for g in groups.values() for k in g]
res = {}
for name, keys in groups.items():
    mute = set(k for k in allk if k not in keys)
    song.write('/workspace/build/t/g_%s.xm' % name, mute=mute)
    calls=[{"name":"module_load","arguments":{"path":"/workspace/build/t/g_%s.xm"%name}},
           {"name":"module_render","arguments":{"path":"/workspace/build/t/g_%s.wav"%name,"rate":44100,"bits":16,"amp":32,"loops":1}}]
    json.dump(calls,open('/workspace/build/t/calls.json','w'))
    subprocess.run(['ft2','batch','/workspace/build/t/calls.json'],capture_output=True,text=True)
    x,sr=analyze.load('/workspace/build/t/g_%s.wav'%name)
    row=6*2.5/140
    out=[]
    for i in range(10):
        seg=x[int(i*64*row*sr):int((i+1)*64*row*sr)]
        out.append('%5.1f/%4.1f' % (analyze.db(np.sqrt((seg**2).mean())), analyze.db(np.abs(seg).max())))
    print('%-6s' % name, ' '.join(out))
