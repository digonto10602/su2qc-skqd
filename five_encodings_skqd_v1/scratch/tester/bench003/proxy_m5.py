"""proxy_m5.py LX G2 TWOB : PROXY for the cost of one M5 SKQD record of a UNIT codec (spinnet / lsh), built from the PACKAGE functions only
(fenc.ks.coarse_states, skqd.krylov.sample_counts, skqd.skqd.ritz / sparse eigsh) -- fenc.skqd_run is still a stub at HEAD.  Not the production
code: no codec encode/decode, no certificates beyond r_H.  For every shot value of the plan-003 grid, ONE seed (20261116), all circuits c = 4 i + (k-1).
Prints one JSON line."""
import json, os, resource, sys, time
WT = os.environ["WT"]; sys.path.insert(0, WT + "/src")
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
import fenc
from fenc import ks
from fenc.params import SHOTS, SEED
from skqd.krylov import sample_counts
from skqd.skqd import ritz
Lx, g2, twoB = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
t = time.perf_counter(); M = ks.model(Lx); t_model = time.perf_counter() - t
m = ks._mass(g2, None)
t = time.perf_counter(); H = M.H(g2, m).tocsr(); t_H = time.perf_counter() - t
t = time.perf_counter(); ref = ks.reference(Lx, g2, twoB); t_ref = time.perf_counter() - t
t = time.perf_counter(); refs, states = ks.coarse_states(Lx, g2, twoB); t_states = time.perf_counter() - t
keys = sorted(states)
shotvals = [int(s) for s in (sys.argv[4].split(",") if len(sys.argv) > 4 else SHOTS)]
recs = []
for shots in shotvals:
    t0 = time.perf_counter(); B = set(refs)
    t = time.perf_counter()
    for c, key in enumerate(keys):
        rng = np.random.default_rng([SEED, shots, c])
        B.update(sample_counts(states[key], shots, rng))
    t_samp = time.perf_counter() - t
    B = np.array(sorted(B))
    t = time.perf_counter()
    if len(B) <= 4000:
        res = ritz(H, B); ER, rH, route = res.ER, res.rH, "dense"
    else:
        HB = H[B][:, B].tocsr(); w, v = spl.eigsh(HB, k=2, which="SA", tol=1e-10); o = np.argsort(w); w, v = w[o], v[:, o]
        psi = np.zeros(H.shape[0], dtype=complex); psi[B] = v[:, 0]; ER = float(w[0]); rH = float(np.linalg.norm(H @ psi - ER * psi)); route = "sparse"
    t_solve = time.perf_counter() - t
    recs.append(dict(shots=shots, n_circuits=len(keys), size=int(len(B)), route=route, t_sample=t_samp, t_solve=t_solve, t_record=time.perf_counter() - t0,
                     error=ER - ref["E0"], rH=rH))
out = dict(Lx=Lx, g2=g2, twoB=twoB, m=m, n_refs=len(refs), n_circuits=len(keys), dim_sector=ref["dim"], t_model=t_model, t_H=t_H, t_reference=t_ref,
           t_coarse_states=t_states, records=recs, rss_peak_MiB=rss())
print("JSON " + json.dumps(out))
