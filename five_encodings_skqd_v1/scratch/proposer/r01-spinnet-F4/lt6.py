import sys, time, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
for key in sys.argv[2:]:
    c=[c for c in t.cases("full") if c.key==key][0]; ctx=c.context(0.37)
    ps=cand._plans(ctx); ps.sort(key=lambda p:(p.cx,p.rot)); p=ps[0]
    print(key, ctx.roles)
    print(' best',p.cx,p.rot,p.desc,'Fcx',cand._cx_cost(p.F),'Rcx',cand._cx_cost(p.R))
    pre=[o for o in p.F]
    print(' F:',[o for o in p.F if o[0] not in ('ry','rz')])
    print(' R:',[o for o in p.R if o[0]=='cx'], 'nrot', sum(1 for o in p.R if o[0]=='rz'))
