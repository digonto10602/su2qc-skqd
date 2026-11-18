import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
ry=P.ry_ops
def skel(a,b,t,al):
    return ry(t,al[0])+[('cx',b,t)]+ry(t,al[1])+[('cx',a,t)]+ry(t,al[2])+[('cx',b,t)]+ry(t,al[3])
def signs():
    out=[]
    for A,B in ((0,0),(math.pi,math.pi)):
        for s1 in (math.pi,-math.pi):
            for s2 in (0,2*math.pi):
                Pp=(s1+s2)/2; Qq=(s1-s2)/2
                out.append(((A+Pp)/2,(B+Qq)/2,(B-Qq)/2,(A-Pp)/2))
    return out
t=T.get('spinnet-hop')
key=sys.argv[1]
for c in t.cases('full'):
  if c.key!=key: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  a=ox[0]; b=oy[0]
  N=n; idx=np.arange(2**N)
  others=[w for w in range(N) if w!=L]
  Gs=[[('cx',vy,vx),('ch',vx,vy)],[('cx',vx,vy),('ch',vy,vx)],[('cx',vy,vx),('z',vy),('ch',vx,vy)],[('cx',vx,vy),('z',vx),('ch',vy,vx)]]
  P1s=[[('cx',a,L)],[('cx',b,L)],[]]
  P2s=[[('cx',a,b)],[('cx',b,a)]]
  best=None; nvalid=0; t0=time.time(); cache={}
  for p1 in P1s:
    for p2 in P2s:
      Mw=p2[0][2]
      for G in Gs:
        for tw in (vx,vy):
          for ctrl in ((L,Mw),(Mw,L),(L,a if Mw!=a else b),(L,vx if tw==vy else vy)):
            for pa in (0,1):
              for pb in (0,1):
                xs=[('x',ctrl[0])]*pa+[('x',ctrl[1])]*pb
                for al in signs()[:1]:
                  mg=xs+skel(ctrl[0],ctrl[1],tw,al)+xs
                  blocks=[p1,p2,G,mg]
                  for perm in itertools.permutations(range(4)):
                    W=[]
                    for i in perm: W+=blocks[i]
                    V=P.simulate(st,N,W)
                    r=P.pivot_D(V,h,L)
                    if r is None: continue
                    nvalid+=1
                    typ,D=r
                    Dr={}
                    for k_,val in D.items(): Dr[sum(((k_>>w)&1)<<i for i,w in enumerate(others))]=val
                    kk=tuple(sorted((x,round(y,9)) for x,y in Dr.items()))
                    if kk not in cache:
                      (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
                      ex,s2=P.basis_opt(sup,N-1); wc2,o2=P.walk(list(s2))
                      cache[kk]=(wc2,ex,s2,o2)
                    wc2,ex,s2,o2=cache[kk]
                    W2=W+[('cx',others[x],others[y]) for x,y in ex]
                    ops=P.peephole(W2+P.rotation_ops(L,typ,s2,o2,others,0.37)+P.inverse(W2))
                    sc=(P.cx_cost(ops),len(s2))
                    if best is None or sc<best[0]: best=(sc,W)
  print(key,'valid',nvalid,'best',best[0] if best else None,'%.0fs'%(time.time()-t0))
  if best: print([o for o in best[1] if o[0] in ('cx','ch','cz','x','z')])
