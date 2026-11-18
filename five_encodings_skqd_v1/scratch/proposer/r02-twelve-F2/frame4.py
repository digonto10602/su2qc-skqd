"""Analyzer v4: free 1q phases anywhere in W; costed CZ/CS terms at any time (positions given)."""
import itertools
from frame import *
from z4 import solve_z4
def prep(W, q=QJ, f=MP, cube=((M,0),), excl=A2):
    traj={}
    for i in range(n):
        x,ph=run(PRE,int(S[i])); seq=[x]
        for g in W:
            x,ph=apply_gate(g,x,ph); seq.append(x)
        traj[i]=(seq,ph)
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
    return (traj,recs),"ok"
def solve(W, data, terms_options, maxk=2, maxcost=None):
    traj,recs=data
    T=len(W)+1
    vars_=[(t,w) for t in range(T) for w in range(NW)]
    def row(i,j): return [((traj[i][0][t]>>w)&1)-((traj[j][0][t]>>w)&1) for (t,w) in vars_]
    A=[]; base=[]
    pts=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        A.append(row(la,ci)); base.append(Ra); pts.append((la,ci))
        A.append(row(lb,ci)); base.append(Rb); pts.append((lb,ci))
    best=None
    for k in range(0,maxk+1):
        for combo in itertools.combinations(terms_options,k):
            cost=sum(c[3] for c in combo)
            if best is not None and cost>=best[0]: continue
            if maxcost is not None and cost>maxcost: continue
            rhs=[]
            for (L,C),R in zip(pts,base):
                val=0
                for (t,p,r,coef,cst) in combo:
                    xl=traj[L][0][t]; xc=traj[C][0][t]
                    val+=coef*(((xl>>p)&1)*((xl>>r)&1)-((xc>>p)&1)*((xc>>r)&1))
                rhs.append((R-val)%4)
            x=solve_z4(A,rhs)
            if x is not None: best=(cost,combo,[(t,w,c) for (t,w),c in zip(vars_,x) if c])
    return best
def term_opts(W, times=None, coefs=((2,1),(1,2),(3,2))):
    T=len(W)+1
    if times is None: times=range(T)
    return [(t,p,r,c,cst) for t in times for p in range(NW) for r in range(p+1,NW) for c,cst in coefs]
def emit(W, phases, combo):
    out=[]
    byt={}
    for t,w,c in phases: byt.setdefault(t,[]).append(("ph",w,c))
    for (t,p,r,c,cst) in combo: byt.setdefault(t,[]).append(("q",p,r,c))
    def put(t):
        for it in byt.get(t,[]):
            if it[0]=="ph": out.append({1:("s",it[1]),2:("z",it[1]),3:("sdg",it[1])}[it[2]])
        for it in byt.get(t,[]):
            if it[0]=="q": out.append({2:("cz",it[1],it[2]),1:("cs",it[1],it[2]),3:("csdg",it[1],it[2])}[it[3]])
    put(0)
    for i,g in enumerate(W):
        out.append(g); put(i+1)
    return out
