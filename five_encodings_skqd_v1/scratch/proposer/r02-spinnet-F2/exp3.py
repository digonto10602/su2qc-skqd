import sys, time, math, types
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  for mode in ('none','x','y','xy'):
    ph=np.ones(len(st))
    for v,o,tag in ((vx,ox,'x'),(vy,oy,'y')):
      if len(o)==2 and tag in mode:
        b=P.bright_beta(ctx,v,o[0],o[1],L)
        if b is None or abs(b)<1e-9: continue
        for j,s in enumerate(st):
          if (s>>o[0])&1 and (s>>o[1])&1 and (s>>v)&1: ph[j]*=-1
    ctx2=types.SimpleNamespace(**{k:getattr(ctx,k) for k in ('theta','n_data','task','case','roles','states')})
    ctx2.h=(ph[:,None]*h*ph[None,:]); ctx2.case=ctx.case+mode
    try:
      pre,nanc,best=P.plan(ctx2); print(c.key,mode,best[0],flush=True)
    except RuntimeError as e: print(c.key,mode,'fail',flush=True)
