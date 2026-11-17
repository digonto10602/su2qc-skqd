"""proxy_twelve.py LX G2 TWOB : PROXY of one M5 record of the TWELVE-qubit encoding: production sampler fenc.skqd_run.sample (commit 27a1a619) + overlap-rule decode
(codec.decode(key, twoB) over the MERGED distinct strings) + the same solve as proxy_m5.py.  fenc.skqd_run.subspace/solve/run_cell are not implemented at that commit,
so decode-merge and solve are written here (scratch, not production).  One seed (20261116)."""
import json, os, resource, sys, time
sys.path.insert(0, os.environ["WTB"] + "/src")
import numpy as np, scipy.sparse.linalg as spl
import fenc
from fenc import ks, skqd_run
from fenc.codecs import get_codec, Reject
from fenc.params import SHOTS, SEED
from skqd.skqd import ritz
Lx, g2, twoB = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
M = ks.model(Lx); m = ks._mass(g2, None); H = M.H(g2, m).tocsr(); ref = ks.reference(Lx, g2, twoB)
codec = get_codec("twelve", Lx)
t = time.perf_counter(); refs, states = ks.coarse_states(Lx, g2, twoB); t_states = time.perf_counter() - t
keys = sorted(states); recs = []
for shots in SHOTS:
    t0 = time.perf_counter(); merged = {}
    t = time.perf_counter()
    for c, key in enumerate(keys):
        for k, n in skqd_run.sample("twelve", Lx, states[key], shots, skqd_run.circuit_rng(SEED, shots, c)).items(): merged[k] = merged.get(k, 0) + n
    t_samp = time.perf_counter() - t
    t = time.perf_counter(); B = set(refs); rej = 0
    for k in merged:
        try: B.update(codec.decode(k, twoB).indices)
        except Reject: rej += 1
    t_dec = time.perf_counter() - t
    B = np.array(sorted(B)); t = time.perf_counter()
    if len(B) <= 4000:
        res = ritz(H, B); ER, rH, route = res.ER, res.rH, "dense"
    else:
        HB = H[B][:, B].tocsr(); w, v = spl.eigsh(HB, k=2, which="SA", tol=1e-10); o = np.argsort(w); w, v = w[o], v[:, o]
        psi = np.zeros(H.shape[0], dtype=complex); psi[B] = v[:, 0]; ER = float(w[0]); rH = float(np.linalg.norm(H @ psi - ER * psi)); route = "sparse"
    t_solve = time.perf_counter() - t
    recs.append(dict(shots=shots, distinct_strings=len(merged), rejected_strings=rej, size=int(len(B)), route=route, t_sample=t_samp, t_decode=t_dec, t_solve=t_solve,
                     t_record=time.perf_counter() - t0, error=ER - ref["E0"], rH=rH))
print("JSON " + json.dumps(dict(Lx=Lx, g2=g2, twoB=twoB, n_circuits=len(keys), t_coarse_states=t_states, records=recs, rss_peak_MiB=rss())))
