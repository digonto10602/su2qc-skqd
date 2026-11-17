"""Item 3: skqd_run.solve dense vs sparse route time vs |B| at 2x4 (random subsets of the sector, and real sampled subspaces).
usage: scaling.py WT G2 TWOB OUT.json [dense_max_size]"""
import json, sys, time, subprocess, resource, os
WT, g2, twoB, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
dense_max = int(sys.argv[5]) if len(sys.argv) > 5 else 12843
sys.path.insert(0, WT + "/src")
import numpy as np
import fenc
from fenc import ks, skqd_run as sr
import skqd.skqd as sk
m = 0.75 if g2 == 4 else 0.375
M = ks.model(4)
sector = np.nonzero(M.basis.twoB == twoB)[0]
sr._H(4, g2, m); ks._reference(4, g2, twoB, m)      # warm caches: the cost of the solve itself is what is timed
parts = {}
def wrap(mod, name, key):
    f = getattr(mod, name)
    def g(*a, **kw):
        t0 = time.perf_counter(); r = f(*a, **kw); parts[key] = parts.get(key, 0.0) + time.perf_counter() - t0; return r
    setattr(mod, name, g)
wrap(sr, "_lowest_two", "eig"); wrap(sr, "_lowest_two_sparse", "eig"); wrap(sk, "support_metrics", "support_metrics")
doc = {"g2": g2, "m": m, "twoB": twoB, "sector_dim": int(len(sector)), "DENSE_MAX": sr.DENSE_MAX, "SPARSE_TOL": sr.SPARSE_TOL,
       "commit": subprocess.run(["git", "-C", WT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
       "seed_subsets": 20261116, "rows": []}
def one(idx, kind, label):
    row = {"kind": kind, "label": label, "n": int(len(idx))}
    for route in ("sparse", "dense"):
        if route == "dense" and len(idx) > dense_max:
            continue
        parts.clear(); t0 = time.perf_counter()
        r = sr.solve(4, g2, twoB, idx, m=m, route=route); dt = time.perf_counter() - t0
        row[route] = {"t": dt, "t_eig": parts.get("eig", 0.0), "t_other": dt - parts.get("eig", 0.0), "route_used": r["route"],
                      "ER": r["ER"], "rH": r["rH"], "peak_rss_gib_so_far": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576}
    if "dense" in row:
        row["dER"] = abs(row["dense"]["ER"] - row["sparse"]["ER"]); row["drH"] = abs(row["dense"]["rH"] - row["sparse"]["rH"])
    doc["rows"].append(row)
    print(json.dumps({k: (v if not isinstance(v, dict) else {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()}) for k, v in row.items()}), flush=True)
    json.dump(doc, open(out, "w"), indent=1)
rng = np.random.default_rng(20261116)
import os
sizes = [int(x) for x in os.environ.get('SIZES', '500,1000,2000,3000,4000,5000,6000,8000,10000,99999').split(',')]
for n in sizes:
    n = min(n, len(sector))
    idx = np.sort(rng.choice(sector, size=n, replace=False)) if n < len(sector) else sector
    one(idx, "random", f"random subset n={n}")
