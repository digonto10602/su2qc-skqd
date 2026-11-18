import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
from search7 import prefix4, fullcost

def blocks_of(ops):
    # split into blocks at each 2-qubit gate boundary (keep single-qubit runs attached to following 2q gate)
    out=[]; cur=[]
    for o in ops:
        cur.append(o)
        if o[0] in ('cx','cz','ch'):
            out.append(cur); cur=[]
    if cur: out.append(cur)
    return out
t=T.get('spinnet-hop')
keys=sys.argv[1:]
for c in t.cases('full'):
  if c.key not in keys: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  from search7 import search
  res=search(ctx)
  base=res[0]
  cfg=base[1]
  pre,nanc,mt,flags=prefix4(ctx,cfg['pol'],cfg['orient'],cfg['lm'])
  N=n+nanc
  core=P.core_variants(ctx,mt)[cfg['vi']]
  W=pre+core
  bl=blocks_of(W)
  rotf=[f for v,(f,b) in flags.items() if b!=0.0]
  wires=list(range(N))
  t0=time.time(); best=base[0]; bestW=None; n_ok=0
  for pos in range(len(bl)+1):
    for w in wires:
      for g in ('x','z'):
        W2=sum(bl[:pos],[])+[(g,w)]+sum(bl[pos:],[])
        r=fullcost(st,h,N,L,W2,[mt]+rotf)
        if r:
          n_ok+=1
          if r[0]<best: best=r[0]; bestW=(pos,w,g)
  print(c.key,'base',base[0],'best single Pauli insert',best,bestW,'valid',n_ok,'%.0fs'%(time.time()-t0),flush=True)
