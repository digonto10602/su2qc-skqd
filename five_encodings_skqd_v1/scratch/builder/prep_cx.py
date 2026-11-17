import sys; sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import fenc, fenc.ks as ks
from fenc import counts
from fenc.terms import build_prepare
from skqd.krylov import references
for name in ("twelve", "spinnet"):
    for Lx in (2, 3, 4):
        M = ks.model(Lx)
        for twoB in (0, 2):
            cx = [counts.logical(build_prepare(name, Lx, int(r)).circuit)["cx"] for r in references(M.basis, twoB)]
            print(name, f"2x{Lx}", f"B={twoB//2}", "refs", len(cx), "CX min/max", min(cx), max(cx))
