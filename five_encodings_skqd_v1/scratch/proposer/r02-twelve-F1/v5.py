import numpy as np, itertools
from sim import *
from v4 import P2,NEG,T
from v3 import par
import parent as pa
an,z,y=7,8,9
R3=[('x',1)]+par(1,3,4)+[('x',1),('ch',6,4),('cz',6,0),('ch',an,0)]
CORE_CZ=[]
F=pa.F
def W_of(P): return P+NEG+R3+CORE_CZ+F
ok0,req0,_,_=analyze(W_of(P2),10)
REF=sorted((s,round(v,6)) for s,v in req0.items() if v not in (None,0.0))
print('base ok',ok0)
toffs=[(2,(4,0,6,1,2)),(4,(0,1,1,0,5)),(5,(2,0,6,1,0)),(6,(3,1,4,1,0))]
def find(P,t):
    seg=T(*t)
    for k in range(len(P)):
        if P[k:k+len(seg)]==seg: return k,len(seg)
def relvar(t,mode):
    c1,p1,c2,p2,tg=t
    if mode==0: a,pa_,b,pb=c1,p1,c2,p2
    else: a,pa_,b,pb=c2,p2,c1,p1
    o=[]
    if not pa_: o.append(('x',a))
    if not pb: o.append(('x',b))
    o.append(('rccx',a,b,tg))
    if not pa_: o.append(('x',a))
    if not pb: o.append(('x',b))
    return o
for r in (1,2):
  for combo in itertools.combinations(toffs,r):
    for modes in itertools.product([0,1],repeat=r):
        P=list(P2)
        for (nm,t),md in zip(combo,modes):
            k,l=find(P,t); P=P[:k]+relvar(t,md)+P[k+l:]
        ok,req,err,V=analyze(W_of(P),10)
        if ok:
            nz=sorted((s,round(v,6)) for s,v in req.items() if v not in (None,0.0))
            print('OK',[c[0] for c in combo],modes,'same' if nz==REF else 'diff')
print('done')
