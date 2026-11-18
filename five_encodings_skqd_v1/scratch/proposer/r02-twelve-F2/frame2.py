"""Analyzer v2: free single-qubit S/Z phases at any time inside W (+ optional costed CZ/CS at the end)."""
import itertools
from frame import *
def solve_z4(rows, rhs):
    """rows: list of dict col->coef (mod 4); rhs list. return True if solvable mod 4."""
    R=[(dict((k,v%4) for k,v in r.items() if v%4), b%4) for r,b in zip(rows,rhs)]
    cols=sorted(set(k for r,_ in R for k in r))
    pivrows=[]
    rest=R
    for c in cols:
        piv=None
        for i,(r,b) in enumerate(rest):
            if r.get(c,0)%2==1: piv=i;break
        if piv is None: continue
        r,b=rest.pop(piv)
        inv=1 if r[c]==1 else 3
        r={k:(v*inv)%4 for k,v in r.items()}; b=(b*inv)%4
        new=[]
        for (r2,b2) in rest:
            f=r2.get(c,0)
            if f:
                r3=dict(r2)
                for k,v in r.items(): r3[k]=(r3.get(k,0)-f*v)%4
                r3={k:v for k,v in r3.items() if v}
                new.append((r3,(b2-f*b)%4))
            else: new.append((r2,b2))
        rest=new
    # remaining rows: all coefs even
    eqs=[]
    for r,b in rest:
        if b%2: return False
        eqs.append(({k:(v//2)%2 for k,v in r.items() if (v//2)%2}, (b//2)%2))
    # GF(2)
    piv={}
    for r,b in eqs:
        m=0
        for k in r: m|=1<<cols.index(k)
        for p in sorted(piv,reverse=True):
            if (m>>p)&1: m^=piv[p][0]; b^=piv[p][1]
        if m==0:
            if b: return False
            continue
        piv[m.bit_length()-1]=(m,b)
    return True
def analyse2(W, q=QJ, f=MP, cube=((M,0),), excl=A2, extra_terms=None, maxextra=2):
    times=[[]]+[W[:i+1] for i in range(len(W))]
    # positions/phases
    traj={}
    for i in range(n):
        x,ph=run(PRE,int(S[i])); seq=[x]
        for g in W:
            x,ph=apply_gate(g,x,ph); seq.append(x)
        traj[i]=(seq,ph)
    bvals=set(); recs=[]
    for (ci,l1,l2,a1,a2) in chains:
        xc=traj[ci][0][-1]; x1=traj[l1][0][-1]; x2=traj[l2][0][-1]
        if (xc>>q)&1: return False,"center q=1",None
        if {x1,x2}!={xc^(1<<q), xc^(1<<q)^(1<<f)}: return False,"leaves not aligned",None
        b=(xc>>f)&1; bvals.add(b)
        for w,val in cube:
            if (xc>>w)&1!=val: return False,"center outside cube",None
        if (xc>>excl)&1: return False,"chain flagged",None
        if x1==xc^(1<<q): A=(l1,a1); B=(l2,a2)
        else: A=(l2,a2); B=(l1,a1)
        pc=traj[ci][1]
        ka=((0 if A[1]>0 else 2)+traj[A[0]][1]-pc)%4; kb=((0 if B[1]>0 else 2)+traj[B[0]][1]-pc)%4
        recs.append((ci,A[0],B[0],b,(0-ka)%4,(0-kb)%4))
    if len(bvals)!=1: return False,"bright value not common",None
    b0=list(bvals)[0]
    chain_idx=set()
    for c in chains: chain_idx|=set(c[:3])
    for i in range(n):
        if i in chain_idx: continue
        x=traj[i][0][-1]
        if (x>>excl)&1: continue
        if not all(((x>>w)&1)==val for w,val in cube): continue
        if (x>>q)&1 or ((x>>f)&1)==b0: return False,f"iso in region {i}",None
    # build Z4 system: unknown (t,w) coefficient multiplies value of wire w at time t
    def rowfor(i,j):
        r={}
        for t in range(len(times)):
            for w in range(NW):
                d=((traj[i][0][t]>>w)&1)-((traj[j][0][t]>>w)&1)
                if d: r[(t,w)]=r.get((t,w),0)+d
        return r
    base_rows=[]; base_rhs=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        base_rows.append(rowfor(la,ci)); base_rhs.append(Ra)
        base_rows.append(rowfor(lb,ci)); base_rhs.append(Rb)
    if solve_z4(base_rows,base_rhs): return True,"ok",(0,[])
    # costed extra terms at the end: CZ (coef 2, cost 1) / CS (coef 1, cost 2) on pairs of final wires
    pairs=[(a,bq) for a in range(NW) for bq in range(a+1,NW)]
    fin={i:traj[i][0][-1] for i in traj}
    best=None
    for k in range(1,maxextra+1):
        for combo in itertools.combinations(pairs,k):
            for coefs in itertools.product((2,1),repeat=k):
                cost=sum(1 if c==2 else 2 for c in coefs)
                if best is not None and cost>=best[0]: continue
                rhs=[]
                for (ci,la,lb,b,Ra,Rb) in recs:
                    for (L,R) in ((la,Ra),(lb,Rb)):
                        val=sum(c*(((fin[L]>>p)&1)*((fin[L]>>r)&1)-((fin[ci]>>p)&1)*((fin[ci]>>r)&1)) for (p,r),c in zip(combo,coefs))
                        rhs.append((R-val)%4)
                if solve_z4(base_rows,rhs): best=(cost,list(zip(combo,coefs)))
        if best is not None and best[0]<=k: break
    if best is None: return False,"no sign fix",None
    return True,"ok",best
