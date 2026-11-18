from common import *
from chains import get_chains
import itertools
c=ctxs()[1]
weak,strong=get_chains(c)
def rank2(vs):
    vs=[v for v in vs]; r=0; rows=[]
    for v in vs:
        for b in rows:
            if v ^ b < v: v ^= b
        if v: rows.append(v); rows.sort(reverse=True); r+=1
    return r
best=None
diffs=[(cc^l1, cc^l2) for (cc,l1,l2,_,_) in weak]
A,B=strong[0]
sd=[A^m for m in strong[1]]+[B^m for m in strong[1]]
for choice in itertools.product((0,1),repeat=12):
    D=[diffs[k][choice[k]] for k in range(12)]
    base=D[0]
    r=rank2([d^base for d in D])
    if best is None or r<best[0]: best=(r,choice)
print('best affine rank of weak diffs',best)
D=[diffs[k][best[1][k]] for k in range(12)]
for d in D: print(bs(d))
