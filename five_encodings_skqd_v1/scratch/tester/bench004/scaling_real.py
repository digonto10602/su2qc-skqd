"""Item 3b: dense vs sparse route of solve on REAL sampled subspaces (run_cell keep=True, seed 20261116) at 2x4.
usage: scaling_real.py WT ENC G2 TWOB OUT.json dense_max"""
import json, sys, time, subprocess
WT, enc, g2, twoB, out, dense_max = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], int(sys.argv[6])
sys.path.insert(0, WT + "/src")
import numpy as np
import fenc
from fenc import ks, skqd_run as sr
m = 0.75 if g2 == 4 else 0.375
sr._H(4, g2, m); ks._reference(4, g2, twoB, m); sr._states(4, g2, twoB, m)
doc = {"enc": enc, "g2": g2, "twoB": twoB, "seed": 20261116, "commit": subprocess.run(["git", "-C", WT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(), "rows": []}
for shots in (300, 1000, 3000, 10000, 30000, 100000):
    r = sr.run_cell(enc, 4, g2, twoB, shots, 20261116, m=m, keep=True)
    idx = r["indices"]; row = {"shots": shots, "n": int(len(idx)), "route_default": r["route"]}
    for route in ("sparse", "dense"):
        if route == "dense" and len(idx) > dense_max:
            continue
        t0 = time.perf_counter(); s = sr.solve(4, g2, twoB, idx, m=m, route=route); dt = time.perf_counter() - t0
        row[route] = {"t": dt, "route_used": s["route"], "ER": s["ER"], "rH": s["rH"]}
    if "dense" in row:
        row["dER"] = abs(row["dense"]["ER"] - row["sparse"]["ER"]); row["drH"] = abs(row["dense"]["rH"] - row["sparse"]["rH"])
    doc["rows"].append(row); print(enc, g2, twoB, json.dumps(row), flush=True)
    json.dump(doc, open(out, "w"), indent=1)
