import sys, time, importlib.util, cProfile, pstats
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', 'cand.py'); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
c=[c for c in t.cases("full") if c.key=='2x4-hop3'][0]; ctx=c.context(0.37)
fr=cand.FRAMES[7]
cProfile.run("for z in (0,1):\n  for g in range(2): cand._analyse(ctx,fr,(1,1,1),z,g)", 'p2.out')
pstats.Stats('p2.out').sort_stats('tottime').print_stats(8)
