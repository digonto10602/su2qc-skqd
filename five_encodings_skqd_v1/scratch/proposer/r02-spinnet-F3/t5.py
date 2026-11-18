import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
from walsh import walsh_best
for key in ['2x2-hop1','2x2-hop3']:
  ctx=load(key); P=Prob(ctx)
  r=ctx.roles; L=r['link']; a=[w for w in r['x']['links'] if w!=L][0]; b=[w for w in r['y']['links'] if w!=L][0]; vx=r['x']['vertex']; vy=r['y']['vertex']
  best=None
  for zz in ([],[('z',vy)]):
   for pl,pq,pt in itertools.product((0,1),(0,1),(0,1)):
    for tgt in (vx,vy):
     for vo in (0,1):
      A,B=(vx,vy) if vo==0 else (vy,vx)
      xs=([('x',L)] if pl else [])+([('x',b)] if pq else [])+([('x',tgt)] if pt else [])
      ops=[('cx',a,L),('cx',a,b)]+zz+[('cx',A,B),('ch',B,A)]+xs+[('mg',L,b,tgt)]+xs
      out=P.pivot(ops)
      if out is None: continue
      rest,idx,g=out
      wb=walsh_best(idx,g,len(rest))
      if best is None or wb[0]<best[0][0]: best=(wb,ops,rest,idx,g)
  wb,ops,rest,idx,g=best
  print(key, ops); print('rest',rest, 'cost',wb[0],'const',wb[1])
  for m,c in wb[2]: print('  ', [rest[i] for i in range(len(rest)) if (m>>i)&1], round(c,4))
  print('  g table:', sorted(zip(idx.tolist(), np.round(g,3).tolist())))
