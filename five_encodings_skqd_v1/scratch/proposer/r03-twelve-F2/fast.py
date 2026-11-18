import numpy as np, itertools
from sim import run, apply
def lam_rows(V, Vh, n, t, axis):
    N=2**n; idx=np.arange(N)
    XV=V[idx^(1<<t)]
    if axis=='y':
        sgn=np.where((idx>>t)&1,1j,-1j); XV=XV*sgn[:,None]
    nx=(abs(XV)**2).sum(1); nh=(abs(Vh)**2).sum(1)
    if np.any((nx<1e-12)&(nh>1e-12)): return None
    ok=nx>1e-12
    l=np.zeros(N,complex)
    l[ok]=(XV[ok].conj()*Vh[ok]).sum(1)/nx[ok]
    if np.any(abs(l.imag)>1e-9): return None
    res=Vh-l[:,None]*XV
    if np.any((abs(res)**2).sum(1)>1e-16): return None
    lam=np.where(ok,l.real,np.nan)
    return lam
def find_ctrls(lam,n,t,maxc=3):
    N=len(lam); idx=np.arange(N); m=~np.isnan(lam)
    others=[q for q in range(n) if q!=t]
    out=[]
    for k in range(0,maxc+1):
        for C in itertools.combinations(others,k):
            cell=np.zeros(N,int)
            for j,q in enumerate(C): cell|=((idx>>q)&1)<<j
            c=cell[m]; v=lam[m]
            mx=np.full(2**k,-1e9); mn=np.full(2**k,1e9)
            np.maximum.at(mx,c,v); np.minimum.at(mn,c,v)
            if np.all((mx<-1e8)|(mx-mn<1e-9)):
                out.append((C,{tuple((cc>>j)&1 for j in range(k)):round(mx[cc],4) for cc in range(2**k) if mx[cc]>-1e8}))
        if out: return k,out
    return None
def check(V,h,n,targets=None,maxc=3):
    Vh=V@h; best=None
    for t in (targets if targets is not None else range(n)):
        for axis in ('x','y'):
            lam=lam_rows(V,Vh,n,t,axis)
            if lam is None: continue
            r=find_ctrls(lam,n,t,maxc)
            if r and (best is None or r[0]<best[0]): best=(r[0],t,axis,r[1])
    return best
