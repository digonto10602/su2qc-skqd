import sys, time, math
sys.path.insert(0,'scratch/proposer/r02-spinnet-F2')
import parent as P, numpy as np
import fenc.compress.tasks as T
ry=P.ry_ops
_C2=P.c2ry
def nogad(f,c,v,a): return []
def run(ctx):
    n = ctx.n_data
    L, vx, vy, ox, oy = P.roles(ctx)
    h = np.asarray(ctx.h); st=[int(s) for s in ctx.states]
    P.c2ry=nogad
    try:
        pre, nanc, qx, qy, flags = P.prefix(ctx, True)
    finally:
        P.c2ry=_C2
    # rotation ends
    rots=[]
    for v,o in ((vx,ox),(vy,oy)):
        if len(o)==2:
            b=P.bright_beta(ctx,v,o[0],o[1],L)
            rots.append((v,b))
    fl=dict(zip([v for v,o in ((vx,ox),(vy,oy)) if len(o)==2], flags))
    N=n+nanc; idx=np.arange(2**N)
    Vp=P.simulate(st,N,pre)
    vs=P.core_variants(ctx,qy)
    found=0
    for vi,core in enumerate(vs):
        V0=P._continue(Vp.copy(),idx,core)
        for (v,b) in rots:
            if abs(b)<1e-9: continue
            f=fl[v]
            for tw in (vx,vy):
              for k in range(1,12):
                a=k*math.pi/6
                V=P._continue(V0.copy(),idx,_C2(f,L,tw,a))
                r=P.pivot_D(V,h,L)
                if r is not None:
                    found+=1; print('ok',vi,tw,k,flush=True)
    return found
t=T.get('spinnet-hop')
for c in t.cases('full'):
  if c.key not in sys.argv[1:]: continue
  ctx=c.context(0.37)
  t0=time.time(); print(c.key,run(ctx),'%.1f'%(time.time()-t0),flush=True)
