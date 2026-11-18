import numpy as np, itertools
from scipy.optimize import linprog
def walsh_matrix(k):
    N=2**k
    W=np.array([[(-1)**bin(S&x).count('1') for x in range(N)] for S in range(N)],float)
    return W  # D(x)=sum_S a_S (-1)^{S.x} ; a = W D / N
def sparse_walsh(fixed,k,iters=6):
    """fixed: dict pattern->value (real). returns dict S->coef minimizing support (IRLS on L1)."""
    N=2**k; W=walsh_matrix(k)
    # variables a (N), constraint: for x in fixed: sum_S a_S W[S,x] = val
    xs=sorted(fixed); A_eq=np.array([W[:,x] for x in xs]); b_eq=np.array([fixed[x] for x in xs])
    w=np.ones(N); best=None
    for it in range(iters):
        # min sum w|a| -> a = u - v
        c=np.concatenate([w,w])
        Aeq=np.hstack([A_eq,-A_eq])
        r=linprog(c,A_eq=Aeq,b_eq=b_eq,bounds=[(0,None)]*(2*N),method='highs')
        if r.status!=0: return None
        a=r.x[:N]-r.x[N:]
        a[np.abs(a)<1e-9]=0
        sup={S:a[S] for S in range(N) if abs(a[S])>1e-9}
        if best is None or len(sup)<len(best): best=sup
        w=1/(np.abs(a)+1e-3)
    return best
def tsp_cost(sets):
    """min CX walk visiting all nonzero parity sets (bitmasks), start/end at 0."""
    pts=[s for s in sets if s!=0]
    n=len(pts)
    if n==0: return 0,[]
    d=lambda a,b: bin(a^b).count('1')
    INF=10**9
    dp={}
    for i in range(n): dp[(1<<i,i)]=(d(0,pts[i]),None)
    for mask in range(1,1<<n):
        for i in range(n):
            if (mask,i) not in dp: continue
            cst=dp[(mask,i)][0]
            for j in range(n):
                if mask&(1<<j): continue
                nm=mask|(1<<j); v=cst+d(pts[i],pts[j])
                if (nm,j) not in dp or dp[(nm,j)][0]>v: dp[(nm,j)]=(v,i)
    full=(1<<n)-1
    best=min(range(n),key=lambda i: dp[(full,i)][0]+d(pts[i],0))
    cost=dp[(full,best)][0]+d(pts[best],0)
    # reconstruct
    order=[]; mask=full; i=best
    while i is not None:
        order.append(pts[i]); pi=dp[(mask,i)][1]; mask^=(1<<i); i=pi
    return cost,order[::-1]
