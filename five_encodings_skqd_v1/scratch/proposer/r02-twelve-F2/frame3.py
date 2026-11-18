"""Analyzer v3: returns explicit phase-gate placement. Phase gates allowed after any gate of W (time t) on any wire,
plus costed CZ/CS terms at the end."""
import itertools
from frame import *
from z4 import solve_z4
def analyse3(W, q=QJ, f=MP, cube=((M,0),), excl=A2, maxextra=2, times=None):
    traj={}
    for i in range(n):
        x,ph=run(PRE,int(S[i])); seq=[x]
        for g in W:
            x,ph=apply_gate(g,x,ph); seq.append(x)
        traj[i]=(seq,ph)
    T=len(W)+1
    if times is None: times=list(range(T))
    bvals=set(); recs=[]
    for (ci,l1,l2,a1,a2) in chains:
        xc=traj[ci][0][-1]; x1=traj[l1][0][-1]; x2=traj[l2][0][-1]
        if (xc>>q)&1: return None,"center q=1"
        if {x1,x2}!={xc^(1<<q), xc^(1<<q)^(1<<f)}: return None,"leaves not aligned"
        b=(xc>>f)&1; bvals.add(b)
        for w,val in cube:
            if (xc>>w)&1!=val: return None,"center outside cube"
        if (xc>>excl)&1: return None,"chain flagged"
        if x1==xc^(1<<q): A=(l1,a1); B=(l2,a2)
        else: A=(l2,a2); B=(l1,a1)
        pc=traj[ci][1]
        ka=((0 if A[1]>0 else 2)+traj[A[0]][1]-pc)%4; kb=((0 if B[1]>0 else 2)+traj[B[0]][1]-pc)%4
        recs.append((ci,A[0],B[0],b,(0-ka)%4,(0-kb)%4))
    if len(bvals)!=1: return None,"bright value not common"
    b0=list(bvals)[0]
    chain_idx=set()
    for c in chains: chain_idx|=set(c[:3])
    for i in range(n):
        if i in chain_idx: continue
        x=traj[i][0][-1]
        if (x>>excl)&1: continue
        if not all(((x>>w)&1)==val for w,val in cube): continue
        if (x>>q)&1 or ((x>>f)&1)==b0: return None,f"iso in region {i}"
    vars_=[(t,w) for t in times for w in range(NW)]
    def row(i,j):
        return [((traj[i][0][t]>>w)&1)-((traj[j][0][t]>>w)&1) for (t,w) in vars_]
    A=[]; rhs0=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        A.append(row(la,ci)); rhs0.append(Ra)
        A.append(row(lb,ci)); rhs0.append(Rb)
    fin={i:traj[i][0][-1] for i in traj}
    pairs=[(a,bq) for a in range(NW) for bq in range(a+1,NW)]
    best=None
    for k in range(0,maxextra+1):
        for combo in itertools.combinations(pairs,k):
            for coefs in itertools.product((2,1,3),repeat=k):
                cost=sum(1 if c==2 else 2 for c in coefs)
                if best is not None and cost>=best[0]: continue
                rhs=[]
                for (ci,la,lb,b,Ra,Rb) in recs:
                    for (L,R) in ((la,Ra),(lb,Rb)):
                        val=sum(c*(((fin[L]>>p)&1)*((fin[L]>>r)&1)-((fin[ci]>>p)&1)*((fin[ci]>>r)&1)) for (p,r),c in zip(combo,coefs))
                        rhs.append((R-val)%4)
                x=solve_z4(A,rhs)
                if x is not None: best=(cost,list(zip(combo,coefs)),x)
        if best is not None and best[0]<=k: break
    if best is None: return None,"no sign fix"
    cost,extra,x=best
    phases=[(t,w,c) for (t,w),c in zip(vars_,x) if c]
    return (cost,extra,phases),"ok"
def emit_W(W, phases, extra):
    """W with phase gates inserted; extra terms appended (as ('cz',a,b) or ('cs'/'csdg'))."""
    out=[]
    byt={}
    for t,w,c in phases: byt.setdefault(t,[]).append((w,c))
    def ph(t):
        for w,c in byt.get(t,[]):
            out.append({1:("s",w),2:("z",w),3:("sdg",w)}[c])
    ph(0)
    for i,g in enumerate(W):
        out.append(g); ph(i+1)
    for (a,b),c in extra:
        out.append({2:("cz",a,b),1:("cs",a,b),3:("csdg",a,b)}[c])
    return out
