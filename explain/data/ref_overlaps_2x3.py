"""Ground-state weight |<ref|psi0>|^2 of the 2x3 plan references (dupflux family metadata 'reference' = full-basis
index of skqd.exact.Model(3)), g2 = 4, m = 0.75 (tests_justification_verify.G2/M), exact sparse ground state per sector.
Run from the repo root: python explain/data/ref_overlaps_2x3.py   (writes explain/data/ref_overlaps_2x3.json)
"""
import json, os, subprocess, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "explain", "data"))
import tests_justification_verify as T  # noqa: E402
from skqd.exact import Model  # noqa: E402
REFS = {0: [25, 795, 525, 333, 169, 117, 86, 70], 2: [57, 29, 27]}  # from families.get_family('compressed_circuit_llm_2x3_classA')
Mo = Model(3); lat, basis, terms = Mo.lat, Mo.basis, Mo.terms
H = terms.H(T.G2, T.M); nvac = [lat.n_vac(s) for s in range(lat.n_sites)]
out = {"g2": T.G2, "m": T.M, "full_dim": basis.dim, "sectors": {},
       "git_commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()}
for twoB, refs in REFS.items():
    idx = basis.sector(twoB); Hs = H[idx][:, idx].tocsr(); w, v = T.eig(Hs); p = np.abs(v[:, 0]) ** 2
    pos = {int(i): k for k, i in enumerate(idx)}; rank = {int(i): r + 1 for r, i in enumerate(np.argsort(-p))}
    rows = []
    for r in refs:
        lab = basis.labels[r]; q = pos[r]
        rows.append({"reference": r, "n": list(map(int, lab[1])), "dn_vs_vacuum": [int(a - b) for a, b in zip(lab[1], nvac)],
                     "J": list(map(int, lab[0])), "weight": float(p[q]), "rank_in_ground_state": rank[q]})
        print(twoB, rows[-1])
    out["sectors"]["B=%d" % (twoB // 2)] = {"dim": len(idx), "E0": float(w[0]), "refs": rows, "sum_weight": float(sum(x["weight"] for x in rows))}
json.dump(out, open(os.path.join(ROOT, "explain", "data", "ref_overlaps_2x3.json"), "w"), indent=1)
print({k: v["sum_weight"] for k, v in out["sectors"].items()})
