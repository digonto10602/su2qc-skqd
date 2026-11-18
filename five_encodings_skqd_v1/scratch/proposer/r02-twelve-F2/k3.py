from fast import *
import itertools
from howell import Quot
def solve_k(W, data, maxcost):
    traj,recs=data
    T=len(W)+1
    vars_=[(t,w) for t in range(T) for w in range(NW)]
    pts=[]; base=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        pts.append((la,ci)); base.append(Ra); pts.append((lb,ci)); base.append(Rb)
    m=len(pts)
    Q=Quot([[((traj[L][0][t]>>w)&1)-((traj[C][0][t]>>w)&1) for (L,C) in pts] for (t,w) in vars_],m)
    rb=Q.rep(base)
    terms={}
    for t in range(T):
        for p in range(NW):
            for r in range(p+1,NW):
                v=[(((traj[L][0][t]>>p)&1)*((traj[L][0][t]>>r)&1)-((traj[C][0][t]>>p)&1)*((traj[C][0][t]>>r)&1)) for (L,C) in pts]
                if not any(v): continue
                for c in (2,1,3):
                    rv=Q.rep([c*x for x in v]); cst=TERMC[c]
                    if rv not in terms or terms[rv][0]>cst: terms[rv]=(cst,((t,p,r,c),))
    # closure by sums up to maxcost (dynamic programming over quotient reps)
    best={tuple([0]*m):(0,())}
    frontier=dict(best)
    items=list(terms.items())
    for it in range(4):
        new={}
        for rep0,(c0,tm0) in frontier.items():
            for rv,(c1,tm1) in items:
                c=c0+c1
                if c>maxcost: continue
                s=Q.rep([a+b for a,b in zip(rep0,rv)])
                if s not in best or best[s][0]>c:
                    best[s]=(c,tm0+tm1); new[s]=best[s]
        frontier=new
        if not frontier: break
    return best.get(rb)
if __name__=="__main__":
    base=[("cx",A1,X0),
       ("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
       ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
       ("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1),
       ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
    TOF=[3,6,11,16]
    for vs in [(1,1,1,1),(1,1,2,1),(1,2,1,1),(1,2,2,1),(2,1,1,1),(2,1,2,1),(1,1,0,1),(2,1,1,2),(1,1,1,2)]:
        W=list(base)
        for i,v in zip(TOF,vs):
            _,a,b,t=base[i]
            if i==3: a,b=X1,MP
            W[i]=[("ccx",a,b,t),("rccx",a,b,t),("rccx",b,a,t)][v]
        data,msg=prep(W)
        if data is None: print(vs,msg); continue
        r=solve_k(W,data,maxcost=5)
        print(vs,cxcount(W),r,None if r is None else cxcount(W)+r[0],flush=True)
    