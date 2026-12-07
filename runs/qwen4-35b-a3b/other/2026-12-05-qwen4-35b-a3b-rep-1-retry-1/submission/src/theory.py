# music theory helpers: A minor based
SCALE=[0,2,3,5,7,8,10]  # semitones above A for degrees A B C D E F G
def deg_of(midi):
    """return (degree_index, octave) for midi in A-minor grid ref A0=21"""
    v=midi-21  # A0=21 -> 0
    o,v=divmod(v,12)
    # find degree s.t. SCALE[d]==v (natural), else None
    for d,s in enumerate(SCALE):
        if s==v: return d,o
    return None,o
def third_below(midi):
    r=deg_of(midi)
    if r[0] is None: return None
    d,o=r
    nd=(d-2)%7; no=o+(d-2)//7
    return 21+no*12+SCALE[nd]
def scale_above(midi,k):
    r=deg_of(midi)
    if r[0] is None: return None
    d,o=r
    t=d+k; no,o2=divmod(t,7); no+=o
    return 21+no*12+SCALE[t%7]
