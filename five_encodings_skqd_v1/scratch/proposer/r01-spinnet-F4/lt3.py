import sys, time, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
fi=int(sys.argv[2]); keys=sys.argv[3:]
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37)
    fr=cand.FRAMES[fi]; nt=sum(1 for g in fr if g.startswith('ccx'))
    t0=time.time(); out=[]
    for toff in [(1,)*nt]:
      for z in (False,True):
        p=cand._analyse(ctx,fr,toff,z)
        if p: out.append((p.cx,p.rot,z, 2*cand._cx_cost(p.F), cand._cx_cost(p.R)))
    print(c.key, out, '%.1f'%(time.time()-t0), flush=True)
