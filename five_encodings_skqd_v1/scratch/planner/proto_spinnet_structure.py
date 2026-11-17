"""Prototype: structure of the ladder plaquette / hopping blocks in the spin-network (DedupCodec) basis."""
import sys, json
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import *
import scipy.sparse as sp, scipy.sparse.csgraph as csg
from skqd.codec_dedup import DedupCodec
from skqd.reference_sim import localize, term_support

def structure(M, C, kind, idx):
    O = M.terms.plaq[idx] if kind == "plaq" else M.terms.hop[idx]
    sup = term_support(M, kind, idx, codec=C)
    states, h, pos = localize(M, O, sup, codec=C)
    A = np.abs(h) > 1e-12
    deg = A.sum(1)
    nc, lab = csg.connected_components(sp.csr_matrix(A), directed=False)
    sizes = np.bincount(lab)
    hist = {int(s): int((sizes == s).sum()) for s in np.unique(sizes)}
    mags = sorted({round(float(abs(v)), 10) for v in h[A]})
    flips = sorted({int(states[i]) ^ int(states[j]) for i, j in np.argwhere(A)})
    return dict(kind=kind, idx=idx, support=len(sup), local_states=len(states), max_degree=int(deg.max()),
                block_hist=hist, abs_elements=mags, n_flip_patterns=len(flips),
                imag_max=float(np.abs(h.imag).max()), real_max=float(np.abs(h.real).max()))

out = {}
for Lx in (2, 3, 4):
    M = model(Lx); C = DedupCodec(M.basis)
    rows = []
    for P in range(len(M.lat.plaquettes)):
        rows.append(structure(M, C, "plaq", P))
    for l in range(M.lat.n_links):
        rows.append(structure(M, C, "hop", l))
    out[Lx] = rows
    for r in rows:
        print(Lx, r, flush=True)
json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1)
