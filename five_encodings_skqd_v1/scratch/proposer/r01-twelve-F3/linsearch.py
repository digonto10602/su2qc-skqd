import numpy as np, itertools
from endlib import *
K=getK('L')
pre0 = [('cx',0,1), ('cx',2,0),('ccx',1,1,0,1,2),('cx',2,0), ('cx',0,2)]
variants = {'cch_x0':pre0+[('cch',1,1,3,1,0)], 'zcch_x0':pre0+[('z',0),('cch',1,1,3,1,0)]}
phys=[s for s in range(16) if not (((s>>3)&1)==0 and ((s>>2)&1)==1)]
Pphys=np.zeros((16,16))
for s in phys: Pphys[s,s]=1
Uc,sc,_=np.linalg.svd(np.hstack([K,K.T])); Cb=Uc[:,sc>1e-9]; Ps=Pphys-Cb@Cb.T
# all invertible 4x4 GF2 matrices
mats=[]
for cols in itertools.product(range(1,16),repeat=4):
    M=np.array([[(c>>r)&1 for c in cols] for r in range(4)])
    # rank over GF2
    A=M.copy()%2; r=0
    for c in range(4):
        piv=[i for i in range(r,4) if A[i,c]]
        if not piv: continue
        A[[r,piv[0]]]=A[[piv[0],r]]
        for i in range(4):
            if i!=r and A[i,c]: A[i]^=A[r]
        r+=1
    if r==4: mats.append(cols)
print(len(mats))
def apply_lin(cols, s):
    out=0
    for c in range(4):
        if (s>>c)&1: out^=cols[c]
    return out
for vn,seq in variants.items():
    F=frame(seq)
    Kp=F@K@F.T; Qs=F@Ps@F.T
    trans=[(int(r),int(s)) for r,s in np.argwhere(np.abs(Kp)>1e-9)]
    sing=[int(s) for s in np.nonzero(np.abs(np.diag(Qs))>1e-9)[0]]
    # need basis-state transitions: verify single entries
    ok=all((np.abs(Kp[:,s])>1e-9).sum()<=1 for s in range(16))
    print(vn,'basis-ok',ok, 'nsing slots',len(sing))
    found=0
    for cols in mats:
        tr=[(apply_lin(cols,r),apply_lin(cols,s)) for r,s in trans]
        sg=[apply_lin(cols,s) for s in sing]
        for zb,sb in itertools.permutations(range(4),2):
            mask=(1<<zb)|(1<<sb)
            if any(((r^s)&~mask) for r,s in tr): continue
            pat=lambda s:((s>>zb)&1)|(((s>>sb)&1)<<1)
            ids={}
            for r,s in tr: ids.setdefault(s&~mask,set()).add((pat(s),pat(r)))
            if len(ids)!=3: continue
            sets=list(ids.values())
            if any(x!=sets[0] for x in sets): continue
            (a,b),(c,d)=sorted(sets[0])
            if b==c: e=(a,b,d)
            elif d==a: e=(c,d,b)
            else: continue
            if len(set(e))!=3: continue
            e3=({0,1,2,3}-set(e)).pop()
            if all(pat(s)==e3 for s in sg):
                found+=1
                if found<=3: print('  OK', cols, zb, sb, e, e3)
    print(vn,'found',found)
