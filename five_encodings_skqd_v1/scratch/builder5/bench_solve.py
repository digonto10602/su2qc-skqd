import sys, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import numpy as np, fenc
from fenc import ks, skqd_run
from skqd.skqd import ritz
Lx, g2, twoB = 4, 4.0, 2
M = ks.model(Lx); sec = np.asarray(M.basis.sector(twoB)); H = ks.model(Lx).H(g2, 0.75)
t = time.time(); ks._reference(Lx, g2, twoB, 0.75); skqd_run._H(Lx, g2, 0.75); print(f"setup (reference + H) {time.time()-t:.1f} s")
rng = np.random.default_rng(1)
print("  |B|   solve_s   package_ritz_s   |dER|     |drH|")
for n in (250, 500, 1000, 2000, 4000, 6000):
    B = np.sort(rng.choice(sec, n, replace=False))
    t = time.time(); out = skqd_run.solve(Lx, g2, twoB, B); ts = time.time() - t
    t = time.time(); r = ritz(H, B); tp = time.time() - t
    print(f"{n:6d} {ts:8.2f} {tp:12.2f} {abs(out['ER']-r.ER):10.1e} {abs(out['rH']-r.rH):10.1e}", flush=True)
