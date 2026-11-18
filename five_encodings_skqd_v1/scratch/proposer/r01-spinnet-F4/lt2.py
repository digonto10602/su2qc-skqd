import sys, time, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
key=sys.argv[2]; fi=int(sys.argv[3])
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
import cProfile, pstats
fr=cand.FRAMES[fi]; nt=sum(1 for g in fr if g.startswith('ccx'))
t0=time.time()
for toff in [(1,)*nt,(0,)*nt]:
  for z in (False,True):
    p=cand._analyse(ctx,fr,toff,z)
    print(toff,z,None if p is None else (p.cx,p.rot), '%.2f'%(time.time()-t0), flush=True)
p=cand._analyse(ctx,fr,(1,)*nt,False)
print('F',cand._cx_cost(p.F), [o for o in p.F])
print('R',cand._cx_cost(p.R))
for o in p.R: print('  ',o)
