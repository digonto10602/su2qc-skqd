import sys, pickle
from model import *
exec(open("search2.py").read().split("pairs=[")[0])
pairs=[(i,j) for i in range(len(FUN)) for j in range(i+1,len(FUN)) if FUN[i][0]!=FUN[j][0]]
M0=masks(P0); D0=Ds(P0); FULL=(1<<12)-1
def modD(x,D):
    # canonical rep of x mod <D>: clear highest bit of D
    hb=D.bit_length()-1
    return x^D if (x>>hb)&1 else x
seen={}; 
from collections import Counter
cnt=Counter()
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
                    key=tuple(P2)
                    if key in seen: continue
                    Dc=P2[0]^P2[12]
                    ek=[modD(P2[24+k]^P2[k],Dc) for k in range(12)]
                    nd=len(set(ek)); cnt[nd]+=1
                    c=cost(g1,g2,v)+cost(h1,h2,vv)
                    if key not in seen or seen[key][0]>c: seen[key]=(c,(g1,g2,v),(h1,h2,vv),nd)
print(cnt)
pickle.dump(seen,open("dconf.pkl","wb"))
