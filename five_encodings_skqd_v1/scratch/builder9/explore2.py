import numpy as np, itertools, time
from fenc import ks
from fenc.codecs import get_codec
for Lx in (2,3,4):
    M = ks.model(Lx); codec = get_codec("spinnet", Lx)
    idx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
    keys = np.array([int(codec.encode(k)[0][0]) for k in idx])
    n = codec.n_qubits
    B = ((keys[:, None] >> np.arange(n)) & 1)
    lat = M.lat
    sets = set()
    for s in range(lat.n_sites):
        w = [int(q) for q in codec.dedup.link_qubits(s)] + [int(codec.dedup.vertex_qubit(s))]
        for k in range(1, len(w)+1):
            for S in itertools.combinations(sorted(w), k):
                sets.add(S)
    sets = sorted(sets, key=lambda S:(len(S),S))
    X = np.column_stack([np.ones(len(keys))] + [B[:, list(S)].sum(1) % 2 for S in sets]).astype(float)
    r = np.linalg.matrix_rank(X)
    print(Lx, "n", n, "dict", len(sets), "rank", r, "null", X.shape[1]-r, [ (s, list(codec.dedup.link_qubits(s)), codec.dedup.vertex_qubit(s)) for s in range(lat.n_sites)])
