import numpy as np
from sim import *
from parent import P
from look import chains, lab
# classical simulation of P on bit strings, record firing of each toffoli
def runP(s):
    fires=[]
    for k,a in P:
        if k=='cx':
            c,t=a
            if (s>>c)&1: s^=1<<t
        else:
            c1,p1,c2,p2,t=a
            f=((s>>c1)&1)==p1 and ((s>>c2)&1)==p2
            fires.append(int(f))
            if f: s^=1<<t
    return s,fires
ch=chains()
for c,nb,sg in ch:
    fc=runP(c)[1]; fl=[runP(l)[1] for l in nb]
    print(lab(c), 'C',fc, 'L', fl)
