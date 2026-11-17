import sys, json
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
from fenc import skqd_run as R
from fenc.params import SEEDS, POINTS, SECTORS
bad=[]; n=0; nrec=0
for Lx,shots_list in ((2,(10,100,1000,10000)),(3,(10,100,1000))):
  for g2,m in POINTS.items():
    for tb in SECTORS:
      for shots in shots_list:
        for seed in SEEDS[:3]:
          recs={nm:R.run_cell(nm,Lx,g2,tb,shots,seed) for nm in ("twelve","spinnet","lsh")}
          for r in recs.values():
              json.dumps(r); nrec+=1
              if not r["variational_ok"] or sum(r["rejected"].values())!=0 or r["accepted"]!=r["shots_total"] or "indices" in r: bad.append(("hygiene",Lx,g2,tb,shots,seed,r["name"]))
              if r["ER"]<r["E0"]-1e-10: bad.append(("ER<E0",Lx,g2,tb,shots,seed,r["name"]))
          n+=1
          if recs["spinnet"]["indices_sha256"]!=recs["lsh"]["indices_sha256"]: bad.append(("spin!=lsh",Lx,g2,tb,shots,seed))
          if Lx==2 and not (recs["twelve"]["indices_sha256"]==recs["spinnet"]["indices_sha256"]==recs["lsh"]["indices_sha256"]): bad.append(("2x2 differ",g2,tb,shots,seed))
print("groups",n,"records",nrec,"bad",bad)
json.dump(dict(groups=n,records=nrec,bad=bad),open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/033/coincide.json','w'))
