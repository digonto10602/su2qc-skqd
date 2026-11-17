import sys, json, time
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
from fenc import skqd_run as R, ks
g2=float(sys.argv[1]); tb=int(sys.argv[2]); sec=np.asarray(ks.model(4).basis.sector(tb))
t=time.time(); s=R.solve(4,g2,tb,sec,route="sparse"); ts=time.time()-t
t=time.time(); d=R.solve(4,g2,tb,sec,route="dense"); td=time.time()-t
print(json.dumps(dict(g2=g2,twoB=tb,size=len(sec),dER=abs(s["ER"]-d["ER"]),drH=abs(s["rH"]-d["rH"]),rH_s=s["rH"],rH_d=d["rH"],ER_minus_E0_s=s["ER"]-s["E0"],ER_minus_E0_d=d["ER"]-d["E0"],t_sparse=ts,t_dense=td,E1=s["E1"],kt_s=s["kato_temple"],kt_d=d["kato_temple"],routes=(s["route"],d["route"]))))
