from wb import *
from t10 import variant
import numpy as np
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
keys=sorted(ref)
refv=np.array([ref[k] for k in keys])
print('ref signs', [int(np.sign(v.real)) for v in refv])
vecs=[]
for pos in range(len(base.ops)+1):
    for q in range(7):
        C=Circ(7); C.ops = base.ops[:pos]+[('z',(q,))]+base.ops[pos:]
        d,nz=pairs_of(C)
        if sorted(d)!=keys or nz!=nz0: continue
        v=np.array([d[k] for k in keys])
        r=v/refv
        if not np.allclose(np.abs(r),1) or not np.allclose(r.imag,0): continue
        flip=tuple(int(x.real<0) for x in r)
        if any(flip): vecs.append((pos,q,flip))
uniq={}
for pos,q,f in vecs: uniq.setdefault(f,(pos,q))
for f,(pos,q) in uniq.items(): print(f, pos, q, base.ops[pos-1][0] if pos else '-')
print([bs(k,6) for k in keys])
import itertools
V=list(uniq.keys())
ref_s=np.array([int(v.real<0) for v in refv])
strong=[i for i,k in enumerate(keys) if abs(abs(ref[k])-1)<1e-9][0]
print('strong idx',strong)
for r in range(len(V)+1):
    for comb in itertools.combinations(range(len(V)),r):
        f=np.zeros(13,dtype=int)
        for i in comb: f^=np.array(V[i])
        s=ref_s^f
        w=[s[i] for i in range(13) if i!=strong]
        if len(set(w))==1: print('uniform weak with', [uniq[V[i]] for i in comb], 'signs', s)
