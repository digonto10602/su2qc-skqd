import sys, pickle, itertools
from model import *
from relax import block_sep2, tauof
exec(open("search2.py").read().split("pairs=[")[0])
seen=pickle.load(open("dconf.pkl","rb"))
FUNS=[(mk,c) for mk in range(1,128) for c in (0,1)]
def modD(x,D):
    hb=D.bit_length()-1
    return x^D if (x>>hb)&1 else x
def move(P,side,g,v):
    return [p^v if ((p>>6)&1)==side and (par(g[0]&p)^g[1]) else p for p in P]
def emoves(P, maxmoves):
    """yield sequences of side-only moves that align E (mod D) and pass separation"""
    D=P[0]^P[12]
    ek=[modD(P[24+k]^P[k],D) for k in range(12)]
    vals=set(ek)
    if len(vals)==1:
        yield [],P; return
    if maxmoves==0: return
    diffs=set(modD(a^b,D) for a in vals for b in vals if a!=b)
    for side in (0,1):
        for g in FUNS:
            if side==1 and par(g[0]&D): continue   # must not split leaf pairs
            for v in diffs:
                for vv in (v, v^D):
                    if (vv>>6)&1: continue
                    if par(g[0]&vv): continue
                    P2=move(P,side,g,vv)
                    D2=P2[0]^P2[12]
                    if any((P2[k]^P2[12+k])!=D2 for k in range(12)): continue
                    ek2=set(modD(P2[24+k]^P2[k],D2) for k in range(12))
                    if len(ek2)>=len(vals): continue
                    for rest,P3 in emoves(P2,maxmoves-1):
                        yield [(side,g,vv)]+rest,P3
out=[]
nmax=int(sys.argv[1]); ndmax=int(sys.argv[2])
cnt=0
for key,(c,t1,t2,nd) in seen.items():
    if nd>ndmax: continue
    P=list(key)
    for mv,P3 in emoves(P,nmax):
        cnt+=1
        D=P3[0]^P3[12]
        for Es in set([P3[24]^P3[0],P3[24]^P3[12]]):
            r=block_sep2(P3,Es)
            if r is None: continue
            cod,reps=r
            out.append((c+sum(6+2*(bin(g[0]).count("1")-1)+2*(bin(v).count("1")-1) for s,g,v in mv),cod,t1,t2,mv,Es,sorted(reps.items())))
print("cnt",cnt,"sols",len(out))
out.sort()
for o in out[:30]: print(o)
pickle.dump(out,open(f"emove_{nmax}_{ndmax}.pkl","wb"))
