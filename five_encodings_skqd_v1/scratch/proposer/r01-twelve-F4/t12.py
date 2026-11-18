from wb import *
from t10 import variant
import numpy as np, itertools
c = ctx(1)
S = np.asarray(c.states); H = np.asarray(c.h)
base = variant(1,1,'b')
def pairs_of(C):
    U=C.U(); V=U[:,S]; Hp=V@H@V.conj().T
    d={}
    for a in range(128):
        if a>>6&1: continue
        b=a|64
        if abs(Hp[a,b])>1e-9: d[a]=Hp[b,a]
    nz=(np.abs(Hp)>1e-9).sum()
    return d, nz
ref, nz0 = pairs_of(base)
keys=sorted(ref); refv=np.array([ref[k] for k in keys])
ref_s=np.array([int(v.real<0) for v in refv]); strong=2
gens={}
for pos in range(len(base.ops)+1):
    for g in [('z',(q,)) for q in range(7)]+[('cz',(a,b)) for a in range(7) for b in range(a+1,7)]:
        C=Circ(7); C.ops = base.ops[:pos]+[g]+base.ops[pos:]
        d,nz=pairs_of(C)
        if sorted(d)!=keys or nz!=nz0: continue
        v=np.array([d[k] for k in keys]); r=v/refv
        if not np.allclose(np.abs(r),1) or not np.allclose(r.imag,0): continue
        flip=tuple(int(x.real<0) for x in r)
        cost=0 if g[0]=='z' else 2
        if any(flip) and (flip not in gens or gens[flip][0]>cost): gens[flip]=(cost,pos,g)
print(len(gens))
G=list(gens.items())
best=None
for r in range(0,5):
    for comb in itertools.combinations(range(len(G)),r):
        f=ref_s.copy(); cost=0
        for i in comb: f^=np.array(G[i][0]); cost+=G[i][1][0]
        w=[f[i] for i in range(13) if i!=strong]
        if len(set(w))==1 and (best is None or cost<best[0]):
            best=(cost,[G[i][1] for i in comb],f)
    if best: print(r,best)
