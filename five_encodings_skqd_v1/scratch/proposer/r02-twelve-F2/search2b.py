import sys, itertools
from model import *
order=[c[1] for c in chains]+[c[2] for c in chains]+[c[0] for c in chains]+iso_weak+other
P0=[T[i] for i in order]
NP=len(P0)
LOCAL=[0,4,5,6]
def par(x): return bin(x).count("1")&1
FUN=[(mk,c) for mk in range(1,128) for c in (0,1)]
def masks(P):
    return [sum(((par(mk&p)^c)<<i) for i,p in enumerate(P)) for (mk,c) in FUN]
VS=[v for v in range(1,128) if v & ~sum(1<<b for b in LOCAL)==0]
def apply(P,g1,g2,v):
    (a,ca),(b,cb)=g1,g2
    return [p^v if (par(a&p)^ca) and (par(b&p)^cb) else p for p in P]
def Ds(P): return [P[k]^P[12+k] for k in range(12)]
def Es_ok(P):
    cand=None
    for k in range(12):
        s={P[24+k]^P[k],P[24+k]^P[12+k]}
        cand=s if cand is None else cand&s
        if not cand: return None
    return cand
def hull_excl(P, pts, excl):
    # affine hull of pts; return list of excl points inside
    base=P[pts[0]]; rows=[]
    for i in pts[1:]:
        x=P[i]^base
        for r in rows:
            if x^r < x: x^=r
        if x:
            rows.append(x); rows.sort(reverse=True)
    def inside(y):
        x=y^base
        for r in sorted(rows,reverse=True):
            if x^r<x: x^=r
        return x==0
    return 7-len(rows), [i for i in excl if inside(P[i])]
def cost(g1,g2,v):
    return 6+2*(bin(g1[0]).count("1")-1)+2*(bin(g2[0]).count("1")-1)+2*(bin(v).count("1")-1)
pairs=[(i,j) for i in range(len(FUN)) for j in range(i+1,len(FUN)) if FUN[i][0]!=FUN[j][0]]
print("pairs",len(pairs),file=sys.stderr)
M0=masks(P0)
D0=Ds(P0)
FULL=(1<<12)-1
sols=[]; cntD=[0,0]
surv=0
for (i,j) in pairs:
    S=M0[i]&M0[j]
    if S==0: continue
    pat=(S^(S>>12))&FULL
    g1,g2=FUN[i],FUN[j]
    for v in VS:
        if par(g1[0]&v) or par(g2[0]&v): continue
        D=[D0[k]^(v if (pat>>k)&1 else 0) for k in range(12)]
        if len(set(D))>2: continue
        surv+=1
        P1=apply(P0,g1,g2,v)
        M1=masks(P1)
        Dset=sorted(set(D))
        # targets for T2: groups
        if len(Dset)==1:
            opts=[(0,None)]
        else:
            ga=sum(1<<k for k in range(12) if D[k]==Dset[0]); gb=FULL^ga
            opts=[(ga,Dset[0]^Dset[1]),(gb,Dset[0]^Dset[1])]
        for (i2,j2) in pairs:
            S2=M1[i2]&M1[j2]
            if S2==0: continue
            pat2=(S2^(S2>>12))&FULL
            h1,h2=FUN[i2],FUN[j2]
            for want,v2 in opts:
                if pat2!=want: continue
                vlist=[v2] if v2 is not None else VS
                for vv in vlist:
                    if par(h1[0]&vv) or par(h2[0]&vv): continue
                    P2=apply(P1,h1,h2,vv)
                    cntD[0]+=1; E=Es_ok(P2)
                    if not E: continue
                    cntD[1]+=1
                    cod,bad=hull_excl(P2,list(range(36)),list(range(36,60)))
                    if bad: continue
                    _,bad2=hull_excl(P2,list(range(36)),list(range(60,80)))
                    c=cost(g1,g2,v)+cost(h1,h2,vv)
                    sols.append((c,cod,len(bad2),(g1,g2,v),(h1,h2,vv),sorted(E)))
print("cnt",cntD,"surv",surv,"sols",len(sols),file=sys.stderr)
sols.sort()
for s in sols[:60]: print(s)
import pickle; pickle.dump(sols,open("sols2.pkl","wb"))
