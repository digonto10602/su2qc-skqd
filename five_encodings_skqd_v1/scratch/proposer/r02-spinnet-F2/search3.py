import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
ry=P.ry_ops
def skel(a,b,t,al):
    return ry(t,al[0])+[('cx',b,t)]+ry(t,al[1])+[('cx',a,t)]+ry(t,al[2])+[('cx',b,t)]+ry(t,al[3])
MARG=(math.pi/4,math.pi/4,-math.pi/4,-math.pi/4)
t=T.get('spinnet-hop')
key=sys.argv[1]
for c in t.cases('full'):
  if c.key!=key: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre,nanc,qx,qy,flags=P.prefix(ctx,True)
  N=n+nanc; idx=np.arange(2**N)
  Vp=P.simulate(st,N,pre)
  fl=list(range(n,N))
  wires=[L,qy,vx,vy]+fl+[qx]
  Gs=[[('cx',vy,vx),('ch',vx,vy)],[('cx',vx,vy),('ch',vy,vx)],[('cx',vy,vx),('z',vy),('ch',vx,vy)],[('cx',vx,vy),('z',vx),('ch',vy,vx)]]
  extras=[]
  for a,b in itertools.permutations(wires,2):
    extras.append([('cx',a,b)]); extras.append([('ch',a,b)])
    if a<b: extras.append([('cz',a,b)])
    extras.append([('x',a),('cx',a,b),('x',a)]); extras.append([('x',a),('ch',a,b),('x',a)])
  found=[]; t0=time.time(); cnt=0
  for G in Gs:
    for tw in (vx,vy):
      for pa in (0,1):
        for pb in (0,1):
          xs=[('x',L)]*pa+[('x',qy)]*pb
          tof=xs+P.marg(L,qy,tw)+xs
          parts=[G[:1],G[1:],tof]
          for pos in range(4):
            for ex in extras:
              core=[]
              for i in range(3):
                if i==pos: core+=ex
                core+=parts[i]
              if pos==3: core+=ex
              for zz in ([],[('z',vx)],[('z',vy)]):
                cnt+=1
                V=P._continue(Vp.copy(),idx,core+zz)
                r=P.pivot_D(V,h,L)
                if r is not None: found.append(core+zz)
  print(key,'tried',cnt,'found',len(found),'%.0fs'%(time.time()-t0))
  for f in found[:10]: print([o for o in f if o[0] in ('cx','cz','ch')])
