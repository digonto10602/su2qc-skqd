"""Planner prototype (plan 004, tolerance T22): the smallest non-zero matrix elements of the hop and plaquette terms.
  python proto_matrix_elements.py out.json"""
import json, sys, pathlib
STUDY = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
import numpy as np
import conftest as C
out = {}
for Lx in (2, 3, 4):
    M = C.skqd_model(Lx)
    out[f"2x{Lx}"] = dict(
        hop_min_nonzero=min(float(np.abs(h.data[np.abs(h.data) > 1e-14]).min()) for h in M.terms.hop),
        hop_max=max(float(np.abs(h.data).max()) for h in M.terms.hop),
        plaq_over_2g2_min_nonzero_at_g2_4=min(float(np.abs(p.data[np.abs(p.data) > 1e-14]).min()) for p in M.terms.plaq) / 8.0,
        stored_entries_at_or_below_1e_14=sum(int((np.abs(t.data) <= 1e-14).sum()) for t in list(M.terms.hop) + list(M.terms.plaq)))
print(json.dumps(out, indent=1)); json.dump(out, open(sys.argv[1], "w"), indent=1)
