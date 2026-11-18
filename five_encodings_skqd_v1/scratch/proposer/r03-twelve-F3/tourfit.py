from evalk import *
import random, sys
from tsp import opt
def lam_rows(lam):
    ks=sorted(lam)
    A=np.array([[(-1)**bin(m & sum(((s>>w)&1)<<k for k,w in enumerate(muxfit.W))).count('1') for m in range(128)] for s in ks],float)
    r=np.array([lam[s].real for s in ks]); return A,r
def run(kill, variant=(0,3,0,3,3,2), fixes=[('s',19,0)], n=40, seed=0):
    from scipy.optimize import linprog
    ns=loadk(variant,fixes,kill); lam=lam_of(ns)
    A,r=lam_rows(lam); rng=np.random.default_rng(seed)
    best=None; seen={}
    for it in range(n):
        w=rng.uniform(0.2,1.8,128)
        for k in range(8):
            res=linprog(np.concatenate([w,w]),A_eq=np.hstack([A,-A]),b_eq=r,bounds=(0,None),method='highs')
            c=res.x[:128]-res.x[128:]
            w=1/(np.abs(c)+1e-3)*rng.uniform(0.7,1.3,128)
        sup=[m for m in range(128) if abs(c[m])>1e-7]
        for m in sorted(sup,key=lambda m:abs(c[m])):
            t=[x for x in sup if x!=m]
            if muxfit.feasible(A,r,t): sup=t
        key=tuple(sorted(sup))
        if key in seen: continue
        cst,p=opt(list(key),restarts=40,seed=it)
        seen[key]=cst
        if best is None or (cst,len(key))<(best[0],best[1]): best=(cst,len(key),list(key),p); print(best[:2],flush=True)
    return best
if __name__=='__main__':
    K=eval(sys.argv[1]) if len(sys.argv)>1 else [('rccx',0,0,7,0,6),('rccx',2,0,3,0,0)]
    b=run(K,n=int(sys.argv[2]) if len(sys.argv)>2 else 40)
    print(b)
