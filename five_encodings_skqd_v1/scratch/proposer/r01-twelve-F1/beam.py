import sys, itertools, time
import numpy as np
from common import ctxs
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
S=np.asarray(c.states).astype(np.int64)
idx={int(s):i for i,s in enumerate(S)}
NW=7; J=1<<6
# gate list: (kind, args, cost)
gates=[]
for t in range(6):
    for a in range(7):
        if a!=t: gates.append(('cx',(a,t),1))
TOFC=float(sys.argv[1]) if len(sys.argv)>1 else 6
for t in range(6):
    for a,b in itertools.combinations([w for w in range(7) if w!=t],2):
        for pa in (1,0):
            for pb in (1,0):
                gates.append(('ccx',(a,pa,b,pb,t),TOFC))
G=len(gates)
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
def score(codes):  # codes: (N,80)
    cc=codes[:,wc[:,0]]; l1=codes[:,wc[:,1]]^J; l2=codes[:,wc[:,2]]^J
    best=None
    for q in range(6):
        Q=1<<q
        d=np.minimum(pc_tab[l1^cc]+pc_tab[l2^cc^Q], pc_tab[l1^cc^Q]+pc_tab[l2^cc])
        tot=d.sum(1)
        # strong
        a=codes[:,A_]; b=codes[:,B_]; m=codes[:,M_]^J
        tg=np.stack([a,a^Q,b,b^Q],1)
        sd=None
        for p in itertools.permutations(range(4)):
            v=sum(pc_tab[m[:,p[i]]^tg[:,i]] for i in range(4))
            sd=v if sd is None else np.minimum(sd,v)
        ab=a^b
        sd=sd+np.abs(pc_tab[ab]-1)+ (ab==Q)*2
        tot=tot+sd
        best=tot if best is None else np.minimum(best,tot)
    return best
def run(width=3000, maxdepth=22, maxcost=80):
    beam=[(S.copy(),[],0.0)]
    seen=set()
    sols=[]
    for depth in range(maxdepth):
        cand_codes=[];cand_meta=[]
        for codes,seq,cost in beam:
            for gi,g in enumerate(gates):
                if cost+g[2]>maxcost: continue
                nc=apply(codes,g)
                cand_codes.append(nc); cand_meta.append((seq+[gi],cost+g[2]))
        if not cand_codes: break
        CC=np.array(cand_codes)
        sc=score(CC)
        order=np.lexsort((np.array([m[1] for m in cand_meta]), sc))
        nb=[]
        for i in order:
            key=CC[i].tobytes()
            if key in seen: continue
            seen.add(key)
            nb.append((CC[i],cand_meta[i][0],cand_meta[i][1]))
            if sc[i]==0: sols.append((cand_meta[i][1],[gates[g] for g in cand_meta[i][0]]))
            if len(nb)>=width: break
        beam=nb
        print(depth, 'best score', sc[order[0]], 'cost', cand_meta[order[0]][1], 'nsol', len(sols), flush=True)
        if sols: break
    return sols
if __name__=="__main__":
    t=time.time()
    sols=run(width=int(sys.argv[2]) if len(sys.argv)>2 else 500)
    sols.sort(key=lambda s:s[0])
    for s in sols[:5]: print(s)
    print(time.time()-t)
