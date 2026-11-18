import sys, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
c=[c for c in t.cases("full") if c.key=='2x2-hop2'][0]; ctx=c.context(0.37)
for f in ['cand_v1.py','cand.py']:
    spec=importlib.util.spec_from_file_location('m'+f[:-3], f); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m._DBG.clear()
    p=m._analyse(ctx, m.FRAMES[8], (1,1,1), False)
    print(f, p.cx, p.rot)
    for d in m._DBG: print('  piv',d[0],'rest',d[1],'terms',[(sorted(S),round(x,4)) for S,x in d[3]])
