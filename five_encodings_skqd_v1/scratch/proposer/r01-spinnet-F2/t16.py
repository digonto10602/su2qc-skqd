import sys,time,itertools
sys.path.insert(0,'.')
from common import *
import prog_opt as P
for c in TASK.cases('full'):
    if c.key not in sys.argv[1:]: continue
    ctx=c.context(0.37)
    n=ctx.n_data; L=ctx.roles['link']; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
    Lr,vx,vy,ox,oy=P.roles(ctx)
    out=[]
    for opt in itertools.product((0,1),(0,1),(0,1),(0,1)):
        if len(ox)<2 and opt[0]: continue
        if len(oy)<2 and opt[1]: continue
        pre,nanc,qx,qy,flags=P.prefix(ctx,True,opt); N=n+nanc
        idx=np.arange(2**N); Vp=P.simulate(st,N,pre); allv=P.core_variants(ctx,qy)
        pref=P.VARIANTS_3 if (len(ox)==2 or len(oy)==2) else P.VARIANTS_2
        best=None
        for vi in pref:
            V=P._continue(Vp.copy(),idx,allv[vi]); r=P.pivot_D(V,h,L)
            if r is None: continue
            typ,D=r; others=[w for w in range(N) if w!=L]
            Dr={sum(((k>>w)&1)<<i for i,w in enumerate(others)):v for k,v in D.items()}
            (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
            extras,sup2=P.basis_opt(sup,N-1); wc2,order2=P.walk(list(sup2))
            W=pre+allv[vi]+[('cx',others[a],others[b]) for a,b in extras]
            ops=P.peephole(W+P.rotation_ops(L,typ,sup2,order2,others,0.37)+P.inverse(W))
            sc=(P.cx_cost(ops),len(sup2),vi)
            if best is None or sc<best: best=sc
        out.append((best,opt))
    print(c.key,sorted([o for o in out if o[0]],key=lambda x:x[0])[:4],flush=True)
