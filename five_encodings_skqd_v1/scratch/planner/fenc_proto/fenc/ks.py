import functools
import numpy as np
from skqd.exact import Model
from skqd.krylov import apply_groups, basis_vector, references, term_groups

POINTS = {4.0: 0.75, 2.0: 0.375}

@functools.lru_cache(maxsize=None)
def model(Lx):
    return Model(Lx)

def _m(g2, m):
    return POINTS[float(g2)] if m is None else m

@functools.lru_cache(maxsize=None)
def _ref(Lx, g2, twoB, m):
    return model(Lx).reference(g2, twoB, m=m)

def reference(Lx, g2, twoB, m=None):
    r = _ref(Lx, float(g2), int(twoB), _m(g2, m))
    return dict(dim=int(r.dim), energies=[float(e) for e in r.energies], E0=float(r.E0), emax=float(r.emax), W=float(r.W), dt=float(r.dt))

def group_names(Lx):
    M = model(Lx)
    return ["diag"] + [f"hop{l}" for l in range(M.lat.n_links)] + [f"plaq{p}" for p in range(len(M.lat.plaquettes))]

@functools.lru_cache(maxsize=None)
def _groups(Lx, g2, m):
    return term_groups(model(Lx).terms, g2, m)

def groups(Lx, g2, m=None):
    return list(_groups(Lx, float(g2), _m(g2, m)))

def step(Lx, g2, psi, theta, m=None):
    return apply_groups(groups(Lx, g2, m), np.asarray(psi, dtype=complex), theta)

def coarse_states(Lx, g2, twoB, m=None, kmax=4):
    M = model(Lx); dt = reference(Lx, g2, twoB, m)["dt"]
    refs = [int(r) for r in references(M.basis, twoB)]
    return refs, {(r, k): step(Lx, g2, basis_vector(M.basis.dim, r), k * dt, m) for r in refs for k in range(1, kmax + 1)}

def full_space_check(Lx=2):
    from skqd.fullspace import FullSpace
    M = model(Lx); fs = FullSpace(M.lat)
    P, twoB = fs.physical_kernel()
    vals, cnt = np.unique(twoB, return_counts=True)
    E = fs.embed_dressed(M.basis, M.builder)
    import scipy.sparse as sp
    Es = sp.csr_matrix(E)
    mg = max(float(abs(fs.gauss(x, a) @ Es).max()) for x in range(M.lat.n_sites) for a in range(3))
    g2, m = 4.0, 0.75
    Hf = fs.hamiltonian(g2, m)
    dev = float(np.abs(E.conj().T @ (Hf @ Es).toarray() - M.H(g2, m).toarray()).max())
    return dict(dim_kernel=int(P.shape[1]), sector_dims={int(v): int(c) for v, c in zip(vals, cnt)}, max_gauss=mg, max_term_deviation=dev)
