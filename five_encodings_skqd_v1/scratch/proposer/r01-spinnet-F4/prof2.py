import sys, time, importlib.util, cProfile, pstats
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
c=[c for c in t.cases("full") if c.key==sys.argv[2]][0]
ctx=c.context(0.37)
t0=time.time()
cProfile.run('ps=cand._plans(ctx)','/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/p2.prof')
print(time.time()-t0, len(ps), len(cand._WF))
pstats.Stats('/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/p2.prof').sort_stats('tottime').print_stats(8)
