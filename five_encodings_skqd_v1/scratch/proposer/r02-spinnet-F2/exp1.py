import sys, time, math
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
ry=P.ry_ops
_C2=P.c2ry
def g_full(f,c,v,a):
    return _C2(f,c,v,a)
def g3(kind):
    def g(f,c,v,a):
        if kind=='dropL_end':   # ry cx(f) ry cx(L) ry cx(f) ry   -> C2Ry' up to CX(L)
            return ry(v,a/4)+[('cx',f,v)]+ry(v,-a/4)+[('cx',c,v)]+ry(v,a/4)+[('cx',f,v)]+ry(v,-a/4)
        if kind=='dropf_end':   # ry cx(L) ry cx(f) ry cx(L) ry
            return ry(v,a/4)+[('cx',c,v)]+ry(v,-a/4)+[('cx',f,v)]+ry(v,a/4)+[('cx',c,v)]+ry(v,-a/4)
    return g
def run(ctx, gad, allv=True, beta_override=None):
    n = ctx.n_data
    L, vx, vy, ox, oy = P.roles(ctx)
    h = np.asarray(ctx.h); st=[int(s) for s in ctx.states]
    old=P.c2ry
    P.c2ry=gad
    try:
        pre, nanc, qx, qy, flags = P.prefix(ctx, True)
    finally:
        P.c2ry=old
    N=n+nanc; idx=np.arange(2**N)
    Vp=P.simulate(st,N,pre)
    vs=P.core_variants(ctx,qy)
    best=None; nok=0
    for vi,core in enumerate(vs):
        V=P._continue(Vp.copy(),idx,core)
        r=P.pivot_D(V,h,L)
        if r is None: continue
        nok+=1
        typ,D=r
        others=[w for w in range(N) if w!=L]
        Dr={}
        for k,val in D.items():
            Dr[sum(((k>>w)&1)<<i for i,w in enumerate(others))]=val
        (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
        extras,sup2=P.basis_opt(sup,N-1)
        W=pre+core+[('cx',others[a],others[b]) for a,b in extras]
        wc2,order2=P.walk(list(sup2))
        ops=P.peephole(W+P.rotation_ops(L,typ,sup2,order2,others,0.37)+P.inverse(W))
        sc=(P.cx_cost(ops),len(sup2),vi)
        if best is None or sc<best: best=sc
    return nok,best
t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  for name,gad in [('full',g_full),('dropL',g3('dropL_end')),('dropf',g3('dropf_end'))]:
    for sgn in (1,):
      t0=time.time(); print(c.key,name,run(ctx,gad),'%.1f'%(time.time()-t0),flush=True)
