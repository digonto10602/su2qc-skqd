"""Prototype (research 001 section a.6): connected components of the 12-qubit hopping generator K on its 80 valid local codes."""
import sys, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
import scipy.sparse as sp, scipy.sparse.csgraph as csg
from su2plaq.su2.algebra import paulo_U, PAULO_ORDER
from skqd.fermions import PSI, PARITY
U = paulo_U()
lab = [(cx, cy, p) for cx in range(4) for cy in range(4) for p in range(5)]
name = lambda cx, cy, p: f"x[{cx >> 1}{cx & 1}] y[{cy >> 1}{cy & 1}] link[{PAULO_ORDER[p]}]"
out = {}
for eta in (1.0, 1j):
    Tm = np.zeros((80, 80), dtype=complex)
    for a in range(2):
        for b in range(2):
            Tm += np.kron(np.kron(PSI[a].conj().T @ PARITY, PSI[b]), U[a][b])
    K = -0.5 * eta * Tm; K = K + K.conj().T
    A = np.abs(K) > 1e-12
    nc, l = csg.connected_components(sp.csr_matrix(A), directed=False)
    sizes = np.bincount(l)
    comps = []
    for c in range(nc):
        idx = np.where(l == c)[0]
        if len(idx) > 1:
            comps.append(dict(size=int(len(idx)), eig=[round(float(x), 9) + 0.0 for x in np.linalg.eigvalsh(K[np.ix_(idx, idx)])],
                              states=[name(*lab[i]) for i in idx], degrees=[int(A[i].sum()) for i in idx]))
    row = dict(nnz=int(A.sum()), moduli=sorted({round(float(abs(v)), 9) for v in K[A]}),
               size_hist={int(s): int((sizes == s).sum()) for s in np.unique(sizes)},
               spectrum=sorted({round(float(x), 9) + 0.0 for x in np.linalg.eigvalsh(K)}), components=comps)
    out[str(eta)] = row
    print(f"eta={eta}: nnz {row['nnz']} moduli {row['moduli']} component sizes {row['size_hist']} spectrum {row['spectrum']}")
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1)
