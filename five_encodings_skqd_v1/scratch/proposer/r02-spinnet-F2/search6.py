import sys, time, math, itertools
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T

def prefix3(ctx, pol):
    """pol: dict v->(p0,p1) polarity of the flag at norot 3-valent ends."""
    n=ctx.n_data; L,vx,vy,ox,oy=P.roles(ctx)
    ends=[(vx,ox),(vy,oy)]
    inter=[]
    for v,o in ends:
        if len(o)==2:
            beta=P.bright_beta(ctx,v,o[0],o[1],L)
            rot=beta is not None and abs(beta)>1e-9
            inter.append((v,o,beta if rot else 0.0))
    ops=[]; flags={}
    for i,(v,o,beta) in enumerate(inter):
        f=n+i
        p0,p1=pol.get(v,(0,0)) if beta==0.0 else (0,0)
        xs=[('x',o[0])]*p0+[('x',o[1])]*p1
        ops+=xs+P.marg(o[0],o[1],f)+xs
        flags[v]=(f,beta)
    for v,(f,beta) in flags.items():
        if beta!=0.0: ops+=P.c2ry(f,L,v,-2*beta)
    q={}
    for v,o in ends:
        if len(o)==2:
            ops.append(('cx',o[0],o[1])); q[v]=o[1]
        else: q[v]=o[0]
    qx,qy=q[vx],q[vy]
    ops+=[('cx',qx,L),('cx',qx,qy)]
    return ops,len(inter),qx,qy,flags

def evalW(ctx,st,h,N,L,W):
    V=P.simulate(st,N,W); r=P.pivot_D(V,h,L)
    if r is None: return None
    typ,D=r
    others=[w for w in range(N) if w!=L]
    Dr={}
    for k_,val in D.items(): Dr[sum(((k_>>w)&1)<<i for i,w in enumerate(others))]=val
    (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
    ex,s2=P.basis_opt(sup,N-1); wc2,o2=P.walk(list(s2))
    W2=W+[('cx',others[x],others[y]) for x,y in ex]
    ops=P.peephole(W2+P.rotation_ops(L,typ,s2,o2,others,0.37)+P.inverse(W2))
    return P.cx_cost(ops),len(s2)

t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  n=ctx.n_data; L, vx, vy, ox, oy = P.roles(ctx)
  st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
  pre0,nanc,best0=P.plan(ctx)
  vi_par=best0[0][2]
  norot=[v for v,o in ((vx,ox),(vy,oy)) if len(o)==2 and abs(P.bright_beta(ctx,v,o[0],o[1],L) or 0)<1e-9]
  res=[]
  t0=time.time()
  for pols in itertools.product(itertools.product((0,1),repeat=2),repeat=len(norot)):
    pol=dict(zip(norot,pols))
    pre,nanc,qx,qy,flags=prefix3(ctx,pol)
    N=n+nanc
    vs=P.core_variants(ctx,qy)
    for vi in (P.VARIANTS_3 if len(ox)==2 or len(oy)==2 else P.VARIANTS_2):
      r=evalW(ctx,st,h,N,L,pre+vs[vi])
      if r: res.append((r,pols,vi))
  res.sort()
  print(c.key,'parent',best0[0],'best',res[0] if res else None,'%.0fs'%(time.time()-t0),flush=True)
