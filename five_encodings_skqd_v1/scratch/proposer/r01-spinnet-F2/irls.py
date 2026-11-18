import numpy as np
def walsh(k):
    x=np.arange(2**k)
    pc=np.array([bin(i).count('1')&1 for i in range(2**k)])
    A=np.bitwise_and.outer(x,x)
    par=np.vectorize(lambda v: bin(v).count('1')&1)(A) if k<=6 else None
    if par is None:
        # popcount parity via bit tricks
        v=A.copy(); p=np.zeros_like(v)
        while v.any(): p^=(v&1); v>>=1
        par=p
    return 1.0-2.0*par
def sparse_walsh_irls(Dr,k,iters=30):
    N=2**k; W=walsh(k)
    xs=sorted(Dr); M=W[:,xs].T; b=np.array([Dr[x] for x in xs])
    # reduce M rows to independent set
    eps=1.0; a=None
    w=np.ones(N)
    for it in range(iters):
        Dinv=1/w
        G=(M*Dinv)@M.T
        y=np.linalg.lstsq(G,b,rcond=None)[0]
        a=Dinv*(M.T@y)
        eps=max(eps*0.5,1e-8)
        w=1/(np.abs(a)+eps)
    # threshold + refit
    order=np.argsort(-np.abs(a))
    best=None
    for K in range(1,N+1):
        sup=order[:K]
        sol=np.linalg.lstsq(M[:,sup],b,rcond=None)[0]
        if np.linalg.norm(M[:,sup]@sol-b)<1e-9:
            best={int(s):float(v) for s,v in zip(sup,sol) if abs(v)>1e-12}; break
    # greedy pruning
    changed=True
    while changed:
        changed=False
        for s in sorted(best,key=lambda s:abs(best[s])):
            sup=[t for t in best if t!=s]
            if not sup: continue
            sol=np.linalg.lstsq(M[:,sup],b,rcond=None)[0]
            if np.linalg.norm(M[:,sup]@sol-b)<1e-9:
                best={int(t):float(v) for t,v in zip(sup,sol) if abs(v)>1e-12}; changed=True; break
    return best
def _refit_prune(M,b,a):
    N=M.shape[1]
    order=np.argsort(-np.abs(a)); best=None
    for K in range(1,N+1):
        sup=list(order[:K])
        sol=np.linalg.lstsq(M[:,sup],b,rcond=None)[0]
        if np.linalg.norm(M[:,sup]@sol-b)<1e-9:
            best={int(s):float(v) for s,v in zip(sup,sol) if abs(v)>1e-12}; break
    changed=True
    while changed:
        changed=False
        for s in sorted(best,key=lambda s:abs(best[s])):
            sup=[t for t in best if t!=s]
            if not sup: continue
            sol=np.linalg.lstsq(M[:,sup],b,rcond=None)[0]
            if np.linalg.norm(M[:,sup]@sol-b)<1e-9:
                best={int(t):float(v) for t,v in zip(sup,sol) if abs(v)>1e-12}; changed=True; break
    return best
def sparse_walsh_multi(Dr,k,costf=None):
    N=2**k; W=walsh(k)
    xs=sorted(Dr); M=W[:,xs].T; b=np.array([Dr[x] for x in xs])
    cands=[]
    for p in (1.0,0.5,0.1,0.0):
        for eps0 in (1.0,0.1):
            a=np.linalg.lstsq(M,b,rcond=None)[0]; eps=eps0
            for it in range(60):
                w=(a*a+eps)**(p/2-1)
                Dinv=1/w
                G=(M*Dinv)@M.T
                y=np.linalg.lstsq(G,b,rcond=None)[0]
                a=Dinv*(M.T@y)
                if it%5==4: eps=max(eps*0.3,1e-10)
            cands.append(_refit_prune(M,b,a))
    if costf is None: costf=lambda s:len(s)
    return min(cands,key=costf)
