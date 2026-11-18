"""Z8 phase solver with free phases also inside PRE (tau frame + flags), constrained to be constant on the strong chain."""
import numpy as np
from frame import *
from frame4 import prep
from quotk import QuotK
from model import S as SS, H as HH
TC8={4:1,2:2,6:2}
TAUF7=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
FLAGS=[("x",X1),("x",Y1),("rccx",X1,Y1,A2),("x",X1),("x",Y1)]
strong_idx=sorted(set([i for i in range(n) for j in range(n) if abs(HH[i,j])>1e-12 and sum(abs(HH[i,:])>1e-12)>=4] +
                      [j for i in range(n) for j in range(n) if abs(HH[i,j])>1e-12 and sum(abs(HH[i,:])>1e-12)>=4]))
assert len(strong_idx)==6
def solve8p(W, maxcost=6, pre=TAUF7+FLAGS, coefs=(4,2,6)):
    import frame
    frame.PRE[:]=pre
    data,msg=prep(W)
    if data is None: return None,msg
    traj,recs=data
    # full trajectories through pre
    full={}
    for i in range(n):
        x=int(SS[i]); seq=[x]
        for g in pre: x,_=apply_gate(g,x,0); seq.append(x)
        full[i]=seq[:-1]+traj[i][0]   # traj[i][0][0] equals seq[-1]
    TP=len(pre); T=TP+len(W)+1
    vars_=[(t,w) for t in range(T) for w in range(NW)]
    pts=[]; base=[]
    for (ci,la,lb,b,Ra,Rb) in recs:
        pts.append((la,ci)); base.append(2*Ra); pts.append((lb,ci)); base.append(2*Rb)
    # strong constancy: PRE-time variables only (t<TP); rows for strong states s_i vs s_0, target 0
    s0=strong_idx[0]
    spts=[(si,s0) for si in strong_idx[1:]]
    m=len(pts)+len(spts)
    def col(t,w):
        c=[((full[L][t]>>w)&1)-((full[C][t]>>w)&1) for (L,C) in pts]
        if t<TP: c+=[((full[L][t]>>w)&1)-((full[C][t]>>w)&1) for (L,C) in spts]
        else: c+=[0]*len(spts)
        return c
    cols=[col(t,w) for (t,w) in vars_]
    Q=QuotK(cols,m,3)
    tgt0=base+[0]*len(spts)
    rb=Q.rep(tgt0)
    zero=tuple([0]*m)
    terms={}
    for t in range(TP,T):
        for p in range(NW):
            for r in range(p+1,NW):
                v=[(((full[L][t]>>p)&1)*((full[L][t]>>r)&1)-((full[C][t]>>p)&1)*((full[C][t]>>r)&1)) for (L,C) in pts]+[0]*len(spts)
                if not any(v): continue
                for c in coefs:
                    rv=Q.rep([c*x for x in v]); cst=TC8[c]
                    if rv==zero: continue
                    if rv not in terms or terms[rv][0]>cst: terms[rv]=(cst,((t-TP,p,r,c),v))
    best={zero:(0,())}
    frontier=dict(best); items=list(terms.items())
    for it in range(maxcost):
        if rb in best: break
        new={}
        for rep0,(c0,tm0) in frontier.items():
            for rv,(c1,tm1) in items:
                c=c0+c1
                if c>maxcost: continue
                s=Q.rep([a+b for a,b in zip(rep0,rv)])
                if s not in best or best[s][0]>c:
                    best[s]=(c,tm0+(tm1,)); new[s]=best[s]
        frontier=new
        if not frontier: break
    if rb not in best: return None,"no fix"
    cost,combo=best[rb]
    tgt=list(tgt0)
    for (tm,v) in combo:
        c=tm[3]
        tgt=[a-c*x for a,x in zip(tgt,v)]
    red,comb=Q.reduce(tgt)
    assert all(x==0 for x in red)
    phases=[(vars_[i][0],vars_[i][1],c%8) for i,c in comb.items() if c%8]
    return (cost,[tm for tm,v in combo],phases,TP),"ok"
if __name__=="__main__":
    import pickle,sys
    W=pickle.load(open(sys.argv[1],"rb"))
    if isinstance(W,tuple): W=W[0]
    r,msg=solve8p(W)
    print(msg, None if r is None else (r[0],r[1],len(r[2])))
    if r: print(r[2])
