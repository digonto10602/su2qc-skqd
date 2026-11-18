import sys, time, importlib.util
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location("p",sys.argv[1]); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
t=tasks.get("spinnet-hop")
mode=sys.argv[2]; keys=sys.argv[3:]
tot=0
for c in t.cases(mode):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37); t0=time.time()
    sc, ops, nanc, terms, imag = p.plan(ctx)
    tot+=sc[0]
    print(c.key, sc, "%.1fs"%(time.time()-t0), flush=True)
print("total", tot)
