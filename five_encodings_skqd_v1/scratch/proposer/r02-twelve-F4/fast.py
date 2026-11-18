import sys, itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import numpy as np
from inframe import trace_labels, W, H1
from z8 import solve_mod8
def system(prefix, ops, n, d, q, wires):
    labs,phs=trace_labels(prefix,ops,n)
    T=len(labs[0]); bit=lambda x,j:(x>>j)&1
    var=[(t,j) for t in range(T) for j in wires]
    rows=[];rhs=[];info=[]
    for c,a,b in W:
        lc,la,lb=labs[c][-1],labs[a][-1],labs[b][-1]
        ca=H1[a,c]*phs[a]/phs[c]; cb=H1[b,c]*phs[b]/phs[c]
        if la^lb!=(1<<d): return None
        if (la>>d)&1: a,b,la,lb,ca,cb=b,a,lb,la,cb,ca
        if (lc^(1<<q))!=la: return None
        r=np.angle(cb/ca)/(np.pi/4); r2=np.angle(ca)/(np.pi/4)
        if abs(r-round(r))>1e-6 or abs(r2-round(r2))>1e-6: return None
        rows.append((b,a)); rhs.append((4*((lc>>d)&1)-int(round(r)))%8)
        rows.append((a,c)); rhs.append((-int(round(r2)))%8)
    return labs,var,rows,np.array(rhs),T
def col_single(labs,rows,t,j):
    return np.array([((labs[u][t]>>j)&1)-((labs[v][t]>>j)&1) for u,v in rows])
def col_pair(labs,rows,t,j,l,w):
    f=lambda x: w*(((x>>j)&1)&((x>>l)&1))
    return np.array([f(labs[u][t])-f(labs[v][t]) for u,v in rows])
def try_solve(A,b):
    for c0 in (0,4):
        b2=b.copy(); b2[1::2]=(b2[1::2]+c0)%8
        s=solve_mod8(A,b2)
        if s is not None: return s,c0
    return None
def search(prefix, ops, n, d, q, wires, max_extra=1, even=False):
    sysd=system(prefix,ops,n,d,q,wires)
    if sysd is None: return "notaligned"
    labs,var,rows,b,T=sysd
    base=np.array([col_single(labs,rows,t,j) for (t,j) in var]).T
    if even: base=base*2
    r=try_solve(base%8,b)
    if r is not None: return ("free",r,var)
    pairs=list(itertools.combinations(wires,2))
    cands=[]
    for t in range(T):
        for (j,l) in pairs:
            cands.append(((t,j,l,"cz"),col_pair(labs,rows,t,j,l,4),1))
            cands.append(((t,j,l,"cs"),col_pair(labs,rows,t,j,l,2),2))
    # one extra
    sols=[]
    for key,cv,cost in cands:
        A=np.concatenate([base,cv[:,None]],1)%8
        # extra gate used exactly once: force coefficient 1 -> move to rhs
        r=try_solve(base%8,(b-cv)%8)
        if r is not None: sols.append((cost,key,r))
    if sols or max_extra<2: return ("one",sorted(sols,key=lambda x:x[0])[:3],var)
    best=None
    for (k1,c1,w1),(k2,c2,w2) in itertools.combinations(cands,2):
        if best and w1+w2>=best[0]: continue
        r=try_solve(base%8,(b-c1-c2)%8)
        if r is not None: best=(w1+w2,k1,k2,r)
    return ("two",best,var)
