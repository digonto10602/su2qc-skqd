"""Prototype (plan 003 M5): the SKQD grid through the overlay implementation scratch/planner/fenc_proto3 (FENC_SRC set HERE).
Usage: proto_m5_grid.py Lx g2 [shots,comma,list] [n_seeds] [encodings,comma]   -> proto_m5_grid_2x<Lx>_g<g2>.json"""
import json, os, sys, time, pathlib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "fenc_proto3"))
import numpy as np
import fenc
from fenc import skqd_run

Lx = int(sys.argv[1]); g2 = float(sys.argv[2])
SHOTS = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "10,30,100,300,1000,3000,10000").split(",")]
NS = int(sys.argv[4]) if len(sys.argv) > 4 else 5
ENCS = (sys.argv[5] if len(sys.argv) > 5 else "twelve,spinnet,lsh").split(",")
SEEDS = [20261116 + i for i in range(NS)]
out = {"Lx": Lx, "g2": g2, "shots": SHOTS, "seeds": SEEDS, "rows": {}}
for twoB in (0, 2):
    for shots in SHOTS:
        line = []
        for name in ENCS:
            t0 = time.time()
            rs = [skqd_run.run_cell(name, Lx, g2, twoB, shots, seed) for seed in SEEDS]
            sec = time.time() - t0
            err = np.array([r["error"] for r in rs]); size = np.array([r["size"] for r in rs]); rec = np.array([r["recall"] for r in rs])
            row = dict(err=err.tolist(), size=size.tolist(), recall=rec.tolist(), rH=[r["rH"] for r in rs],
                       wein_ok=[r["weinstein_contains_E0"] for r in rs], var_ok=[r["variational_ok"] for r in rs],
                       gap_ok=[r["gap_assumption_holds"] for r in rs], rejected=[sum(r["rejected"].values()) for r in rs],
                       sha=[r["indices_sha256"][:12] for r in rs], dim=rs[0]["dim"], n_circuits=rs[0]["n_circuits"], seconds=sec)
            out["rows"][f"2B={twoB}|S={shots}|{name}"] = row
            line.append(f"{name}: err {err.mean():.2e} [{err.min():.1e},{err.max():.1e}] |B| {size.mean():.0f} rec {rec.mean():.3f} ({sec:.0f}s)")
        print(f"2x{Lx} g2={g2} 2B={twoB} S={shots:6d}: " + " | ".join(line), flush=True)
json.dump(out, open(HERE / f"proto_m5_grid_2x{Lx}_g{g2:g}.json", "w"), indent=1)
