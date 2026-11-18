import sys
import fenc.compress.tasks as T, numpy as np
t=T.get('spinnet-hop')
want=sys.argv[1]
for c in t.cases('full'):
  if c.key!=want: continue
  ctx=c.context(0.37)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); n=ctx.n_data
  print(ctx.roles)
  print('states', [format(s,'0%db'%n) for s in st])
  for j in range(len(st)):
    for i in range(len(st)):
      if abs(h[i,j])>1e-12 and i<=j: print(format(st[i],'0%db'%n), format(st[j],'0%db'%n), np.round(h[i,j],4))
    if abs(h[j,j])>1e-12: pass
