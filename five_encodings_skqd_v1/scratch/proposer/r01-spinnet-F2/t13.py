import sys,time
sys.path.insert(0,'.')
from common import *
import draft as P
def run(key,allflags,vlist=None):
    c=[c for c in TASK.cases('full') if c.key==key][0]
    ctx=c.context(0.37); t0=time.time()
    n=ctx.n_data; L=ctx.roles['link']; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
    pre,nanc,qx,qy,flags=P.prefix(ctx,allflags); N=n+nanc
    Vp=P.simulate(st,N,pre); idx=np.arange(2**N)
    res=[]
    cv=P.core_variants(ctx,qy)
    for vi in (vlist if vlist is not None else range(len(cv))):
        core=cv[vi]
        V=P._continue(Vp.copy(),idx,core)
        r=P.pivot_D(V,h,L)
        if r is None: continue
        typ,D=r; others=[w for w in range(N) if w!=L]
        Dr={sum(((k>>w)&1)<<i for i,w in enumerate(others)):v for k,v in D.items()}
        (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
        extras,sup2=P.basis_opt(sup,N-1)
        wc2,order2=P.walk(list(sup2))
        W=pre+core+[('cx',others[a],others[b]) for a,b in extras]
        ops=P.peephole(W+P.rotation_ops(L,typ,sup2,order2,others,0.37)+P.inverse(W))
        res.append((P.cx_cost(ops),len(sup2),vi,2*P.cx_cost(pre+core)+wc,len(extras)))
    res.sort()
    print(key,'allflags',allflags,'nvalid',len(res),res[:3],'%.1fs'%(time.time()-t0),flush=True)
for key in sys.argv[1:]:
    VL=[15,155,255,395,97,99,198,337,339,436,438]; run(key,False,VL); run(key,True,VL)
