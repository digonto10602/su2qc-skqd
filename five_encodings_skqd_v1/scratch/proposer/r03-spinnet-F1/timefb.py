import sys, time, importlib.util
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location("p",sys.argv[1]); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
t=tasks.get("spinnet-hop")
keys=sys.argv[2:]
T=0
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37); t0=time.time()
    b=p.build(ctx)
    dt=time.time()-t0; T+=dt
    print(c.key, "%.1fs"%dt, flush=True)
print("total %.1fs"%T)
