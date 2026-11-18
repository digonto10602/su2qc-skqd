"""Z4 linear solver returning a solution."""
def gf2_solve(rows, rhs, nvar):
    """rows: list of int bitmasks over nvar vars; returns (solution int or None, kernel basis list)"""
    piv=[]  # (pivot bit, row mask, rhs)
    R=list(zip(rows,rhs))
    pivots={}
    order=[]
    for m,b in R:
        for p in order:
            pm,pb=pivots[p]
            if (m>>p)&1: m^=pm; b^=pb
        if m==0:
            if b: return None,None
            continue
        p=m.bit_length()-1
        # reduce existing pivots by this row
        for q in order:
            qm,qb=pivots[q]
            if (qm>>p)&1: pivots[q]=(qm^m,qb^b)
        pivots[p]=(m,b); order.append(p)
    sol=0
    for p in order:
        pm,pb=pivots[p]
        if pb: sol|=1<<p
    # kernel: free vars
    free=[v for v in range(nvar) if v not in pivots]
    ker=[]
    for fv in free:
        k=1<<fv
        for p in order:
            pm,pb=pivots[p]
            if (pm>>fv)&1: k|=1<<p
        ker.append(k)
    return sol,ker
def solve_z4(A, b):
    """A: list of rows (list of ints), b: list. returns solution list mod 4 or None."""
    m=len(A); nv=len(A[0]) if m else 0
    rows2=[sum(((a%2)<<j) for j,a in enumerate(r)) for r in A]
    x0,ker=gf2_solve(rows2,[bi%2 for bi in b],nv)
    if x0 is None: return None
    x0v=[(x0>>j)&1 for j in range(nv)]
    Ax0=[sum(a*x for a,x in zip(r,x0v)) for r in A]
    r2=[((bi-ax)%4)//2 for bi,ax in zip(b,Ax0)]
    Kv=[[(k>>j)&1 for j in range(nv)] for k in ker]
    cols=[]  # unknowns: x1 (nv) then kcoef (len ker)
    newrows=[]
    for i,r in enumerate(A):
        mask=0
        for j,a in enumerate(r):
            if a%2: mask|=1<<j
        for t,kv in enumerate(Kv):
            s=sum(a*x for a,x in zip(r,kv))
            assert s%2==0
            if (s//2)%2: mask|=1<<(nv+t)
        newrows.append(mask)
    s2,_=gf2_solve(newrows,r2,nv+len(Kv))
    if s2 is None: return None
    x=[x0v[j]+2*((s2>>j)&1) for j in range(nv)]
    for t,kv in enumerate(Kv):
        if (s2>>(nv+t))&1:
            x=[xi+ki for xi,ki in zip(x,kv)]
    x=[xi%4 for xi in x]
    for r,bi in zip(A,b): assert sum(a*xi for a,xi in zip(r,x))%4==bi%4
    return x
