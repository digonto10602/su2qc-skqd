import numpy as np, itertools, sys
from sim import *
from parent import W
ok,req,err,V=analyze(W,10)
wires=[0,1,2,3,4,5,7,8,9]
cons=[(s,v) for s,v in req.items() if v is not None]
Sb=np.array([[ (s>>w)&1 for w in wires] for s,_ in cons])
r=np.array([v for _,v in cons])
masks=list(range(1<<len(wires)))
Mfull=np.array([[(-1)**int(sum(b[k] for k in range(len(wires)) if (m>>k)&1)) for m in masks] for b in Sb],float)
print(Mfull.shape, 'rank',np.linalg.matrix_rank(Mfull))
# greedy OMP
sel=[0]
for it in range(20):
    A=Mfull[:,sel]; c,*_=np.linalg.lstsq(A,r,rcond=None); res=r-A@c
    print(len(sel), np.abs(res).max())
    if np.abs(res).max()<1e-9: break
    sc=np.abs(Mfull.T@res); sc[sel]=-1
    sel.append(int(np.argmax(sc)))
print([[wires[k] for k in range(len(wires)) if (m>>k)&1] for m in sel])
