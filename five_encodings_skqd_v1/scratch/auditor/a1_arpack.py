"""Auditor M1: (a) missed-degeneracy check at 2x4 (k=6 vs k=16 large ncv), (b) spread of E0..E5, emax, W, dt over
seeded ARPACK start vectors with the package's own tolerances (tol=1e-10 lowest, 1e-8 emax)."""
import json, sys, time, numpy as np, scipy.sparse.linalg as sla
S = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/"
sys.path.insert(0, S + "src")
import fenc  # noqa
from fenc import ks
committed = json.load(open(S + "results/models/ks_references.json"))["cells"]
out = {}
for g2, m in ((4.0, 0.75), (2.0, 0.375)):
    for twoB in (0, 2):
        key = f"2x4|g2={g2}|2B={twoB}"
        M = ks.model(4); idx = M.basis.sector(twoB); h = M.H(g2, m)[idx][:, idx].tocsr()
        t = time.time()
        wbig = np.sort(sla.eigsh(h, k=16, which="SA", ncv=80, tol=1e-13, return_eigenvectors=False, rng=np.random.default_rng(1)))
        emax_tight = float(sla.eigsh(h, k=1, which="LA", ncv=40, tol=1e-14, return_eigenvectors=False, rng=np.random.default_rng(2))[0])
        lows, emaxs = [], []
        for s in range(5):
            w = np.sort(sla.eigsh(h, k=6, which="SA", tol=1e-10, return_eigenvectors=False, rng=np.random.default_rng(100 + s)))
            e = float(sla.eigsh(h, k=1, which="LA", tol=1e-8, return_eigenvectors=False, rng=np.random.default_rng(200 + s))[0])
            lows.append(w); emaxs.append(e)
        lows = np.array(lows); emaxs = np.array(emaxs)
        c = committed[key]
        W = emaxs - lows[:, 0]; dts = np.pi / W
        out[key] = dict(
            lowest16=wbig.tolist(),
            min_gap_lowest7=float(np.min(np.diff(wbig[:7]))),
            committed_vs_k16_6lvl=float(np.max(np.abs(np.array(c["energies"]) - wbig[:6]))),
            spread_6lvl_over_5_seeds=float(np.max(lows.max(0) - lows.min(0))),
            emax_tight=emax_tight,
            committed_emax_minus_tight=c["emax"] - emax_tight,
            spread_emax_tol1e8=float(emaxs.max() - emaxs.min()),
            max_abs_emax_tol1e8_minus_tight=float(np.max(np.abs(emaxs - emax_tight))),
            spread_dt=float(dts.max() - dts.min()),
            wall_s=round(time.time() - t, 1))
        print(key, json.dumps(out[key]), flush=True)
json.dump(out, open(S + "scratch/auditor/a1_arpack.json", "w"), indent=1)
