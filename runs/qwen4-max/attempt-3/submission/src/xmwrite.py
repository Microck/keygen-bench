import struct, numpy as np

def pack_pattern(rows, channels, cells):
    # cells: dict (row,ch) -> (note, ins, vol, eff, param)
    data=bytearray()
    for r in range(rows):
        for c in range(channels):
            note,ins,vol,eff,param=cells.get((r,c),(0,0,0,0,0))
            if note==0 and ins==0 and vol==0 and eff==0 and param==0:
                data.append(0x80)
            else:
                flags=0x80
                if note: flags|=1
                if ins: flags|=2
                if vol: flags|=4
                if eff: flags|=8
                if param: flags|=16
                # if eff present but param 0, still need param byte? XM: if effect present, param always present? Actually bit4 indicates param present; if effect present and param 0, can omit param? Spec: if bit3 set, bit4 must be set? Let's always include param if eff.
                if eff:
                    flags|=16
                data.append(flags)
                if note: data.append(note)
                if ins: data.append(ins)
                if vol: data.append(vol)
                if eff: data.append(eff)
                if flags&16: data.append(param)
    return bytes(data)

def make_xm(path, name, channels, bpm, speed, orders, patterns, instruments):
    # patterns: list of (rows, cells)
    # instruments: list of dict(name, samples=[dict(name, data(bytes delta), loop_start, loop_length, flags, volume, panning, rel, finetune)])
    patnum=len(patterns)
    insnum=len(instruments)
    songlen=len(orders)
    hdr=bytearray()
    hdr+=b'Extended Module: '
    hdr+=name.encode('latin1')[:20].ljust(20,b' ')
    hdr+=b'\x1a'
    hdr+=b'Python XM Writer    '[:20].ljust(20,b' ')
    hdr+=struct.pack('<H',0x0104)
    hdr+=struct.pack('<I',276)
    hdr+=struct.pack('<8H',songlen,0,channels,patnum,insnum,1,speed,bpm)
    orderbytes=bytes(orders)+bytes(256-songlen)
    hdr+=orderbytes
    assert len(hdr)==336
    out=bytearray(hdr)
    for rows,cells in patterns:
        pd=pack_pattern(rows,channels,cells)
        out+=struct.pack('<IBHH',9,0,rows,len(pd))
        out+=pd
    for ins in instruments:
        samples=ins.get('samples',[])
        ns=len(samples)
        insize=263 if ns>0 else 29
        ih=bytearray()
        ih+=struct.pack('<I',insize)
        ih+=ins['name'].encode('latin1')[:22].ljust(22,b' ')
        ih+=b'\x00'
        ih+=struct.pack('<H',ns)
        if ns>0:
            ih+=struct.pack('<I',40)
            ih+=bytes(96)  # note samples all 0
            # volume envelope: 12 points, flags 0 (off)
            ih+=bytes(48)
            ih+=bytes(48)
            ih+=bytes([0,0])  # env flags
            ih+=bytes([0,0,0,0])  # vibrato
            ih+=struct.pack('<H',0)  # fadeout
            ih+=struct.pack('<H',0)  # reserved
            ih+=bytes(28)  # extra reserved to make 263
        assert len(ih)==insize, (len(ih),insize)
        out+=ih
        for s in samples:
            data=s['data']
            length=s.get('length', len(data)//2 if s.get('flags',0)&4 else len(data))
            sh=struct.pack('<III',length,s.get('loop_start',0),s.get('loop_length',0))
            sh+=bytes([s.get('volume',64),s.get('finetune',0)&255,s.get('flags',0),s.get('panning',128),s.get('rel',0)&255,0])
            sh+=s['name'].encode('latin1')[:22].ljust(22,b' ')
            assert len(sh)==40
            out+=sh
        for s in samples:
            out+=s['data']
    open(path,'wb').write(out)

def delta8(values):
    # values: int8 array
    out=bytearray()
    prev=0
    for v in values:
        v=int(v)
        d=(v-prev)&255
        out.append(d)
        prev=v
    return bytes(out)

if __name__=='__main__':
    N=32
    vals=np.round(127*np.sin(2*np.pi*np.arange(N)/N)).astype(np.int8)
    data=delta8(vals)
    cells={(0,0):(49,1,0,0,0),(4,0):(0,0,0,14,195)}
    make_xm('work/custom.xm','custom',2,125,6,[0],[(8,cells)],[{'name':'sine','samples':[{'name':'cyc','data':data,'loop_start':0,'loop_length':N,'flags':1,'volume':64,'panning':128,'rel':0,'finetune':0}]}])
    print('written')
