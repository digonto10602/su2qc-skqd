import numpy as np, itertools
from sim import *
from v4 import W2
from tsp import tsp
ok,req,err,V=analyze(W2,10)
cons=[(s,v) for s,v in req.items() if v is not None]
allw=[0,1,2,3,4,5,7,8,9]
def fit(wires,maxt=16):
    Sb=np.array([[(s>>w)&1 for w in wires] for s,_ in cons]); r=np.array([v for _,v in cons])
    n=len(wires); masks=np.arange(1<<n)
    E=np.array([[(m>>k)&1 for m in masks] for k in range(n)])
    M=(-1.0)**((Sb@E)%2)
    # exact sparse: try OMP
    sel=[0]
    for it in range(maxt):
        A=M[:,sel]; c,*_=np.linalg.lstsq(A,r,rcond=None); res=r-A@c
        if np.abs(res).max()<1e-9: break
        sc=np.abs(M.T@res); sc[sel]=-1; sel.append(int(np.argmax(sc)))
    else: return None
    sel=[m for m,cc in zip(sel,c) if abs(cc)>1e-12 or m==0]
    return sel
best=[]
for k in range(3,7):
    for ws in itertools.combinations(allw,k):
        sel=fit(list(ws))
        if sel is None or len(sel)>15: continue
        c=tsp(sel)
        best.append((c,len(sel),ws))
best.sort()
for b in best[:15]: print(b)
