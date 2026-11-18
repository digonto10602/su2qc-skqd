import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
from search7 import prefix4, fullcost
t=T.get('spinnet-hop')
key=sys.argv[1]
for c in t.cases('full'):
  if c.key!=key: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  norot=[v for v,o in ((vx,ox),(vy,oy)) if len(o)==2 and abs(P.bright_beta(ctx,v,o[0],o[1],L) or 0)<1e-9]
  pol={v:tuple(int(x) for x in sys.argv[2].split(',')) for v in norot} if len(sys.argv)>2 else {}
  pre,nanc,mt,flags=prefix4(ctx,pol,{},('x','y'))
  N=n+nanc; idx=np.arange(2**N)
  Vp=P.simulate(st,N,pre)
  fl=list(range(n,N))
  W=[L,mt,vx,vy]+fl
  lib=[]
  for a,b in itertools.permutations(W,2):
    lib.append(('cx',a,b)); lib.append(('ch',a,b))
    if a<b: lib.append(('cz',a,b))
  Gs=[[('cx',vy,vx),('ch',vx,vy)],[('cx',vx,vy),('ch',vy,vx)],[('cx',vy,vx),('z',vy),('ch',vx,vy)],[('cx',vx,vy),('z',vx),('ch',vy,vx)]]
  found=[]; t0=time.time(); cnt=0
  for G in Gs:
    for tw in (vx,vy):
      for pa in (0,1):
        for pb in (0,1):
          xs=[('x',L)]*pa+[('x',mt)]*pb
          tof=xs+P.marg(L,mt,tw)+xs
          parts=[G[:1],G[1:],tof]
          # extras e1 at pos p1, e2 at pos p2 (p1<=p2), positions 0..3
          Vcache={}
          for p1 in (2,3):
            for e1 in lib:
              pre1=sum(parts[:p1],[])+[e1]
              V1=P._continue(Vp.copy(),idx,pre1)
              for p2 in range(p1,4):
                mid=sum(parts[p1:p2],[])
                V2=P._continue(V1.copy(),idx,mid) if mid else V1
                for e2 in lib:
                  cnt+=1
                  V3=P._continue(V2.copy(),idx,[e2]+sum(parts[p2:],[]))
                  if P.pivot_D(V3,h,L) is not None:
                    found.append(pre1+mid+[e2]+sum(parts[p2:],[]))
  print(key,'tried',cnt,'found',len(found),'%.0fs'%(time.time()-t0),flush=True)
  rotf=[f for v,(f,b) in flags.items() if b!=0.0]
  best=None
  seen=set()
  for core in found:
    k=tuple(core)
    if k in seen: continue
    seen.add(k)
    r=fullcost(st,h,N,L,pre+core,[])
    if r and (best is None or r[0]<best[0]): best=(r[0],[o for o in core if o[0] in ('cx','cz','ch')])
  print(key,'best',best,flush=True)
