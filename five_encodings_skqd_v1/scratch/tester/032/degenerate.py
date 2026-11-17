import sys, json
import numpy as np, scipy.linalg as sla
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import skqd_run, ks
from skqd.krylov import references
from skqd.skqd import ritz, certify
out = {}
for Lx in (2, 3):
    M = ks.model(Lx)
    for g2, m in ((4.0, 0.75), (2.0, 0.375)):
        H = ks.model(Lx).H(g2, m)
        for twoB in (0, 2):
            refs = [int(r) for r in references(M.basis, twoB)]
            o = skqd_run.solve(Lx, g2, twoB, refs, m=m)
            rr = ritz(H, refs)
            hb = H[np.array(sorted(refs))][:, np.array(sorted(refs))].toarray()
            w, V = np.linalg.eigh((hb + hb.conj().T) / 2)
            ndeg = int(np.sum(w - w[0] <= 1e-8 * max(1, abs(w[0]))))
            # residual operator on the degenerate eigenspace: Q = V^dag H (1-P_B) H V
            B = np.array(sorted(refs)); n = M.basis.dim
            Vd = V[:, :ndeg]
            full = np.zeros((n, ndeg), complex); full[B] = Vd
            HV = H @ full
            R = HV - w[0] * full                    # (H - E) psi for each basis vector of the eigenspace
            Q = R.conj().T @ R
            q = np.linalg.eigvalsh((Q + Q.conj().T) / 2)
            rH_min, rH_max = float(np.sqrt(max(q[0], 0))), float(np.sqrt(q[-1]))
            E1 = o["E1"]; E0 = o["E0"]
            key = f"2x{Lx} g2={g2} 2B={twoB}"
            rec = dict(nrefs=len(refs), ER=o["ER"], ndeg=ndeg, rH_solve=o["rH"], rH_ritz=rr.rH, rH_min_over_eigenspace=rH_min, rH_max_over_eigenspace=rH_max,
                       gap_flag_solve=o["gap_assumption_holds"], gap_flag_min=bool(rH_min < E1 - o["ER"]), gap_flag_max=bool(rH_max < E1 - o["ER"]),
                       wein_solve=o["weinstein_contains_E0"], wein_min=bool(o["ER"] - rH_min <= E0 + 1e-10), wein_max=bool(o["ER"] - rH_max <= E0 + 1e-10), E1_minus_ER=E1 - o["ER"], E0=E0, E1=E1,
                       eigvals_lowest=[float(x) for x in w[:4]])
            # what evr alone would give
            we, ve = sla.eigh(hb, subset_by_index=[0, 1], driver="evr")
            ps = np.zeros(n, complex); ps[B] = ve[:, 0]
            rec["rH_evr"] = float(np.linalg.norm(H @ ps - we[0] * ps))
            out[key] = rec
            print(key, {k: (round(v, 6) if isinstance(v, float) else v) for k, v in rec.items() if k != "eigvals_lowest"}, flush=True)
json.dump(out, open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/032/degenerate.json", "w"), indent=1)
