import sys, itertools, time
import numpy as np
from common import ctxs
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
S=np.asarray(c.states).astype(np.int64)
idx={int(s):i for i,s in enumerate(S)}
J=1<<6
gates=[]
for t in range(6):
    for a in range(7):
        if a!=t: gates.append(('cx',(a,t),1))
TOFC=float(sys.argv[1])
for t in range(6):
    for a,b in itertools.combinations([w for w in range(7) if w!=t],2):
        for pa in (1,0):
            for pb in (1,0):
                gates.append(('ccx',(a,pa,b,pb,t),TOFC))
def apply(codes, g):
    k,args,_=g
    if k=='cx':
        a,t=args; return codes ^ (((codes>>a)&1)<<t)
    a,pa,b,pb,t=args
    cond=(((codes>>a)&1)==pa)&(((codes>>b)&1)==pb)
    return codes ^ (cond.astype(np.int64)<<t)
wc=np.array([[idx[x[0]],idx[x[1]],idx[x[2]]] for x in weak])
A_,B_=[idx[v] for v in strong[0]]; M_=[idx[v] for v in strong[1]]
pc_tab=np.array([bin(i).count('1') for i in range(128)])
perms=list(itertools.permutations(range(4)))
def score(codes):
    cc=codes[:,wc[:,0]]; l1=codes[:,wc[:,1]]^J; l2=codes[:,wc[:,2]]^J
    best=None
    a=codes[:,A_]; b=codes[:,B_]; m=codes[:,M_]^J; ab=a^b
    for q in range(6):
        Q=1<<q
        d=np.minimum(pc_tab[l1^cc]+pc_tab[l2^cc^Q], pc_tab[l1^cc^Q]+pc_tab[l2^cc])
        tot=d.sum(1)
        tg=np.stack([a,a^Q,b,b^Q],1)
        sd=None
        for p in perms:
            v=sum(pc_tab[m[:,p[i]]^tg[:,i]] for i in range(4))
            sd=v if sd is None else np.minimum(sd,v)
        sd=sd+np.abs(pc_tab[ab]-1)+(ab==Q)*2
        tot=tot+sd
        best=tot if best is None else np.minimum(best,tot)
    return best
def run(width, maxdepth, maxcost, lam):
    beam=[(S.copy(),[],0.0)]
    seen=set(); sols=[]
    for depth in range(maxdepth):
        cand=[];meta=[]
        for codes,seq,cost in beam:
            for gi,g in enumerate(gates):
                if cost+g[2]>maxcost: continue
                cand.append(apply(codes,g)); meta.append((seq+[gi],cost+g[2]))
        if not cand: break
        CC=np.array(cand); sc=score(CC); costs=np.array([m[1] for m in meta])
        order=np.lexsort((costs, sc+lam*costs))
        nb=[]
        for i in order:
            key=CC[i].tobytes()
            if key in seen: continue
            seen.add(key); nb.append((CC[i],meta[i][0],meta[i][1]))
            if sc[i]==0: sols.append((meta[i][1],[gates[g] for g in meta[i][0]]))
            if len(nb)>=width: break
        beam=nb
        print(depth,'best',sc.min(),'nsol',len(sols),'mincost', min([s[0] for s in sols]) if sols else None, flush=True)
    return sols
sols=run(int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]))
sols.sort(key=lambda s:s[0])
for s in sols[:3]: print(s)
