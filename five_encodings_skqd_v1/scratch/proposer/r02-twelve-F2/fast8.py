from frame4 import prep
from frame import *
from quotk import QuotK
TC8={4:1,2:2,6:2}
def solve8(W, data, maxcost=6, coefs=(4,2,6), times=None):
    traj,recs=data
    T=len(W)+1
    vars_=[(t,w) for t in range(T) for w in range(NW)]
    pts=[]; base=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        pts.append((la,ci)); base.append(2*Ra); pts.append((lb,ci)); base.append(2*Rb)
    m=len(pts)
    cols=[[((traj[L][0][t]>>w)&1)-((traj[C][0][t]>>w)&1) for (L,C) in pts] for (t,w) in vars_]
    Q=QuotK(cols,m,3)
    rb=Q.rep(base)
    zero=tuple([0]*m)
    terms={}
    if times is None: times=range(T)
    for t in times:
        for p in range(NW):
            for r in range(p+1,NW):
                v=[(((traj[L][0][t]>>p)&1)*((traj[L][0][t]>>r)&1)-((traj[C][0][t]>>p)&1)*((traj[C][0][t]>>r)&1)) for (L,C) in pts]
                if not any(v): continue
                for c in coefs:
                    rv=Q.rep([c*x for x in v]); cst=TC8[c]
                    if rv==zero: continue
                    if rv not in terms or terms[rv][0]>cst: terms[rv]=(cst,((t,p,r,c),))
    best={zero:(0,())}
    frontier=dict(best)
    items=list(terms.items())
    for it in range(maxcost):
        if rb in best: break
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
    if rb not in best: return None
    cost,combo=best[rb]
    # solution
    tgt=list(base)
    for (t,p,r,c) in combo:
        for e,(L,C) in enumerate(pts):
            xl=traj[L][0][t]; xc=traj[C][0][t]
            tgt[e]-=c*(((xl>>p)&1)*((xl>>r)&1)-((xc>>p)&1)*((xc>>r)&1))
    red,comb=Q.reduce(tgt)
    assert all(v==0 for v in red)
    phases=[(vars_[i][0],vars_[i][1],c%8) for i,c in comb.items() if c%8]
    return cost,combo,phases
PH8={1:[("t",)],2:[("s",)],3:[("s",),("t",)],4:[("z",)],5:[("z",),("t",)],6:[("sdg",)],7:[("tdg",)]}
def emit8(W, phases, combo):
    out=[]; byt={}
    for t,w,c in phases: byt.setdefault(t,[]).append(("ph",w,c))
    for (t,p,r,c) in combo: byt.setdefault(t,[]).append(("q",p,r,c))
    def put(t):
        for it in byt.get(t,[]):
            if it[0]=="ph":
                for g in PH8[it[2]]: out.append(g+(it[1],))
        for it in byt.get(t,[]):
            if it[0]=="q": out.append({4:("cz",it[1],it[2]),2:("cs",it[1],it[2]),6:("csdg",it[1],it[2])}[it[3]])
    put(0)
    for i,g in enumerate(W):
        out.append(g); put(i+1)
    return out
if __name__=="__main__":
    import pickle,sys
    W=[("x",X1),("x",Y0),("rccx",Y0,X1,X0),("x",X1),("x",Y0),("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
       ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
       ("cx",X1,Y1),("x",Y1),("cx",MP,M),("rccx",M,Y1,MP),("cx",MP,M),
       ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
    data,msg=prep(W)
    r=solve8(W,data)
    print(cxcount(W), r[0], r[1], len(r[2]))
