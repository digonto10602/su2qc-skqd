import numpy as np, itertools, sys, time
from endlib import *
K=getK('L')
phys=[s for s in range(16) if not (((s>>3)&1)==0 and ((s>>2)&1)==1)]
Pphys=np.zeros((16,16))
for s in phys: Pphys[s,s]=1
Uc,sc,_=np.linalg.svd(np.hstack([K,K.T])); Cb=Uc[:,sc>1e-9]; Ps=Pphys-Cb@Cb.T
# invertible GF2 matrices as images table
mats=[]
for cols in itertools.product(range(1,16),repeat=4):
    A=np.array([[(c>>r)&1 for c in cols] for r in range(4)]); r=0
    for c in range(4):
        piv=[i for i in range(r,4) if A[i,c]]
        if not piv: continue
        A[[r,piv[0]]]=A[[piv[0],r]]
        for i in range(4):
            if i!=r and A[i,c]: A[i]^=A[r]
        r+=1
    if r==4: mats.append(cols)
mats=np.array(mats)
IMG=np.zeros((len(mats),16),int)
for s in range(16):
    v=np.zeros(len(mats),int)
    for c in range(4):
        if (s>>c)&1: v^=mats[:,c]
    IMG[:,s]=v
def analyse(seq):
    F=frame(seq); Kp=F@K@F.T; Qs=F@Ps@F.T
    if any((np.abs(Kp[:,s])>1e-9).sum()>1 for s in range(16)): return None
    if any((np.abs(Kp[s,:])>1e-9).sum()>1 for s in range(16)): return None
    trans=[(int(r),int(s)) for r,s in np.argwhere(np.abs(Kp)>1e-9)]
    if len(trans)!=6: return None
    sing=[int(s) for s in np.nonzero(np.abs(np.diag(Qs))>1e-9)[0]]
    return trans,sing
def lincheck(trans,sing):
    sols=[]
    for zb,sb in itertools.permutations(range(4),2):
        mask=(1<<zb)|(1<<sb)
        ok=np.ones(len(mats),bool)
        for r,s in trans: ok &= ((IMG[:,r]^IMG[:,s])&~mask)==0
        if not ok.any(): continue
        pat=lambda x: ((x>>zb)&1)|(((x>>sb)&1)<<1)
        for mi in np.nonzero(ok)[0]:
            ids={}
            for r,s in trans:
                a,b=IMG[mi,s],IMG[mi,r]
                ids.setdefault(a&~mask,set()).add((pat(a),pat(b)))
            if len(ids)!=3: continue
            sets=list(ids.values())
            if any(x!=sets[0] for x in sets): continue
            (a,b),(c,d)=sorted(sets[0])
            if b==c: e=(a,b,d)
            elif d==a: e=(c,d,b)
            else: continue
            if len(set(e))!=3: continue
            e3=({0,1,2,3}-set(e)).pop()
            if all(pat(IMG[mi,s])==e3 for s in sing):
                sols.append((tuple(mats[mi]),zb,sb,e,e3))
    return sols
base = [('cx',0,1), ('cx',2,0),('ccx',1,1,0,1,2),('cx',2,0), ('cx',0,2), ('z',0), ('cch',1,1,3,1,0)]
ccxs=[]
for t in range(4):
    for c1,c2 in itertools.combinations([q for q in range(4) if q!=t],2):
        for p1 in (0,1):
            for p2 in (0,1): ccxs.append(('ccx',c1,p1,c2,p2,t))
t0=time.time(); nf=0
for pos in range(len(base)+1):
    for g in ccxs:
        seq=base[:pos]+[g]+base[pos:]
        r=analyse(seq)
        if r is None: continue
        sols=lincheck(*r)
        if sols:
            nf+=1; print('pos',pos,g,len(sols),sols[0],flush=True)
print('done',time.time()-t0,nf)
