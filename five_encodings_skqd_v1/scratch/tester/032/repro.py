import sys, json, hashlib
import numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import skqd_run, ks
out = {}
for Lx, n in ((3, 300), (4, 1500)):
    M = ks.model(Lx)
    for twoB in (0, 2):
        idx = np.asarray(M.basis.sector(twoB)); rng = np.random.default_rng(5 + Lx + twoB)
        B = rng.choice(idx, n, replace=False)
        o = skqd_run.solve(Lx, 4.0, twoB, B)
        out[f"{Lx}|{twoB}"] = hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()[:16]
print(json.dumps(out))
