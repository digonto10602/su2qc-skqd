import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
ry=P.ry_ops
def skel(a,b,t,al):
    return ry(t,al[0])+[('cx',b,t)]+ry(t,al[1])+[('cx',a,t)]+ry(t,al[2])+[('cx',b,t)]+ry(t,al[3])
def angle_sets():
    out=[]
    for A,B in ((0,0),(math.pi,math.pi),(math.pi,-math.pi),(0,2*math.pi)):
        for which in (0,1):
            for k in range(8):
                psi=k*math.pi/4
                if which==0: s,d=math.pi,psi
                else: s,d=psi,math.pi
                Pp=(s+d)/2; Qq=(s-d)/2
                out.append(((A+Pp)/2,(B+Qq)/2,(B-Qq)/2,(A-Pp)/2))
    return out
SQ={'I':[],'H':['h'],'X':['x'],'Z':['z'],'S':['s'],'HS':['s','h'],'SH':['h','s'],'XH':['h','x']}
def sq(names,w): return [(n,w) for n in names]
t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key!=sys.argv[1]: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre,nanc,qx,qy,flags=P.prefix(ctx,True)
  N=n+nanc; idx=np.arange(2**N)
  Vp=P.simulate(st,N,pre)
  AS=angle_sets()
  found=[]; t0=time.time()
  for (cc,tt) in ((vx,vy),(vy,vx)):
    Ulist=[[('cx',cc,tt)]+sq(SQ[g1],vx)+sq(SQ[g2],vy) for g1,g2 in itertools.product(SQ,SQ)]
    if len(sys.argv)>2 and sys.argv[2]=='ch': Ulist=[[('cx',cc,tt),('ch',tt,cc)],[('cx',cc,tt),('z',tt),('ch',tt,cc)]]
    for U in Ulist:
      Vu=P._continue(Vp.copy(),idx,U)
      for tw in (vx,vy):
        for pa in (0,1):
          for pb in (0,1):
            xs=[('x',L)]*pa+[('x',qy)]*pb
            for (a,b) in ((L,qy),(qy,L)):
              for al in AS:
                g=xs+skel(a,b,tw,al)+xs
                V=P._continue(Vu.copy(),idx,g)
                r=P.pivot_D(V,h,L)
                if r is not None:
                  found.append((U,tw,pa,pb,a,b,al,r[0]))
  print(c.key,'valid',len(found),'%.1fs'%(time.time()-t0),flush=True)
  # evaluate walk for distinct
  others=[w for w in range(N) if w!=L]
  best=None
  for (U,tw,pa,pb,a,b,al,typ) in found:
    xs=[('x',L)]*pa+[('x',qy)]*pb
    W=pre+U+xs+skel(a,b,tw,al)+xs
    V=P.simulate(st,N,W); typ,D=P.pivot_D(V,h,L)
    Dr={}
    for k_,val in D.items(): Dr[sum(((k_>>w)&1)<<i for i,w in enumerate(others))]=val
    (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
    ex,s2=P.basis_opt(sup,N-1); wc2,o2=P.walk(list(s2))
    W2=W+[('cx',others[x],others[y]) for x,y in ex]
    ops=P.peephole(W2+P.rotation_ops(L,typ,s2,o2,others,0.37)+P.inverse(W2))
    sc=(P.cx_cost(ops),len(s2))
    if best is None or sc<best[0]: best=(sc,U,tw,pa,pb,a,b,[round(x/math.pi,3) for x in al])
  print(c.key,'best',best,flush=True)
