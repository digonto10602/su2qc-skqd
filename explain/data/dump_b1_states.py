"""Write the full lowest two B = 1 eigenvectors of a 2xLx ladder (default 2x3) to JSON and CSV.

H = skqd.exact.Model(Lx).terms.H(g2, m) restricted to basis.sector(2) (2B = 2, i.e. B = 1); dense numpy.linalg.eigh.
Phase convention: each eigenvector is multiplied by a unit complex number so that its largest-magnitude amplitude
is real and positive.  Labels are the package's (2j per link, n per site, iota per site) basis labels.

Usage:  PYTHONDONTWRITEBYTECODE=1 taskset -c 9-11,13 python explain/data/dump_b1_states.py [--Lx 3] [--g2 4.0] [--m 0.75]
Writes: explain/data/b1_states_2x{Lx}_g2={g2}.json and .csv  (add-only).
"""
import argparse
import csv
import datetime as _dt
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from skqd.exact import Model  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--Lx", type=int, default=3)
ap.add_argument("--g2", type=float, default=4.0)
ap.add_argument("--m", type=float, default=0.75)
a = ap.parse_args()

M = Model(a.Lx)
idx = M.basis.sector(2)
H = M.terms.H(a.g2, a.m)[idx][:, idx].toarray()
w, v = np.linalg.eigh(H)
labels = [M.basis.labels[i] for i in idx]
lat = M.lat
states = []
for k in (0, 1):
    x = v[:, k].copy()
    i0 = int(np.argmax(np.abs(x)))
    x *= np.conj(x[i0]) / abs(x[i0])
    order = np.argsort(-np.abs(x), kind="stable")
    comps = [{"rank": r + 1, "basis_index": int(idx[i]), "two_j": list(labels[i][0]), "n": list(labels[i][1]),
              "iota": list(labels[i][2]), "re": float(x[i].real), "im": float(x[i].imag), "weight": float(abs(x[i]) ** 2)}
             for r, i in enumerate(order)]
    states.append({"level": k, "E": float(w[k]), "residual": float(np.linalg.norm(H @ v[:, k] - w[k] * v[:, k])),
                   "norm": float(np.linalg.norm(x)), "n_nonzero_1e-12": int((np.abs(x) > 1e-12).sum()),
                   "components": comps})
commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
doc = {"ladder": f"2x{a.Lx}", "sector": "2B = 2 (B = 1)", "g2": a.g2, "m": a.m, "dim": int(len(idx)),
       "sites": {s: list(lat.coords(s)) if callable(getattr(lat, "coords", None)) else s for s in range(lat.n_sites)},
       "n_vac": [lat.n_vac(s) for s in range(lat.n_sites)], "links": [list(l) for l in lat.links],
       "phase_convention": "largest-magnitude amplitude real and positive",
       "git_commit": commit, "utc": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
       "states": states}
base = os.path.join(HERE, f"b1_states_2x{a.Lx}_g2={a.g2}")
json.dump(doc, open(base + ".json", "w"), indent=1)
with open(base + ".csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["level", "E", "rank", "basis_index", "two_j", "n", "iota", "re", "im", "weight"])
    for s in states:
        for c in s["components"]:
            wr.writerow([s["level"], f"{s['E']:.12f}", c["rank"], c["basis_index"], " ".join(map(str, c["two_j"])),
                         " ".join(map(str, c["n"])), " ".join(map(str, c["iota"])), f"{c['re']:.12f}", f"{c['im']:.12f}",
                         f"{c['weight']:.3e}"])
for s in states:
    cw = np.cumsum([c["weight"] for c in s["components"]])
    print(f"E{s['level']} = {s['E']:.12f}  residual {s['residual']:.1e}  nonzero {s['n_nonzero_1e-12']}/{len(idx)}  "
          f"states for 99%: {int(np.searchsorted(cw, 0.99)) + 1}")
    for c in s["components"][:16]:
        amp = complex(c["re"], c["im"])
        print(f"  {c['rank']:>3}  {amp.real:+.6f}{amp.imag:+.6f}i  2j={tuple(c['two_j'])}  n={tuple(c['n'])}  iota={tuple(c['iota'])}")
print("wrote", base + ".json", base + ".csv")
