import sys,time,json
sys.path.insert(0,'.')
from common import *
import draft as P
out={}
keys=sys.argv[1:] or [c.key for c in TASK.cases('full')]
for c in TASK.cases('full'):
    if c.key not in keys: continue
    ctx=c.context(0.37); t0=time.time()
    n=ctx.n_data; L=ctx.roles['link']; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
    pre,nanc,qx,qy,flags=P.prefix(ctx); N=n+nanc
    Vp=P.simulate(st,N,pre); idx=np.arange(2**N)
    res=[]
    for vi,core in enumerate(P.core_variants(ctx,qy)):
        V=P._continue(Vp.copy(),idx,core)
        r=P.pivot_D(V,h,L)
        if r is None: continue
        typ,D=r; others=[w for w in range(N) if w!=L]
        Dr={sum(((k>>w)&1)<<i for i,w in enumerate(others)):v for k,v in D.items()}
        (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
        fc=P.cx_cost(pre+core)
        res.append((2*fc+wc,nt,vi,fc,wc))
    res.sort()
    out[c.key]=res
    print(c.key,'nvalid',len(res),'best',res[:3],'%.1fs'%(time.time()-t0),flush=True)
json.dump(out,open('survey.json','w'))
