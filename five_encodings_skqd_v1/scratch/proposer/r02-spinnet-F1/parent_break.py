import importlib.util, sys, time
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location("p","compress/programs/spinnet-hop/F1/001-vertex-frame.py")
p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
t=tasks.get("spinnet-hop")
for c in t.cases("full"):
    ctx=c.context(0.37)
    t0=time.time()
    score, pre, fops, terms, imag, nanc = p.plan(ctx)
    print(c.key, score, "pre",p.cx_cost(pre),"frame",p.cx_cost(fops),"walk",p.pp_cx(terms),"terms",len(terms), "nanc",nanc, "%.1fs"%(time.time()-t0))
