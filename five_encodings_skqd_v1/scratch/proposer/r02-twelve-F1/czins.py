import numpy as np, itertools
from sim import *
from v4 import P2,NEG,R2
from tsp import tsp
import parent as pa
an,z,y=7,8,9
F=pa.F
FR=P2+NEG+R2
SMALL=[0,1,4,16,20,2,6,18,22]
def mux_tsp(W,wires=(8,9,0,1,2)):
    ok,req,err,V=analyze(W,10)
    if not ok: return None
    cons=[(s,v) for s,v in req.items() if v is not None]
    Sb=np.array([[(s>>w)&1 for w in wires] for s,_ in cons]); r=np.array([v for _,v in cons])
    n=len(wires); E=np.array([[(m>>k)&1 for m in SMALL] for k in range(n)])
    M=(-1.0)**((Sb@E)%2)
    c,*_=np.linalg.lstsq(M,r,rcond=None)
    return ('fit', float(np.abs(M@c-r).max()))
print('base',mux_tsp(FR+F))
res=[]
for k in range(len(FR)+1):
    for a,b in itertools.combinations([0,1,2,3,4,5,6,7],2):
        for pa_,pb in itertools.product([0,1],repeat=2):
            ins=[]
            if not pa_: ins.append(('x',a))
            if not pb: ins.append(('x',b))
            ins.append(('cz',a,b))
            if not pa_: ins.append(('x',a))
            if not pb: ins.append(('x',b))
            W=FR[:k]+ins+FR[k:]+F
            m=mux_tsp(W)
            if m and m[1]<1e-9: res.append((m,k,a,pa_,b,pb))
res.sort()
for r in res[:20]: print(r)
print(len(res))
