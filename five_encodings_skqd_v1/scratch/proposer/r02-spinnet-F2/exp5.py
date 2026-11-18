import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
def walkcost(V,h,L,N,pre_core):
    r=P.pivot_D(V,h,L)
    if r is None: return None
    typ,D=r
    others=[w for w in range(N) if w!=L]
    Dr={}
    for k,val in D.items():
        Dr[sum(((k>>w)&1)<<i for i,w in enumerate(others))]=val
    (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
    extras,sup2=P.basis_opt(sup,N-1)
    wc2,order2=P.walk(list(sup2))
    return wc2+2*len(extras), len(sup2)
for c in t.cases('full'):
  if sys.argv[1:] and c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre,nanc,best=P.plan(ctx)
  score,W,typ,sup,order,others=best
  N=n+nanc; idx=np.arange(2**N)
  qy=[o for o in W if o[0]=='cx'][len([1])]  # unused
  # find M wire: prefix last op cx(qx,qy)
  pfx=pre
  Mw=pfx[-1][2]; 
  flags=list(range(n,N))
  # find end of core margolus: locate last ('cx',*,t) triple pattern; simply try inserting phase gates at each position after prefix
  base=walkcost(P.simulate(st,N,W),h,L,N,W)
  res=[]
  cands=[('cz',L,Mw)]+[('cz',L,f) for f in flags]
  for k in range(1,len(cands)+1):
    for sub in itertools.combinations(cands,k):
      for pos in sorted(set([len(pre), len(W)])):
        W2=W[:pos]+list(sub)+W[pos:]
        r=walkcost(P.simulate(st,N,W2),h,L,N,W2)
        res.append((r,pos,sub))
  res=[x for x in res if x[0]]
  res.sort(key=lambda x:x[0])
  print(c.key,'base',base,'best',res[0] if res else None,flush=True)
