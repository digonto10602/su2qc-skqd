import sys, time, importlib.util
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location("p",sys.argv[1]); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
t=tasks.get("spinnet-hop")
keys=sys.argv[2:]
T=0; C=0
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37); t0=time.time()
    d=p.plan(ctx)
    ops=p.assemble(ctx,d,0.37)
    cx=p.cx_cost(ops)
    dt=time.time()-t0; T+=dt; C+=cx
    print(c.key, cx, "%.1fs"%dt, flush=True)
print("total %.1fs"%T, "cx", C)
