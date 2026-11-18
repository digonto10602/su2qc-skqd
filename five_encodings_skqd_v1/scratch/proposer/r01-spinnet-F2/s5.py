import sys,time,itertools
sys.path.insert(0,'.')
from common import *
import draft as P
key=sys.argv[1]
c=[c for c in TASK.cases('full') if c.key==key][0]
ctx=c.context(0.37)
n=ctx.n_data; L=ctx.roles['link']; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
pre,nanc,qx,qy,flags=P.prefix(ctx,True); N=n+nanc
Lr,vx,vy,ox,oy=P.roles(ctx)
Vp=P.simulate(st,N,pre); idx=np.arange(2**N)
Gs=[[('cx',vy,vx),('ch',vx,vy)],[('cx',vx,vy),('ch',vy,vx)],[('cx',vy,vx),('z',vy),('ch',vx,vy)],[('cx',vx,vy),('z',vx),('ch',vy,vx)]]
czs=[[],[('cz',L,vx)],[('cz',L,vy)]]+[[('cz',f,t)] for f in flags for t in (L,vx,vy)]
tails=[[],[('ch',vy,vx)],[('ch',vx,vy)],[('z',vx),('ch',vy,vx)],[('z',vy),('ch',vx,vy)]]
cw=[L,qy,vx,vy]+flags
t0=time.time(); res=[]; cnt=0
for G in Gs:
  for cz in czs:
    for t in (vx,vy):
      for a,b in itertools.combinations([w for w in cw if w!=t],2):
        for pa in (0,1):
          for pb in (0,1):
            xs=[('x',a)]*pa+[('x',b)]*pb
            tof=xs+P.marg(a,b,t)+xs
            for tl in tails:
                cc=G+cz+tof+tl; cnt+=1
                V=P._continue(Vp.copy(),idx,cc)
                r=P.pivot_D(V,h,L)
                if r is None: continue
                typ,D=r; others=[w for w in range(N) if w!=L]
                Dr={sum(((k>>w)&1)<<i for i,w in enumerate(others)):v for k,v in D.items()}
                (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
                res.append((2*P.cx_cost(pre+cc)+wc,nt,cc))
res.sort(key=lambda x:x[:2])
for x in res[:6]: print(x[:2],[g for g in x[2] if g[0] in ('cx','cz','ch','x','z')])
print(len(res),cnt,'%.1fs'%(time.time()-t0))
