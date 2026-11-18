from frame4 import prep
from frame import *
from howell import Quot
from z4 import solve_z4
TERMC={2:1,1:2,3:2}
def fast_solve(W, data, maxk=2, coefs=(2,1,3), times=None):
    traj,recs=data
    T=len(W)+1
    if times is None: times=range(T)
    vars_=[(t,w) for t in range(T) for w in range(NW)]
    pts=[]; base=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        pts.append((la,ci)); base.append(Ra); pts.append((lb,ci)); base.append(Rb)
    m=len(pts)
    cols=[[((traj[L][0][t]>>w)&1)-((traj[C][0][t]>>w)&1) for (L,C) in pts] for (t,w) in vars_]
    Q=Quot(cols,m)
    rb=Q.rep(base)
    if all(v==0 for v in rb): return (0,())
    terms=[]
    seenv={}
    for t in times:
        for p in range(NW):
            for r in range(p+1,NW):
                v=tuple((((traj[L][0][t]>>p)&1)*((traj[L][0][t]>>r)&1)-((traj[C][0][t]>>p)&1)*((traj[C][0][t]>>r)&1)) for (L,C) in pts)
                if not any(v): continue
                for c in coefs:
                    terms.append(((t,p,r,c),Q.rep([c*x for x in v])))
    best=None
    for tm,rv in terms:
        if rv==rb:
            cst=TERMC[tm[3]]
            if best is None or cst<best[0]: best=(cst,(tm,))
    if maxk>=2:
        d={}
        for tm,rv in terms:
            cst=TERMC[tm[3]]
            if rv not in d or d[rv][0]>cst: d[rv]=(cst,tm)
        for tm,rv in terms:
            need=tuple((a-b)%4 for a,b in zip(rb,rv))
            # rep is homomorphism mod G: rep(b - v1) = rep(rep(b)-rep(v1))
            need=Q.rep(list(need))
            if need in d:
                cst=TERMC[tm[3]]+d[need][0]
                if best is None or cst<best[0]: best=(cst,(tm,d[need][1]))
    return best
def full_solution(W,data,combo):
    """return phases for given combo (verify)"""
    traj,recs=data
    T=len(W)+1
    vars_=[(t,w) for t in range(T) for w in range(NW)]
    A=[];rhs=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        for L,R in ((la,Ra),(lb,Rb)):
            A.append([((traj[L][0][t]>>w)&1)-((traj[ci][0][t]>>w)&1) for (t,w) in vars_])
            val=0
            for (t,p,r,c) in combo:
                xl=traj[L][0][t]; xc=traj[ci][0][t]
                val+=c*(((xl>>p)&1)*((xl>>r)&1)-((xc>>p)&1)*((xc>>r)&1))
            rhs.append((R-val)%4)
    x=solve_z4(A,rhs)
    if x is None: return None
    return [(t,w,c) for (t,w),c in zip(vars_,x) if c]
def emit(W, phases, combo):
    out=[]; byt={}
    for t,w,c in phases: byt.setdefault(t,[]).append(("ph",w,c))
    for (t,p,r,c) in combo: byt.setdefault(t,[]).append(("q",p,r,c))
    def put(t):
        for it in byt.get(t,[]):
            if it[0]=="ph": out.append({1:("s",it[1]),2:("z",it[1]),3:("sdg",it[1])}[it[2]])
        for it in byt.get(t,[]):
            if it[0]=="q": out.append({2:("cz",it[1],it[2]),1:("cs",it[1],it[2]),3:("csdg",it[1],it[2])}[it[3]])
    put(0)
    for i,g in enumerate(W):
        out.append(g); put(i+1)
    return out
