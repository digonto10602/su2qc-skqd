import sys, itertools, time; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import numpy as np
from fast import system, col_single, col_pair
from z8 import v2, INV
def smithP(A):
    A=np.array(A,dtype=np.int64)%8; m,n=A.shape; P=np.eye(m,dtype=np.int64); vs=[]
    r=0
    while r<min(m,n):
        sub=A[r:,r:]
        if not sub.any(): break
        vals=np.vectorize(v2)(sub); i,j=np.unravel_index(np.argmin(vals),vals.shape); i+=r; j+=r
        A[[r,i]]=A[[i,r]]; P[[r,i]]=P[[i,r]]; A[:,[r,j]]=A[:,[j,r]]
        vp=v2(A[r,r]); u=INV[(A[r,r]>>vp)%8]; A[r]=(A[r]*u)%8; P[r]=(P[r]*u)%8
        for k in range(m):
            if k!=r and A[k,r]:
                f=A[k,r]>>vp; A[k]=(A[k]-f*A[r])%8; P[k]=(P[k]-f*P[r])%8
        for k in range(r+1,n):
            if A[r,k]: f=A[r,k]>>vp; A[:,k]=(A[:,k]-f*A[:,r])%8
        vs.append(vp); r+=1
    mods=np.array([1<<v for v in vs]+[8]*(m-len(vs)),dtype=np.int64)
    return P,mods
def synd(P,mods,x): return tuple(((P@(np.asarray(x)%8))%8)%mods)
def search2(prefix, ops, n, d, q, wires, max_extra=2, full_check=True):
    sysd=system(prefix,ops,n,d,q,wires)
    if sysd is None: return "notaligned"
    labs,var,rows,b,T=sysd
    base=np.array([col_single(labs,rows,t,j) for (t,j) in var]).T%8
    P,mods=smithP(base)
    pairs=list(itertools.combinations(wires,2))
    cands=[]
    for t in range(T):
        for (j,l) in pairs:
            cz=col_pair(labs,rows,t,j,l,4); cs=col_pair(labs,rows,t,j,l,2)
            cands.append(((t,j,l,"cz"),cz,1)); cands.append(((t,j,l,"cs"),cs,2)); cands.append(((t,j,l,"csdg"),-cs,2))
    best=None
    for c0 in (0,4):
        b2=b.copy(); b2[1::2]=(b2[1::2]+c0)%8
        sb=synd(P,mods,b2)
        if not any(sb): return ("free",0,c0)
        if full_check:
            allA=np.concatenate([base]+[c[1][:,None] for c in cands],1)%8
            P2,m2=smithP(allA)
            if any(synd(P2,m2,b2)): continue
        table={}
        for key,cv,w in cands:
            s=synd(P,mods,cv)
            if s==sb and (best is None or w<best[0]): best=(w,(key,),c0)
            if s not in table or table[s][0]>w: table[s]=(w,key)
        if max_extra>=2:
            for key,cv,w in cands:
                s=synd(P,mods,cv); need=tuple((np.array(sb)-np.array(s))%mods)
                if need in table:
                    tot=w+table[need][0]
                    if best is None or tot<best[0]: best=(tot,(key,table[need][1]),c0)
    return ("found",best) if best else "infeasible"
