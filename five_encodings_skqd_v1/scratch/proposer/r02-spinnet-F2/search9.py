import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
from search7 import prefix4, fullcost, search
def chp(c,t,p): return [('x',c)]*p+[('ch',c,t)]+[('x',c)]*p
def core_variants2(ctx,qy):
    L, vx, vy, ox, oy = P.roles(ctx)
    out=[]
    for (a,b) in ((vy,vx),(vx,vy)):
      for zg in (0,1):
        for p1 in (0,1):
          G=[('cx',a,b)]+([('z',a)] if zg else [])+chp(b,a,p1)
          for cz in ([],[('cz',L,vx)],[('cz',L,vy)]):
            for t in (vx,vy):
              for pa in (0,1):
                for pb in (0,1):
                  xs=[('x',L)]*pa+[('x',qy)]*pb
                  tof=xs+P.marg(L,qy,t)+xs
                  for tl in ([],[(vy,vx)],[(vx,vy)]):
                    for zt in ((0,1) if tl else (0,)):
                      for p2 in ((0,1) if tl else (0,)):
                        tail=[]
                        if tl:
                          c_,t_=tl[0]
                          tail=([('z',t_)] if zt else [])+chp(c_,t_,p2)
                        out.append(G+cz+tof+tail)
    return out
t=T.get('spinnet-hop')
keys=sys.argv[1:]
for c in t.cases('full'):
  if c.key not in keys: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  res=search(ctx); base=res[0]; cfg=base[1]
  pre,nanc,mt,flags=prefix4(ctx,cfg['pol'],cfg['orient'],cfg['lm'])
  N=n+nanc; idx=np.arange(2**N)
  Vp=P.simulate(st,N,pre)
  rotf=[f for v,(f,b) in flags.items() if b!=0.0]
  vs=core_variants2(ctx,mt)
  t0=time.time(); best=base[0]; bw=None; nv=0
  for vi,core in enumerate(vs):
    V=P._continue(Vp.copy(),idx,core)
    if P.pivot_D(V,h,L) is None: continue
    nv+=1
    r=fullcost(st,h,N,L,pre+core,[mt]+rotf)
    if r and r[0]<best: best=r[0]; bw=core
  print(c.key,'base',base[0],'best',best,'nvalid',nv,'of',len(vs),'%.0fs'%(time.time()-t0),flush=True)
  if bw: print([o for o in bw if o[0] in ('cx','ch','cz','x','z')])
