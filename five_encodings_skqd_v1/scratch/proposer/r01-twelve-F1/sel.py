import itertools, numpy as np
from common import *
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
par=lambda v: bin(v).count('1')&1
# classify mixing types by leaf diff (after CX(x0->x1),CX(y1->y0) it doesn't matter: use raw)
types={}
for (cc,l1,l2,_,_) in weak:
    types.setdefault(l1^l2,[]).append((cc,l1,l2))
print({bs(k):len(v) for k,v in types.items()})
vx,vy,ve=0b0100011,0b0011100,0b0001111  # placeholder, recompute below
vx=[k for k in types if bs(k)=='1100010'][0]; vy=[k for k in types if bs(k)=='0011100'][0]; ve=[k for k in types if bs(k)=='1111000'][0]
dot=lambda f,v: par(f&v)
F1=[f for f in range(128) if dot(f,vx)==1 and dot(f,vy)==0 and dot(f,ve)==0]
F2=[f for f in range(128) if dot(f,vy)==1 and dot(f,vx)==0 and dot(f,ve)==0]
F3=[f for f in range(128) if dot(f,ve)==1 and dot(f,vx)==0 and dot(f,vy)==0]
A,B=strong[0]; Ms=strong[1]
def rank2(vs):
    rows=[]
    for v in vs:
        for b in rows:
            if v^b<v: v^=b
        if v:
            rows.append(v); rows.sort(reverse=True)
    return len(rows)
res=[]
for f1,f2,f3 in itertools.product(F1,F2,F3):
    for l1,l2,l3 in itertools.product((0,1),repeat=3):
        D=[]
        for (cc,l1_,l2_,_,_) in weak:
            t=l1_^l2_
            f,l={vx:(f1,l1),vy:(f2,l2),ve:(f3,l3)}[t]
            rep=l1_ if dot(f,l1_)==l else l2_
            D.append(rep^cc)
        ab=A if dot(f3,A)==l3 else B
        mw=[m for m in Ms if dot(f1,m)==l1 and dot(f2,m)==l2][0]
        D.append(mw^ab)
        nd=len(set(D)); r=rank2([d^D[0] for d in D])
        res.append((r,nd,f1,f2,f3,l1,l2,l3))
res.sort()
print(res[:10])
from collections import Counter
print(Counter((r[0],r[1]) for r in res))
