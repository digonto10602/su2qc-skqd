import sys, time, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
keys=sys.argv[2:]
tot=[0,0]
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37)
    t0=time.time()
    ps=cand._plans(ctx); ps.sort(key=lambda p:(p.cx,p.rot))
    p=ps[0]; tot[0]+=p.cx; tot[1]+=p.rot
    print(c.key, len(ps), p.cx, p.rot, p.desc, '%.1f'%(time.time()-t0), flush=True)
print('TOTAL',tot)
