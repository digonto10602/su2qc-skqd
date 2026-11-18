from cubes import *
from scipy.optimize import linprog
import time, pickle
g=P.frame()
weak,strong,zero,free=classify(g)
lam=lam_of(g)
keys=sorted(weak)+strong
def bitsW(s): return [(s>>w)&1 for w in W]
spec=keys+sorted(zero)
A=np.array([[(-1)**sum(b*((m>>k)&1) for k,b in enumerate(bitsW(s))) for m in range(128)] for s in spec],float)
def l1(rhs):
    n=128
    res=linprog(np.ones(2*n),A_eq=np.hstack([A,-A]),b_eq=rhs,bounds=(0,None),method='highs')
    c=res.x[:n]-res.x[n:]
    return c
def support(rhs,iters=6):
    n=128; w=np.ones(n)
    best=None
    for it in range(iters):
        res=linprog(np.concatenate([w,w]),A_eq=np.hstack([A,-A]),b_eq=rhs,bounds=(0,None),method='highs')
        c=res.x[:n]-res.x[n:]
        k=int(np.sum(np.abs(c)>1e-7))
        if best is None or k<best: best=k
        w=1/(np.abs(c)+1e-3)
    return best
base=np.array([lam[s][0].real for s in keys]+[0]*len(zero))
t=time.time(); print('all plus', support(base), time.time()-t)
res=[]
nk=len(weak)
for pat in range(1<<nk):
    sg=np.array([(-1)**((pat>>i)&1) for i in range(nk)]+[1]+[1]*len(zero))
    k=support(base*sg,iters=3)
    res.append((k,pat))
res.sort(); print(res[:20])
import collections; print(collections.Counter(k for k,p in res))
pickle.dump((keys,res),open('signscan.pkl','wb'))
