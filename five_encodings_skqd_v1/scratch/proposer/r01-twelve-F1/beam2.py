import sys, itertools, time
import numpy as np
from common import *
from chains import get_chains
c=ctxs()[1]
def W(b):
    b.cx(0,1); b.cx(3,2); b.cx(5,0); b.cx(0,3); b.cx(4,3)
    a=b.alloc(1)[0]
    b.rccx(1,6,a); b.ch(a,5); b.rccx(1,6,a)
    b.rccx(2,6,a); b.ch(a,4); b.rccx(2,6,a)
    b.x(1); b.x(2); b.rccx(1,2,a); b.ch(a,0); b.rccx(1,2,a); b.x(1); b.x(2)
    b.free([a])
G,U,n=frame(c,W,show_it=False)
NB=n
pairs=[]
for a in range(2**n):
    for b_ in range(a+1,2**n):
        if abs(G[a,b_])>1e-9: pairs.append((a,b_,G[a,b_].real))
S=[int(s) for s in c.states]
occ=set()
for s in S:
    col=U[:,s]
    for k in np.nonzero(np.abs(col)>1e-9)[0]: occ.add(int(k))
pc=set([p[0] for p in pairs]+[p[1] for p in pairs])
others=sorted(occ-pc)
print('pairs',len(pairs),'occupied',len(occ),'others',len(others))
strong_i=[i for i,p in enumerate(pairs) if abs(abs(p[2])-1)<1e-9][0]
codes0=np.array([p[0] for p in pairs]+[p[1] for p in pairs]+others,dtype=np.int64)
NP=len(pairs)
gates=[]
TOFC=float(sys.argv[1]) if len(sys.argv)>1 else 6
for t in range(NB):
    for a in range(NB):
        if a!=t: gates.append(('cx',(a,t),1))
for t in range(NB):
    for a,b_ in itertools.combinations([w for w in range(NB) if w!=t],2):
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
wmask=np.ones(NP,bool); wmask[strong_i]=False
def score(CC):
    cc=CC[:,:NP]; bb=CC[:,NP:2*NP]; oo=CC[:,2*NP:]
    best=None
    for p in range(NB):
        dp=pct[cc^bb^(1<<p)].sum(1)
        for r in range(NB):
            if r==p: continue
            rc=(cc>>r)&1
            sr=(1-rc).sum(1)+((oo>>r)&1).sum(1)
            for g in range(NB):
                if g in (p,r): continue
                gc=(cc>>g)&1
                sg=(gc[:,wmask]).sum(1)+(1-gc[:,strong_i])
                tot=2*dp+sr+sg
                best=tot if best is None else np.minimum(best,tot)
    return best
def run(width, maxdepth=16, maxcost=60):
    beam=[(codes0.copy(),[],0.0)]
    seen=set(); sols=[]
    for depth in range(maxdepth):
        cand=[];meta=[]
        for codes,seq,cost in beam:
            for gi,g in enumerate(gates):
                if cost+g[2]>maxcost: continue
                cand.append(apply(codes,g)); meta.append((seq+[gi],cost+g[2]))
        CC=np.array(cand); sc=score(CC)
        order=np.lexsort((np.array([m[1] for m in meta]),sc))
        nb=[]
        for i in order:
            key=CC[i].tobytes()
            if key in seen: continue
            seen.add(key); nb.append((CC[i],meta[i][0],meta[i][1]))
            if sc[i]==0: sols.append((meta[i][1],[gates[g] for g in meta[i][0]]))
            if len(nb)>=width: break
        beam=nb
        print(depth,'best',sc[order[0]],'cost',meta[order[0]][1],'nsol',len(sols),flush=True)
        if sols: break
    return sols
sc0=score(codes0[None,:]); print('initial score',sc0)
t=time.time()
sols=run(int(sys.argv[2]) if len(sys.argv)>2 else 300)
sols.sort(key=lambda s:s[0])
for s in sols[:4]: print(s)
print(time.time()-t)
