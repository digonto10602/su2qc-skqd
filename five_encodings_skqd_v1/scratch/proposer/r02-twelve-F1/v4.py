import numpy as np, itertools
from sim import *
import parent as pa
from v3 import par
an,z,y=7,8,9
def T(c1,p1,c2,p2,t):
    o=[]
    if not p1: o.append(('x',c1))
    if not p2: o.append(('x',c2))
    o.append(('ccx',c1,c2,t))
    if not p1: o.append(('x',c1))
    if not p2: o.append(('x',c2))
    return o
P2=[('cx',6,0),('cx',0,1),('cx',4,5)]+T(0,1,6,1,4)+[('cx',4,5),('cx',0,5),('cx',4,3)]+T(4,0,6,1,2)+\
   [('cx',2,3),('cx',5,2)]+T(0,1,1,0,5)+T(2,0,6,1,0)+T(3,1,4,1,0)
NEG=pa.negr(1,3,an)
R2=[('x',1)]+par(1,3,4)+[('x',1),('ch',6,4),('cz',6,0),('ch',an,0)]
F=pa.F
W2=P2+NEG+R2+F
if __name__=='__main__':
    ok0,req0,_,_=analyze(pa.W,10)
    REF=sorted((s,round(v,6)) for s,v in req0.items() if v not in (None,0.0))
    ok,req,err,V=analyze(W2,10)
    nz=sorted((s,round(v,6)) for s,v in req.items() if v not in (None,0.0))
    print('W2',ok,err,cost(W2),nz==REF)
    # deletion test
    for i,g in enumerate(W2):
        if g[0] in ('x','t','tdg','h','s','sdg','z'): continue
        Wd=W2[:i]+W2[i+1:]
        ok,req,err,V=analyze(Wd,10)
        if ok: print('deletable?',i,g,err)
