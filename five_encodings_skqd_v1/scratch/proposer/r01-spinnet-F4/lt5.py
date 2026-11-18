import sys, time, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
key=sys.argv[2]; fr=tuple(sys.argv[3].split(',')); toff=tuple(int(x) for x in sys.argv[4]); z=sys.argv[5]=='1'
c=[c for c in t.cases("full") if c.key==key][0]; ctx=c.context(0.37)
print(ctx.roles)
p=cand._analyse(ctx,fr,toff,z)
print('total',p.cx,'F',cand._cx_cost(p.F),'R',cand._cx_cost(p.R))
for o in p.R: print('  ',o)
