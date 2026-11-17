import json, numpy as np
S="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/"
a=json.load(open(S+"results/models/ks_references.json")); b=json.load(open(S+"scratch/tester/e2e_baseline/out.json"))
mx={}; 
for k in a["cells"]:
    ca,cb=a["cells"][k],b["cells"][k]
    e=max(abs(np.array(ca["energies"])-np.array(cb["energies"])).max(), abs(ca["emax"]-cb["emax"]), abs(ca["W"]-cb["W"]), abs(ca["dt"]-cb["dt"])) if "energies" in ca else None
    mx[k]=e
print(mx); print("max", max(v for v in mx.values() if v is not None))
print(list(a["cells"][next(iter(a["cells"]))].keys()))
print("old prov keys", list(a["provenance"].keys())); print("new keys", list(b["provenance"].keys()))
print(b["provenance"]["git_commit"], b["provenance"]["git_dirty_study"], b["summary"]["status"], b["summary"]["checks"])
