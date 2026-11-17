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
from fenc.params import LATTICES, POINTS, SECTORS, TOL_DT, TOL_EXACT, TOL_W  # noqa: E402
from fenc.paths import DATA  # noqa: E402
from fenc.provenance import provenance  # noqa: E402
from fenc.util import strict_abs_diffs  # noqa: E402

OUT = STUDY / "results" / "models" / "ks_references.json"
STORED_KEYS = ("energies", "emax", "W", "dt")

N_STORED_EXPECTED = 8      # structural: the stored cells at (g2 = 4, all lattices and sectors) and (g2 = 2, 2x3)


def summarise(cells: dict, provenance_errors) -> dict:
    """Aggregate differences and the PASS decision: 8 stored cells; dims equal; max |dE| <= TOL_EXACT (T1);
    max |dW| <= TOL_W and max |ddt| <= TOL_DT (T2); the mass of every stored cell equal to ours; no provenance error."""
    st = [c["vs_stored"] for c in cells.values() if c["vs_stored"]]
    mx = lambda k: max(d[k] for d in st) if st else float("inf")
    summary = {
        "n_cells": len(cells), "n_cells_with_stored_value": len(st),
        "max_abs_diff_energies": mx("max_diff_energies"),
        "max_abs_diff_W": mx("diff_W"), "max_abs_diff_dt": mx("diff_dt"), "max_abs_diff_m": mx("diff_m"),
        "tolerance_energies": TOL_EXACT, "tolerance_W": TOL_W, "tolerance_dt": TOL_DT,
        "all_dims_equal": bool(st) and all(d["dim_equal"] for d in st),
        "provenance_errors": list(provenance_errors),
    }
    checks = {
        "n_stored": len(st) == N_STORED_EXPECTED,
        "dims": summary["all_dims_equal"],
        "energies": summary["max_abs_diff_energies"] <= TOL_EXACT,
        "W": summary["max_abs_diff_W"] <= TOL_W,
        "dt": summary["max_abs_diff_dt"] <= TOL_DT,
        "mass": summary["max_abs_diff_m"] <= 1e-15,
        "provenance": not summary["provenance_errors"],
    }
    summary["checks"] = checks
    summary["status"] = "PASS" if all(checks.values()) else "FAIL"
    return summary


def main() -> int:
    t0 = time.time()
    # provenance is captured once, at the start, before the output file is written
    prov = provenance(command="python scripts/m1_references.py",
                      parameters={"lattices": list(LATTICES), "points": {str(k): v for k, v in POINTS.items()},
                                  "sectors": list(SECTORS)},
                      files=[pathlib.Path(__file__)])
    with open(DATA / "references.json") as fh:
        stored = json.load(fh)["references"]
    cells = {}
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
                        "diff_energies": strict_abs_diffs(r["energies"], s["energies"][:6]),
                        "diff_E0": abs(r["E0"] - s["energies"][0]),
                        "diff_emax": abs(r["emax"] - s["emax"]),
                        "diff_W": abs(r["W"] - s["W"]),
                        "diff_dt": abs(r["dt"] - s["dt"]),
                    }
                    d["max_diff_energies"] = max(d["diff_energies"])
                    cell["vs_stored"] = d
                else:
                    cell["vs_stored"] = None
                cells[key] = cell
                print(f"{key}: dim {r['dim']}  E0 {r['E0']:.12f}  W {r['W']:.9f}  "
                      f"diff {'-' if cell['vs_stored'] is None else format(cell['vs_stored']['max_diff_energies'], '.2e')}  "
                      f"{cell['wall_s']} s", flush=True)
    summary = summarise(cells, prov["provenance_errors"])
    out = {
        "provenance": prov,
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
