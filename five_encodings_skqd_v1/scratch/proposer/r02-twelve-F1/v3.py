import numpy as np
from sim import *
import parent as pa
an,z,y=7,8,9
rest=[('ch',6,4),('cz',6,0),('ch',an,0)]
def par(c1,c2,t):
    return [('t',t),('cx',c1,t),('tdg',t),('cx',c2,t),('t',t),('cx',c1,t),('tdg',t),('cx',c2,t)]
# check par == CCZ * CSdg(c1,c2) on 3 qubits up to global phase
Vp=run(par(0,1,2),3,cols=np.eye(8,dtype=complex))
d=np.diag(Vp); print('par diag/phase', np.round(d/d[0],3))
REF=None
for name,R in [('ph-i',[('ph',[(1,0),(3,1),(4,1)],-1),('ph',[(1,0),(3,1)],-1j)]),
               ('par',[('x',1)]+par(1,3,4)+[('x',1)]),
               ('par2',[('x',1)]+par(3,1,4)+[('x',1)])]:
    W=pa.Pg()+pa.negr(1,3,an)+R+rest+pa.F
    ok,req,err,V=analyze(W,10)
    nz=sorted((s,round(v,3)) for s,v in req.items() if v not in (None,0.0))
    if REF is None: REF=nz
    print(name,ok,err,cost(W),nz==REF)
