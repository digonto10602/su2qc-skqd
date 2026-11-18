import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
ry=P.ry_ops
def ucry(f,c,v,ang):
    # ang indexed (f,c) in order 00,01,10,11 -> gray: ry w0 cx(f) ry w1 cx(c) ry w2 cx(f) ry w3 cx(c)
    a00,a01,a10,a11=ang
    # angle(f,c)=w0+(-1)^f w1+(-1)^(f+c) w2+(-1)^c w3
    M=np.array([[1,1,1,1],[1,1,-1,-1],[1,-1,-1,1],[1,-1,1,-1]],float)
    w=np.linalg.solve(M,np.array([a00,a01,a10,a11]))
    return ry(v,w[0])+[('cx',f,v)]+ry(v,w[1])+[('cx',c,v)]+ry(v,w[2])+[('cx',f,v)]+ry(v,w[3])+[('cx',c,v)]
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
  Gs=[[('cx',vy,vx),('ch',vx,vy)],[('cx',vx,vy),('ch',vy,vx)],[('cx',vy,vx),('z',vy),('ch',vx,vy)],[('cx',vx,vy),('z',vx),('ch',vy,vx)]]
  grid=[k*math.pi/4 for k in range(8)]
  found=[]; t0=time.time(); cnt=0
  for G in Gs:
    Vg=P._continue(Vp.copy(),idx,G)
    for tw in (vx,vy):
      for ang in itertools.product(grid,repeat=4):
        if sum(1 for x in ang if x%(2*math.pi)!=0)<2: continue
        g=ucry(L,qy,tw,ang)
        V=P._continue(Vg.copy(),idx,g)
        for post in ([],[('h',tw)],[('z',tw)]):
          cnt+=1
          V2=P._continue(V.copy(),idx,post) if post else V
          r=P.pivot_D(V2,h,L)
          if r is not None: found.append((G,tw,[round(x/math.pi,2) for x in ang],post))
  print(key,'tried',cnt,'found',len(found),'%.0fs'%(time.time()-t0))
  for f in found[:10]: print(f)
