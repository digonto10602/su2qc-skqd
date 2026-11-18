import sys, time, math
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
  # locate end of c2ry block: flags count margolus ops; find index after last c2ry op
  # rebuild: margolus ops, c2ry ops, parity ops
  N=n+nanc; idx=np.arange(2**N)
  inter=[]
  fl=n
  for v,o in ((vx,ox),(vy,oy)):
    if len(o)==2:
      b=P.bright_beta(ctx,v,o[0],o[1],L); inter.append((v,o,b,fl)); fl+=1
  mops=[]; rops=[]
  for v,o,b,f in inter: mops+=P.marg(o[0],o[1],f)
  par=pre[len(mops):]
  for v,o,b,f in inter:
    if b and abs(b)>1e-9:
      rr=P.c2ry(f,L,v,-2*b); par=par[len(rr):]
  vs=P.core_variants(ctx,qy)
  for v,o,b,f in inter:
    if not b or abs(b)<1e-9: continue
    for corr in ('none','czpost','cxpost','czpre','cxpre'):
     for ang in (-2*b, 2*b, -2*b+math.pi, -2*b-math.pi, 2*b+math.pi, 2*b-math.pi):
      g=P.c2ry(f,L,v,ang)
      if corr=='czpost': g=g+[('cz',f,v)]
      if corr=='cxpost': g=g+[('cx',f,v)]
      if corr=='czpre': g=[('cz',f,v)]+g
      if corr=='cxpre': g=[('cx',f,v)]+g
      others=[]
      for v2,o2,b2,f2 in inter:
        if v2!=v and b2 and abs(b2)>1e-9: others+=P.c2ry(f2,L,v2,-2*b2)
      Vp=P.simulate(st,N,mops+g+others+par)
      ok=[vi for vi,core in enumerate(vs) if P.pivot_D(P._continue(Vp.copy(),idx,core),h,L) is not None]
      print(c.key,v,corr,round(ang/math.pi,3),len(ok),ok[:6],flush=True)
