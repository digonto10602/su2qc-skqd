import sys, itertools
from model import *
exec(open("search2.py").read().split("pairs=[")[0])  # reuse helpers
pairs=[(i,j) for i in range(len(FUN)) for j in range(i+1,len(FUN)) if FUN[i][0]!=FUN[j][0]]
M0=masks(P0); D0=Ds(P0); FULL=(1<<12)-1
def solve_affine(points, vals):
    # find affine functional g(x)=par(mask&x)^c with g(points[i])=vals[i]; return (mask,c) or None
    rows=[]  # gaussian elimination over 8 unknowns (7 mask bits + const)
    for p,val in zip(points,vals):
        r=(p<<1)|1; rows.append((r,val))
    piv={}
    for r,val in rows:
        for b in sorted(piv,reverse=True):
            if (r>>b)&1: r^=piv[b][0]; val^=piv[b][1]
        if r==0:
            if val: return None
            continue
        b=r.bit_length()-1
        # reduce others
        piv[b]=(r,val)
    return True
def center_fix(P):
    # one center-only move: exists E*, choice, v, affine g on centers
    C=[P[24+k] for k in range(12)]
    res=[]
    for Es in range(128):
        if not (Es>>6)&1: continue  # pivot must flip the qj-side... keep general? require qj bit
        opts=[{C[k]^P[k]^Es, C[k]^P[12+k]^Es} for k in range(12)]
        # chains that can be zero
        vs=set()
        for o in opts:
            vs|=o
        vs.discard(0)
        for v in vs:
            if not all(0 in o or v in o for o in opts): continue
            # choice: forced ones
            forced1=[k for k,o in enumerate(opts) if 0 not in o]
            free=[k for k,o in enumerate(opts) if 0 in o and v in o]
            forced0=[k for k,o in enumerate(opts) if v not in o]
            # try free all 0 or search small
            for assign in itertools.product((0,1),repeat=len(free)):
                ones=forced1+[f for f,a in zip(free,assign) if a]
                zeros=forced0+[f for f,a in zip(free,assign) if not a]
                pts=[C[k] for k in ones]+[C[k] for k in zeros]
                vals=[1]*len(ones)+[0]*len(zeros)
                if solve_affine(pts,vals):
                    res.append((Es,v,tuple(sorted(ones))))
                    break
    return res
seen=set(); found=0; tested=0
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
                    seen.add(key); tested+=1
                    r=center_fix(P2)
                    if r:
                        found+=1
                        c=cost(g1,g2,v)+cost(h1,h2,vv)
                        print(c,(g1,g2,v),(h1,h2,vv),r[:3],flush=True)
print("tested",tested,"found",found,file=sys.stderr)
