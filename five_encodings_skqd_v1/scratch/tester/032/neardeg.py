import sys, json
import numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import skqd_run, ks
from skqd.krylov import references
from skqd.skqd import ritz
rng = np.random.default_rng(20261203)
bins = [0, 1e-14, 1e-12, 1e-10, 1e-8, 1e-6, 1e-4, 1e-2, 1e9]
stat = {}
for Lx in (2, 3):
    M = ks.model(Lx)
    for g2, m in ((4.0, 0.75), (2.0, 0.375)):
        H = ks.model(Lx).H(g2, m)
        for twoB in (0, 2):
            idx = np.asarray(M.basis.sector(twoB)); refs = [int(r) for r in references(M.basis, twoB)]
            for t in range(250):
                n = int(rng.integers(1, 10))
                B = sorted(set(int(i) for i in rng.choice(idx, n, replace=False)) | (set(refs) if t % 2 else set()))
                if len(B) < 2: continue
                hb = H[B][:, B].toarray(); w = np.linalg.eigvalsh((hb + hb.conj().T) / 2)
                gap = (w[1] - w[0]) / max(1.0, abs(w[0]))
                o = skqd_run.solve(Lx, g2, twoB, B, m=m); r = ritz(H, B)
                d = abs(o["rH"] - r.rH); b = next(i for i in range(len(bins) - 1) if bins[i] <= gap < bins[i + 1])
                s = stat.setdefault(b, dict(n=0, max_drH=0.0, max_dER=0.0, n_over_1e8=0)); s["n"] += 1
                s["max_drH"] = max(s["max_drH"], d); s["max_dER"] = max(s["max_dER"], abs(o["ER"] - r.ER)); s["n_over_1e8"] += d > 1e-8
for b in sorted(stat): print(f"gap in [{bins[b]:.0e},{bins[b+1]:.0e}): n={stat[b]['n']}  max|drH|={stat[b]['max_drH']:.2e}  max|dER|={stat[b]['max_dER']:.2e}  n(drH>1e-8)={stat[b]['n_over_1e8']}")
json.dump({f"{bins[b]:.0e}-{bins[b+1]:.0e}": v for b, v in stat.items()}, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/032/neardeg.json", "w"), indent=1)
