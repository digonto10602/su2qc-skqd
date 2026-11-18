import sys, collections
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  bit=lambda s,w:(s>>w)&1
  keep=[]
  for j,s in enumerate(st):
    dark=False
    for v,o in ((vx,ox),(vy,oy)):
      if len(o)==2:
        sx=bit(s,L)^bit(s,o[0])^bit(s,o[1])
        if sx==1 and bit(s,v)==1: dark=True
    if not dark: keep.append(j)
  st2=[st[j] for j in keep]; h2=h[np.ix_(keep,keep)]
  print('removed',len(st)-len(st2), 'removed states coupling:', np.abs(h[np.ix_([j for j in range(len(st)) if j not in keep],range(len(st)))]).max())
  pre,nanc,qx,qy,flags=P.prefix(ctx,True)
  N=n+nanc; idx=np.arange(2**N)
  Vp=P.simulate(st2,N,pre)
  ok=collections.Counter()
  for vi,core in enumerate(P.core_variants(ctx,qy)):
    nCZ=sum(1 for o in core if o[0]=='cz'); nCH=sum(1 for o in core if o[0]=='ch')
    if P.pivot_D(P._continue(Vp.copy(),idx,core),h2,L) is not None: ok[(nCZ,nCH)]+=1
  print(c.key,ok)
