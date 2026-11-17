import time, pathlib
from fenc.compress import evaluate as E, tasks as T
src = pathlib.Path('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/043/progs/seed.py').read_bytes()
for task in ('twelve-hop','spinnet-hop'):
    for mode in ('trial','full'):
        t = T.get(task); cases = t.cases(mode); th = t.thetas[:2] if mode=='trial' else t.thetas
        jobs=[(c.key,x) for c in cases for x in th]
        t0=time.time(); built,fail=E._build_in_subprocess(src,task,mode,jobs,120.0); dt=time.time()-t0
        print(task,mode,'jobs',len(jobs),'built',len(built),'failure',fail,'worker wall %.1f s'%dt, flush=True)
