import sys, importlib.util, time
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
tot=0
for c in t.cases('full'):
  ctx=c.context(0.37); t0=time.time()
  pre,nanc,best=P.plan(ctx)
  score,W,typ,sup,order,others=best
  L=ctx.roles['link']
  rot=P.rotation_ops(L,typ,sup,order,others,0.37)
  ops=P.peephole(W+rot+P.inverse(W))
  print(c.key, 'total',P.cx_cost(ops),'W',P.cx_cost(W),'pre',P.cx_cost(pre),'walk',P.cx_cost(rot),'nsup',len(sup),'nanc',nanc, 'typ',typ, '%.1fs'%(time.time()-t0))
  tot+=P.cx_cost(ops)
print(tot)
