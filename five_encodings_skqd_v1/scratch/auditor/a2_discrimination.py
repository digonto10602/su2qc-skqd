"""Auditor M1: do the locked M1 checks discriminate? (a) R2 with the wrong mass at g2=2, (b) S1/K1 with reversed or
rotated group order, (c) coarse state with the other sector's dt, (d) E0 at the g2=2 cells vs (2, 0.75)."""
import json, sys, numpy as np
S = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/"
sys.path.insert(0, S + "src")
import fenc  # noqa
from fenc import ks
from skqd.krylov import apply_groups, basis_vector, references
st = json.load(open("/home/digimonk/Projects/su2qc-skqd/data/references.json"))
out = {}
M2 = ks.model(2)
out["R2_2x2_g2=2_m0.375_minus_stored"] = ks.reference(2, 2.0, 0)["E0"] - st["truncation_2x2"]["2.0"]["E0_half"]
out["R2_2x2_g2=2_m0.75_minus_stored"] = ks.reference(2, 2.0, 0, m=0.75)["E0"] - st["truncation_2x2"]["2.0"]["E0_half"]
mb_wrong = ks.reference(4, 2.0, 2, m=0.75)["E0"] - ks.reference(4, 2.0, 0, m=0.75)["E0"]
out["R2_2x4_MB_g2=2_m0.75_minus_stored"] = mb_wrong - st["derived"]["2x4|g2=2.0"]["MB"]
for Lx in (2, 3, 4):
    g = ks.groups(Lx, 4.0)
    for twoB in (0, 2):
        refs = references(ks.model(Lx).basis, twoB)
        dt = ks.reference(Lx, 4.0, twoB)["dt"]; dt_other = ks.reference(Lx, 4.0, 2 - twoB)["dt"]
        e = basis_vector(ks.model(Lx).basis.dim, int(refs[0]))
        good = ks.step(Lx, 4.0, e, dt)
        rev = apply_groups(g[::-1], e, dt)
        swap = apply_groups([g[0], g[2], g[1]] + g[3:], e, dt)          # hop0 <-> hop1
        plaq_first = apply_groups([g[-1]] + g[:-1], e, dt)
        wrongdt = apply_groups(g, e, dt_other)
        out[f"2x{Lx}|2B={twoB}"] = dict(
            reversed_order=float(np.linalg.norm(good - rev)), swap_hop0_hop1=float(np.linalg.norm(good - swap)),
            plaq_first=float(np.linalg.norm(good - plaq_first)), other_sector_dt=float(np.linalg.norm(good - wrongdt)),
            k4_reversed=float(np.linalg.norm(ks.step(Lx, 4.0, e, 4 * dt) - apply_groups(g[::-1], e, 4 * dt))))
print(json.dumps(out, indent=1))
json.dump(out, open(S + "scratch/auditor/a2_discrimination.json", "w"), indent=1)
