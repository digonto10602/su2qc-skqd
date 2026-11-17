import sys, json, time
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
from fenc import skqd_run as R, ks
g2=float(sys.argv[1]); tb=int(sys.argv[2]); Lx=4
out=[]
M=ks.model(Lx); sec=np.asarray(M.basis.sector(tb)); ref=ks.reference(Lx,g2,tb)
refs=ks.coarse_states.__globals__['references'](M.basis,tb)
om=np.abs(ks._reference(Lx,g2,tb,ks._mass(g2,None)).ground)**2
def cmp(kind,idx):
    t=time.time(); d=R.solve(Lx,g2,tb,idx,route="dense"); td=time.time()-t
    t=time.time(); s=R.solve(Lx,g2,tb,idx,route="sparse"); ts=time.time()-t
    r=dict(g2=g2,twoB=tb,kind=kind,size=int(len(np.unique(idx))),dER=abs(d["ER"]-s["ER"]),drH=abs(d["rH"]-s["rH"]),rH_dense=d["rH"],rH_sparse=s["rH"],
           dERrel=abs(d["ER"]-s["ER"])/abs(d["ER"]),drel_rH=abs(d["rH"]-s["rH"])/max(d["rH"],1e-300),dKT=None if d["kato_temple"] is None or s["kato_temple"] is None else abs(d["kato_temple"][0]-s["kato_temple"][0]),
           same_route=(d["route"],s["route"]),t_dense=td,t_sparse=ts,ER=s["ER"],error=s["error"],variational=s["variational_ok"])
    print(json.dumps(r),flush=True); out.append(r)
rng=np.random.default_rng(777+tb+int(g2))
for n in (4100,5500,6900):
    r=rng.choice(sec,size=n-len(refs),replace=False); idx=np.unique(np.concatenate([r,refs]))
    cmp(f"random+refs",idx)
    o=np.argsort(-om)[:n]; idx=np.unique(np.concatenate([sec[o],refs])); cmp("topOmega+refs",idx)
if len(sys.argv)>3:
    cmp("whole-sector",sec)
json.dump(out,open(f'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/033/svd_{g2}_{tb}.json','w'),indent=1)
