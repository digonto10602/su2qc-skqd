import numpy as np, sys
sys.path.insert(0,'.')
from sim import *
P = [('cx', (6, 0)), ('cx', (0, 1)), ('ccx', (0, 1, 6, 1, 4)), ('cx', (4, 3)), ('ccx', (4, 0, 6, 1, 2)),
     ('ccx', (0, 1, 6, 0, 5)), ('cx', (2, 3)), ('cx', (5, 2)), ('ccx', (0, 1, 1, 0, 5)), ('ccx', (2, 0, 6, 1, 0)),
     ('ccx', (3, 1, 4, 1, 0))]
def Pg():
    out=[]
    for k,a in P:
        if k=='cx': out.append(('cx',)+a)
        else:
            c1,p1,c2,p2,t=a
            if not p1: out.append(('x',c1))
            if not p2: out.append(('x',c2))
            out.append(('ccx',c1,c2,t))
            if not p1: out.append(('x',c1))
            if not p2: out.append(('x',c2))
    return out
an,z,y=7,8,9
def negr(c1,c2,t): return [('x',c1),('x',c2),('rccx',c1,c2,t),('x',c1),('x',c2)]
R=[('cz',1,4),('cz',6,4),('ccz',an,6,4),('ch',6,4),('cz',6,0),('ch',an,0)]
F=[('rccx',0,1,5)]+negr(4,5,z)+[('rccx',z,an,y)]
W=Pg()+negr(1,3,an)+R+F
if __name__=='__main__':
    ok,req,err,V=analyze(W,10)
    print('ok',ok,err,'cost',cost(W))
    nz={s:v for s,v in req.items() if v not in (None,0.0)}
    print('nonzero',len(nz),'zero',sum(1 for v in req.values() if v==0.0),'dc',sum(1 for v in req.values() if v is None))
    for s,v in sorted(nz.items()): print(format(s,'010b')[::-1], round(v,4))
