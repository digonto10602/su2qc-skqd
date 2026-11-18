import sys
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre,nanc,qx,qy,flags=P.prefix(ctx,True)
  N=n+nanc; idx=np.arange(2**N)
  Vp=P.simulate(st,N,pre)
  vs=P.core_variants(ctx,qy)
  ok=[]
  for vi,core in enumerate(vs):
    nCZ=sum(1 for o in core if o[0]=='cz'); nCH=sum(1 for o in core if o[0]=='ch')
    if P.pivot_D(P._continue(Vp.copy(),idx,core),h,L) is not None: ok.append((nCZ,nCH))
  import collections
  print(c.key,collections.Counter(ok))
