import sys, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
t=T.get('spinnet-hop')
SQ=[[],[('h',)],[('z',)],[('x',)],[('s',)],[('h',),('z',)],[('z',),('h',)],[('h',),('s',)],[('s',),('h',)],[('x',),('h',)],[('h',),('x',)]]
def sq(ops,w): return [(o[0],w) for o in ops]
for c in t.cases('full'):
  if c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre,nanc,qx,qy,flags=P.prefix(ctx,True)
  N=n+nanc; idx=np.arange(2**N)
  Vp=P.simulate(st,N,pre)
  found=[]
  cnt=0
  for (cA,cB) in ((vx,vy),(vy,vx)):
    for s1 in SQ:
     for s2 in SQ:
      G=[('cx',cA,cB)]+sq(s1,vx)+sq(s2,vy)
      Vg=P._continue(Vp.copy(),idx,G)
      for cz in ([],[('cz',L,vx)],[('cz',L,vy)]):
        for tw in (vx,vy):
          for pa in (0,1):
            for pb in (0,1):
              xs=[('x',L)]*pa+[('x',qy)]*pb
              tof=xs+P.marg(L,qy,tw)+xs
              for tl in ([],[('h',vx)],[('h',vy)]):
                cnt+=1
                core=cz+tof+tl
                V=P._continue(Vg.copy(),idx,core)
                if P.pivot_D(V,h,L) is not None:
                  found.append(G+core); 
  print(c.key,'tried',cnt,'valid',len(found))
  for f in found[:8]: print([o for o in f if o[0] in ('cx','cz','h','s','z','x')][:14])
