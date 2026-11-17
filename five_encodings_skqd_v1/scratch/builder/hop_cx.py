import sys; sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc, fenc.ks as ks
from fenc import counts
from fenc.terms import build_term
for Lx in (2, 3, 4):
    dt = float(ks.reference(Lx, 4.0, 0)["dt"])
    cx = [counts.logical(build_term("spinnet", Lx, "hop", l, dt, 4.0).circuit)["cx"] for l in range(ks.model(Lx).lat.n_links)]
    pq = [counts.logical(build_term("spinnet", Lx, "plaq", p, dt, 4.0).circuit)["cx"] for p in range(Lx - 1)]
    print(f"2x{Lx} hop CX {cx} sum {sum(cx)}; plaq CX {pq} sum {sum(pq)}")
