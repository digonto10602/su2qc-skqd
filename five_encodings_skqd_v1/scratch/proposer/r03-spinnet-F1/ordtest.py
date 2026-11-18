import sys, time, itertools
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
import importlib.util
spec=importlib.util.spec_from_file_location("p",'scratch/proposer/r03-spinnet-F1/prog3.py'); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
def order(ctx):
    dims=p.space(ctx)
    L, vx, vy, xo, yo, btw = p.analyse(ctx)
    pref=dict(nL=[0,1],nM=[0,1],kc=[1,0],sw=[0,1],pf=[1,0],oq=[1,2,0])
    for k,v in pref.items(): dims[k]=v
    dims['rres']=[tuple([None]*len(dims['rres'][0]))]
    dims['cz']=[c for c in dims['cz'] if c is not None]+[None]
    keys=['fl','flips','rres','ryp','pf','nL','nM','sw','kc','vo','t','oq','mt','cz','zs']
    for combo in itertools.product(*[dims[k] for k in keys]):
        yield dict(zip(keys,combo))
for c in t.cases("full"):
    if len(sys.argv)>1 and c.key not in sys.argv[1:]: continue
    ctx=c.context(0.37); st=[int(s) for s in ctx.states]; hz=p.hnz(np.asarray(ctx.h)) if False else p.hnz(p.np.asarray(ctx.h)); L=ctx.roles['link']
    t0=time.time(); first=None; nv=0; best=None
    for i,opt in enumerate(order(ctx)):
        if i>=600: break
        ops,nanc=p.gen_ops(ctx,opt)
        if p.pivot_fixed(p.run(p.start(st),ops),L,ctx.n_data+nanc,hz,len(st)) is not None:
            nv+=1; first=first if first is not None else i
            fc=p.cx_cost(ops); best=fc if best is None else min(best,fc)
    print(c.key,"first",first,"nvalid600",nv,"minfcx",best,"%.1fs"%(time.time()-t0),flush=True)
