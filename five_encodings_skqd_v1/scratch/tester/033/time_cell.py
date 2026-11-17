import sys, time, resource, json
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc import skqd_run as R
name,Lx,g2,tb,shots,seed=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6])
t=time.time(); o=R.run_cell(name,Lx,g2,tb,shots,seed); dt=time.time()-t
print(json.dumps(dict(name=name,Lx=Lx,g2=g2,twoB=tb,shots=shots,seed=seed,wall_s=round(dt,2),peak_GiB=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1048576,2),size=o["size"],route=o["route"],strings=o["strings"],error=o["error"],rH=o["rH"],recall=o["recall"],variational=o["variational_ok"],rejected=sum(o["rejected"].values()))))
