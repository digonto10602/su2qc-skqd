import sys, json, struct, time, hashlib
import numpy as np, scipy.sparse as sp
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import ks
out = {}
def hx(x): return struct.pack(">d", x).hex()
for Lx in (2, 3, 4):
    M = ks.model(Lx)
    for g2, m in ((4.0, 0.75), (2.0, 0.375)):
        T = M.terms
        H = m * T.mass + 0.5 * g2 * T.electric
        for l in range(M.lat.n_links): H = H + T.hop[l]
        for p in range(len(M.lat.plaquettes)): H = H + (-T.plaq[p] / (2.0 * g2))
        H = sp.csr_matrix(H)
        for twoB in (0, 2):
            r = ks.reference(Lx, g2, twoB); ref = ks._reference(Lx, g2, twoB, m)
            g = np.asarray(ref.ground); idx = np.asarray(ref.indices)
            h = H[idx][:, idx]
            res = float(np.linalg.norm(h @ g - ref.E0 * g))
            nrm = float(np.linalg.norm(g)); p = int(np.argmax(np.abs(g)))
            out[f"{Lx}|{g2}|{twoB}"] = dict(E0=hx(r["E0"]), emax=hx(r["emax"]), dt=hx(r["dt"]), ground_sha=hashlib.sha256(g.tobytes()).hexdigest(),
                      resid=res, norm_err=abs(nrm - 1), phase_imag_at_argmax=float(g[p].imag), real_at_argmax_positive=bool(g[p].real > 0), dtype=str(g.dtype),
                      idx_equal_sector=bool(np.array_equal(idx, np.asarray(M.basis.sector(twoB)))), route=ks.reference_route(Lx, twoB))
print(json.dumps(out))
