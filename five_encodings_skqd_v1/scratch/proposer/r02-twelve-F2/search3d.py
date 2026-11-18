import sys, itertools, pickle
from model import *
from relax import block_sep, block_sep2
exec(open("search2.py").read().split("pairs=[")[0])
pairs=[(i,j) for i in range(len(FUN)) for j in range(i+1,len(FUN)) if FUN[i][0]!=FUN[j][0]]
M0=masks(P0); D0=Ds(P0); FULL=(1<<12)-1
def affine_all(points, vals):
    """all affine functionals (mask,c) over 7 bits matching; brute force"""
    out=[]
    for mk in range(128):
        for c in (0,1):
            if all((par(mk&p)^c)==v for p,v in zip(points,vals)): out.append((mk,c))
    return out
def center_fixes(P):
    C=[P[24+k] for k in range(12)]
    res=[]
    for Es in range(64,128):
        opts=[{C[k]^P[k]^Es, C[k]^P[12+k]^Es} for k in range(12)]
        vs=set().union(*opts); vs.discard(0)
        for v in vs:
            if not all(0 in o or v in o for o in opts): continue
            forced1=[k for k,o in enumerate(opts) if 0 not in o]
            free=[k for k,o in enumerate(opts) if 0 in o and v in o]
            forced0=[k for k,o in enumerate(opts) if v not in o]
            for assign in itertools.product((0,1),repeat=len(free)):
                ones=forced1+[f for f,a in zip(free,assign) if a]
                zeros=forced0+[f for f,a in zip(free,assign) if not a]
                gs=affine_all([C[k] for k in ones]+[C[k] for k in zeros],[1]*len(ones)+[0]*len(zeros))
                for g in gs:
                    if par(g[0]&v): continue
                    res.append((Es,v,g,tuple(sorted(ones))))
    return res
seen=set(); out=[]
for (i,j) in pairs:
    S=M0[i]&M0[j]
    if S==0: continue
    pat=(S^(S>>12))&FULL
    g1,g2=FUN[i],FUN[j]
    for v in VS:
        if par(g1[0]&v) or par(g2[0]&v): continue
        D=[D0[k]^(v if (pat>>k)&1 else 0) for k in range(12)]
        if len(set(D))>2: continue
        P1=apply(P0,g1,g2,v); M1=masks(P1)
        Dset=sorted(set(D))
        if len(Dset)==1: opts=[(0,None)]
        else:
            ga=sum(1<<k for k in range(12) if D[k]==Dset[0]); opts=[(ga,Dset[0]^Dset[1]),(FULL^ga,Dset[0]^Dset[1])]
        for (i2,j2) in pairs:
            S2=M1[i2]&M1[j2]
            if S2==0: continue
            pat2=(S2^(S2>>12))&FULL
            h1,h2=FUN[i2],FUN[j2]
            for want,v2 in opts:
                if pat2!=want: continue
                for vv in ([v2] if v2 is not None else VS):
                    if par(h1[0]&vv) or par(h2[0]&vv): continue
                    P2=apply(P1,h1,h2,vv)
                    key=tuple(P2[:36])
                    if key in seen: continue
                    seen.add(key)
                    for (Es,v3,g3,ones) in center_fixes(P2):
                        # apply center-only move to centers (qj=0 points) of all points
                        P3=[p^v3 if ((p>>6)&1)==0 and (par(g3[0]&p)^g3[1]) else p for p in P2]
                        r_=block_sep2(P3,Es)
                        if r_ is None: continue
                        dl,reps=r_
                        cod=dl
                        _,bad2=hull_excl(P3,list(range(36)),list(range(60,80)))
                        c=cost(g1,g2,v)+cost(h1,h2,vv)+6+2*(bin(g3[0]).count("1")-1)+2*(bin(v3).count("1")-1)
                        out.append((c,cod,len(bad2),(g1,g2,v),(h1,h2,vv),(g3,v3),Es,sorted(reps.items())))
out.sort()
print(len(out))
for o in out[:40]: print(o)
pickle.dump(out,open("sols3d.pkl","wb"))
