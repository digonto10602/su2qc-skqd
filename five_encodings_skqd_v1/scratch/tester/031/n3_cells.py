import sys, json, struct, time, resource
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc
from fenc import ks
out = {}
t0=time.time()
for Lx in (2,3,4):
    for g2 in (4.0, 2.0):
        for twoB in (0,2):
            r = ks.reference(Lx, g2, twoB)
            out[f"{Lx}|{g2}|{twoB}"] = {k: struct.pack(">d", r[k]).hex() for k in ("E0","emax","dt")} | {"route": ks.reference_route(Lx,twoB), "dim": r.get("dim")}
out["_wall"]=time.time()-t0
out["_maxrss_GiB"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20
print(json.dumps(out))
