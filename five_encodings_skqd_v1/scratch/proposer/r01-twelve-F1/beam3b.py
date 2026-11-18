import sys, itertools, time
import numpy as np
from common import *
c=ctxs()[1]
def W(b):
    b.cx(0,1); b.cx(3,2); b.cx(5,0); b.cx(0,3); b.cx(4,3)
    a=b.alloc(1)[0]
    b.rccx(1,6,a); b.ch(a,5); b.rccx(1,6,a)
    b.rccx(2,6,a); b.ch(a,4); b.rccx(2,6,a)
    b.x(1); b.x(2); b.rccx(1,2,a); b.ch(a,0); b.rccx(1,2,a); b.x(1); b.x(2)
    b.free([a])
G,U,n=frame(c,W,show_it=False)
NB=int(sys.argv[3]) if len(sys.argv)>3 else 7
pairs=[]
for a in range(2**n):
    for b_ in range(a+1,2**n):
        if abs(G[a,b_])>1e-9: pairs.append((a,b_,G[a,b_].real))
codes0=np.array([p[0] for p in pairs]+[p[1] for p in pairs],dtype=np.int64)
NP=len(pairs)
gates=[]
TOFC=float(sys.argv[1])
for t in range(NB):
    for a in range(NB):
        if a!=t: gates.append(('cx',(a,t),1))
for t in range(NB):
    for a,b_ in [(a,b_) for a,b_ in itertools.combinations([w for w in range(NB) if w!=t],2) if a in (4,5,6) or b_ in (4,5,6)]:
        for pa in (1,0):
            for pb in (1,0):
                gates.append(('ccx',(a,pa,b_,pb,t),TOFC))
def apply(codes,g):
    k,args,_=g
    if k=='cx':
        a,t=args; return codes ^ (((codes>>a)&1)<<t)
    a,pa,b_,pb,t=args
    cond=(((codes>>a)&1)==pa)&(((codes>>b_)&1)==pb)
    return codes ^ (cond.astype(np.int64)<<t)
pct=np.array([bin(i).count('1') for i in range(2**NB)])
def score(CC):
    cc=CC[:,:NP]; bb=CC[:,NP:]
    return np.min(np.stack([pct[cc^bb^(1<<p)].sum(1) for p in range(NB)]),0)
def run(width, maxdepth=14, maxcost=float(sys.argv[5]) if len(sys.argv)>5 else 40):
    beam=[(codes0.copy(),[],0.0)]
    seen=set(); sols=[]
    for depth in range(maxdepth):
        cand=[];meta=[]
        for codes,seq,cost in beam:
            for gi,g in enumerate(gates):
                if cost+g[2]>maxcost: continue
                cand.append(apply(codes,g)); meta.append((seq+[gi],cost+g[2]))
        if not cand: break
        CC=np.array(cand); sc=score(CC)
        costs=np.array([m[1] for m in meta])
        order=np.lexsort((costs,sc+costs*float(sys.argv[4]) if len(sys.argv)>4 else sc))
        nb=[]
        for i in order:
            key=CC[i].tobytes()
            if key in seen: continue
            seen.add(key); nb.append((CC[i],meta[i][0],meta[i][1]))
            if sc[i]==0: sols.append((meta[i][1],[gates[g] for g in meta[i][0]]))
            if len(nb)>=width: break
        beam=nb
        print(depth,'best',sc.min(),'nsol',len(sols),flush=True)
    return sols
print('initial',score(codes0[None,:]))
sols=run(int(sys.argv[2]))
sols.sort(key=lambda s:s[0])
for s in sols[:6]: print(s)
