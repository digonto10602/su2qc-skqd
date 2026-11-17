"""T2/T3 plaquette-only check for twelve (hopping is not built yet): second angle/coupling + negative controls."""
import sys
sys.path.insert(0, "tests/acceptance")
from conftest import *   # noqa
import conftest as C
for p in (str(C.REPO / "src"), str(C.VENDOR / "src"), str(C.FENC_SRC)):
    if p not in sys.path: sys.path.insert(0, p)
g2, m = C.POINTS[1]
for Lx in (2, 3):
    theta = 2.5 * float(C.exact_reference(Lx, g2, 0).dt)
    codec = C.fenc("codecs").get_codec("twelve", Lx)
    for p in range(len(C.skqd_model(Lx).lat.plaquettes)):
        tc = C.fenc("terms").build_term("twelve", Lx, "plaq", p, theta, g2)
        print(Lx, p, "T2 err", C.term_error(codec, tc, Lx, "plaq", p, theta, g2, m, C.local_cover(Lx, "plaq", p))[0])
Lx = 2; theta = float(C.exact_reference(2, 4.0, 0).dt); codec = C.fenc("codecs").get_codec("twelve", 2)
cols = C.local_cover(2, "plaq", 0)
tc = C.fenc("terms").build_term("twelve", 2, "plaq", 0, theta, 4.0)
print("T3 1.5theta", C.term_error(codec, tc, 2, "plaq", 0, 1.5 * theta, 4.0, 0.75, cols)[0], "-theta", C.term_error(codec, tc, 2, "plaq", 0, -theta, 4.0, 0.75, cols)[0])
