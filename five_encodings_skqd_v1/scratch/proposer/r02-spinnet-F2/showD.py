import sys
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key!=sys.argv[1]: continue
  ctx=c.context(0.37)
  pre,nanc,best=P.plan(ctx)
  score,W,typ,sup,order,others=best
  L=ctx.roles['link']; n=ctx.n_data; N=n+nanc
  print(ctx.roles, 'others',others, typ)
  print('W',[o for o in W if o[0] not in ('rz','s','sdg','h','t','tdg')])
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  V=P.simulate(st,N,W); r=P.pivot_D(V,h,L); typ,D=r
  for k in sorted(D): print(format(k,'0%db'%N), round(D[k],4))
  print('support', {format(s,'0%db'%(N-1)):round(v,4) for s,v in sup.items()})
