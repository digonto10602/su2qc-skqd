import sys, time, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
keys=sys.argv[2:]
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37)
    t0=time.time()
    ps=cand._plans(ctx)
    ps.sort(key=lambda p:(p.cx,p.rot))
    print(c.key, 'nplans',len(ps), 'best', (ps[0].cx, ps[0].rot, ps[0].desc) if ps else None, 'time %.1f'%(time.time()-t0), flush=True)
