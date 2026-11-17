#!/usr/bin/env python
"""Step 1.4: KS reference numbers of the 12 cells (Lx 2,3,4 x 2B 0,2 x the two parameter points) through the package.

Writes results/models/ks_references.json.  Every number is computed here (skqd.exact via fenc.ks); the stored values of
../data/references.json are read only for the difference column, never copied into the cells.

Run (study folder):  python scripts/m1_references.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))

import fenc  # noqa: E402,F401  (puts the package and the vendored sources on sys.path)
from fenc import ks  # noqa: E402
from fenc.params import LATTICES, POINTS, SECTORS, TOL_EXACT  # noqa: E402
from fenc.paths import DATA  # noqa: E402
from fenc.provenance import provenance  # noqa: E402

OUT = STUDY / "results" / "models" / "ks_references.json"
STORED_KEYS = ("energies", "emax", "W", "dt")


def main() -> int:
    t0 = time.time()
    with open(DATA / "references.json") as fh:
        stored = json.load(fh)["references"]
    cells = {}
    max_diff_energies = 0.0
    n_stored = 0
    for Lx in LATTICES:
        for g2, m in POINTS.items():
            for twoB in SECTORS:
                tc = time.time()
                r = ks.reference(Lx, g2, twoB)
                key = f"2x{Lx}|g2={g2}|2B={twoB}"
                cell = {"lattice": f"2x{Lx}", "Lx": Lx, "g2": g2, "m": m, "twoB": twoB, "dim": r["dim"],
                        "energies": r["energies"], "E0": r["E0"], "emax": r["emax"], "W": r["W"], "dt": r["dt"],
                        "wall_s": round(time.time() - tc, 3)}
                if key in stored:
                    s = stored[key]
                    d = {
                        "stored_key": key,
                        "stored_m": s["m"], "diff_m": abs(s["m"] - m),
                        "stored_dim": s["dim"], "dim_equal": s["dim"] == r["dim"],
                        "diff_energies": [abs(a - b) for a, b in zip(r["energies"], s["energies"][:6])],
                        "diff_E0": abs(r["E0"] - s["energies"][0]),
                        "diff_emax": abs(r["emax"] - s["emax"]),
                        "diff_W": abs(r["W"] - s["W"]),
                        "diff_dt": abs(r["dt"] - s["dt"]),
                    }
                    d["max_diff_energies"] = max(d["diff_energies"])
                    max_diff_energies = max(max_diff_energies, d["max_diff_energies"])
                    n_stored += 1
                    cell["vs_stored"] = d
                else:
                    cell["vs_stored"] = None
                cells[key] = cell
                print(f"{key}: dim {r['dim']}  E0 {r['E0']:.12f}  W {r['W']:.9f}  "
                      f"diff {'-' if cell['vs_stored'] is None else format(cell['vs_stored']['max_diff_energies'], '.2e')}  "
                      f"{cell['wall_s']} s", flush=True)
    summary = {
        "n_cells": len(cells), "n_cells_with_stored_value": n_stored,
        "max_abs_diff_energies": max_diff_energies,
        "max_abs_diff_W": max(c["vs_stored"]["diff_W"] for c in cells.values() if c["vs_stored"]),
        "max_abs_diff_dt": max(c["vs_stored"]["diff_dt"] for c in cells.values() if c["vs_stored"]),
        "tolerance_energies": TOL_EXACT,
        "all_dims_equal": all(c["vs_stored"]["dim_equal"] for c in cells.values() if c["vs_stored"]),
        "status": "PASS" if (n_stored == 8 and max_diff_energies <= TOL_EXACT) else "FAIL",
    }
    out = {
        "provenance": provenance(command="python scripts/m1_references.py",
                                 parameters={"lattices": list(LATTICES), "points": {str(k): v for k, v in POINTS.items()},
                                             "sectors": list(SECTORS)}),
        "summary": summary,
        "cells": cells,
        "wall_s_total": round(time.time() - t0, 2),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"wrote {OUT}: {summary}")
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
