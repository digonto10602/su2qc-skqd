import numpy as np, itertools
from sim import *
from pairs import pairs
from design1 import PHI,PREP,MER
def g2rank(M):
    M=M.copy()%2; r=0
    for col in range(M.shape[1]):
        rows=[i for i in range(r,M.shape[0]) if M[i,col]]
        if not rows: continue
        M[[r,rows[0]]]=M[[rows[0],r]]
        for i in range(M.shape[0]):
            if i!=r and M[i,col]: M[i]^=M[r]
        r+=1
    return r
def solve(A,y):
    A=A.copy()%2; y=y.copy()%2; m,n=A.shape
    M=np.concatenate([A,y[:,None]],1); piv=[]; r=0
    for col in range(n):
        rows=[i for i in range(r,m) if M[i,col]]
        if not rows: continue
        M[[r,rows[0]]]=M[[rows[0],r]]
        for i in range(m):
            if i!=r and M[i,col]: M[i]^=M[r]
        piv.append(col); r+=1
    if any(M[i,n] for i in range(r,m)): return None
    x=np.zeros(n,np.uint8)
    for i,c in enumerate(piv): x[c]=M[i,n]
    return x, n-len(piv)
v=lambda s: np.array([int(ch) for ch in s[:6]],np.uint8)
for tg in itertools.product([0,1],repeat=3):
    Z=[]
    W=PHI+PREP+[('z',5)]*tg[0]+[MER[0]]+[('z',4)]*tg[1]+[MER[1]]+[('z',0)]*tg[2]+[MER[2]]
    P=pairs(W)
    rows=[]
    ok=True
    seen=set()
    for name,cs,us in P:
        if cs[0][0] in seen: continue
        seen.add(cs[0][0])
        if len(cs)!=1 or len(us)!=1: print('nonclassical',name,cs,us); ok=False;break
        c=cs[0][0]; b=us[0][0]
        assert c[6]=='0' and b[6]=='1'
        rows.append((v(b),v(c),us[0][1]/cs[0][1]))
    if not ok: continue
    B=np.array([r[0] for r in rows]); C=np.array([r[1] for r in rows])
    Aug=np.concatenate([B,np.ones((13,1),np.uint8)],1)
    sol=[solve(Aug,C[:,t]) for t in range(6)]
    if any(s is None for s in sol): print(tg,'no affine'); continue
    M=np.array([s[0][:6] for s in sol]); k=np.array([s[0][6] for s in sol])
    print(tg,'free',[s[1] for s in sol],'rank aff span',g2rank(Aug),'inv',g2rank(M)==6,'rank(M+I)',g2rank(M^np.eye(6,dtype=np.uint8)))
    print(M,k)
    print('coups',[np.round(r[2],3) for r in rows])
