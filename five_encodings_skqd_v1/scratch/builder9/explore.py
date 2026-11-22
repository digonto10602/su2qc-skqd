import numpy as np, time, sys
from fenc import ks
from fenc.codecs import get_codec
from fenc.compress import tasks as T

def words(enc, Lx):
    M = ks.model(Lx); codec = get_codec(enc, Lx)
    idx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
    H = ks.groups(Lx, 4.0, 0.75)[ks.group_names(Lx).index("diag")]
    d = np.asarray(H.diagonal()).real
    keys, hv = [], []
    for k in idx:
        kk, aa = codec.encode(k)
        for key in kk: keys.append(int(key)); hv.append(d[k])
    keys = np.array(keys); hv = np.array(hv)
    u, inv = np.unique(keys, return_inverse=True)
    # consistency
    hu = np.full(len(u), np.nan)
    for i, j in enumerate(inv):
        if np.isnan(hu[j]): hu[j] = hv[i]
        else: assert abs(hu[j]-hv[i]) < 1e-12
    return codec, u, hu

for enc in ("twelve", "spinnet"):
    for Lx in (2, 3, 4):
        t=time.time()
        codec, u, hu = words(enc, Lx)
        n = codec.n_qubits
        B = ((u[:, None] >> np.arange(n)) & 1).astype(float)
        X = np.column_stack([np.ones(len(u)), B])
        r = np.linalg.matrix_rank(X)
        c, *_ = np.linalg.lstsq(X, hu, rcond=None)
        res = np.abs(X@c-hu).max()
        const = [q for q in range(n) if B[:,q].min()==B[:,q].max()]
        print(enc, Lx, "n", n, "keys", len(u), "rank", r, "null", n+1-r, "linfit res", res, "const bits", const, f"{time.time()-t:.1f}s")
