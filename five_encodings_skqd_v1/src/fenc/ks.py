"""M1 -- Kogut-Susskind references through the package `skqd` (read-only), plan 002 section 4.1.

Thin wrappers of skqd.exact and skqd.krylov; nothing is re-derived and no number is stored here.
"""
from __future__ import annotations

import functools

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

from . import paths

paths.ensure()

from skqd.exact import DENSE_MAX, Model  # noqa: E402
from skqd.krylov import apply_groups, basis_vector, references, term_groups  # noqa: E402

from .params import KMAX, POINTS, SEED  # noqa: E402


@functools.lru_cache(maxsize=None)
def model(Lx: int) -> Model:
    """skqd.exact.Model of the 2 x Lx ladder (j_max = 1/2), cached."""
    return Model(int(Lx))


def _mass(g2: float, m):
    if m is not None:
        return float(m)
    try:
        return POINTS[float(g2)]
    except KeyError:
        raise KeyError(f"no default mass for g2={g2}; the study's points are {sorted(POINTS)} (pass m explicitly)") from None


# Reference spectrum (N3 of audit 003): the package's skqd.exact.sector_reference calls scipy eigsh with rng=None (a start
# vector from OS entropy), so E_0 / E_max of a sector above skqd.exact.DENSE_MAX (the 2 x 4 sectors, dim 12843 and 8934) differ
# by ~5e-15 relative between processes, and so does dt = pi / W; dt sets the sampled Krylov states of M5.  Inside the study the
# large sectors are therefore solved here with the SAME eigsh calls as the package but a FIXED start vector
#     v0 = numpy.random.default_rng(SEED).standard_normal(dim)      (SEED = fenc.params.SEED, one vector per sector)
# and a tighter tolerance (1e-12 for both E_0 / the 6 lowest levels and E_max; the package uses 1e-10 and 1e-8).  Sectors with
# dim <= DENSE_MAX keep the package's dense numpy eigh (deterministic, unchanged).  The package itself is not edited.
ARPACK_TOL = 1e-12


class _Ref:
    """The attributes of skqd.exact.SectorReference that `reference` and `skqd_run.solve` read."""

    def __init__(self, dim, energies, emax, ground, indices):
        self.dim = int(dim)
        self.energies = np.asarray(energies, dtype=float)
        self.emax = float(emax)
        self.E0 = float(self.energies[0])
        self.W = float(self.emax - self.energies[0])
        self.dt = float(np.pi / self.W)
        self.ground = ground                    # ground state in the sector basis, phase fixed as in the package
        self.indices = indices                  # sector indices into the full basis


def reference_route(Lx: int, twoB: int) -> str:
    """"dense" (package, numpy eigh) or "arpack-seeded" (fenc, fixed v0) for the sector (Lx, twoB)."""
    return "dense" if len(model(int(Lx)).basis.sector(int(twoB))) <= DENSE_MAX else "arpack-seeded"


@functools.lru_cache(maxsize=None)
def _reference(Lx: int, g2: float, twoB: int, m: float):
    M = model(Lx)
    idx = M.basis.sector(twoB)
    if len(idx) <= DENSE_MAX:
        return M.reference(g2, twoB, m=m)                                  # the package's dense route, unchanged
    h = M.H(g2, m)[idx][:, idx]
    dim = len(idx)
    v0 = np.random.default_rng(SEED).standard_normal(dim)
    w, v = spl.eigsh(h, k=min(6, dim - 2), which="SA", tol=ARPACK_TOL, v0=v0)
    o = np.argsort(w)
    w, ground = w[o], v[:, o[0]]
    emax = float(spl.eigsh(h, k=1, which="LA", tol=ARPACK_TOL, v0=v0, return_eigenvectors=False)[0])
    p = np.argmax(np.abs(ground))                                          # phase of the ground state as in the package
    ground = ground * np.exp(-1j * np.angle(ground[p]))
    return _Ref(dim, w, emax, ground, np.asarray(idx))


def reference(Lx: int, g2: float, twoB: int, m=None) -> dict:
    """Exact sector data: dim, energies (6 lowest), E0, emax, W = emax - E0, dt = pi / W.  m=None -> POINTS[g2]."""
    r = _reference(int(Lx), float(g2), int(twoB), _mass(g2, m))
    return {
        "dim": int(r.dim),
        "energies": [float(e) for e in r.energies],
        "E0": float(r.E0),
        "emax": float(r.emax),
        "W": float(r.W),
        "dt": float(r.dt),
    }


def group_names(Lx: int) -> list:
    """['diag', 'hop0', ..., 'plaq0', ...] -- the keys of skqd.hamiltonian.Terms.groups, in its order."""
    M = model(Lx)
    return list(M.terms.groups(1.0, 0.0).keys())


def _freeze(g):
    """Private copy of a sparse matrix whose buffers are read-only (an in-place change raises instead of corrupting)."""
    g = sp.csr_matrix(g, copy=True)
    for a in (g.data, g.indices, g.indptr):
        a.setflags(write=False)
    return g


@functools.lru_cache(maxsize=None)
def _groups(Lx: int, g2: float, m: float) -> tuple:
    # private copies: term_groups may share buffers with the package's own matrices (model(Lx).terms)
    return tuple(_freeze(g) for g in term_groups(model(Lx).terms, g2, m))


def groups(Lx: int, g2: float, m=None) -> list:
    """The term groups H_gamma (sparse), the package's skqd.krylov.term_groups, in group_names order.
    Fresh copies on every call: changing them cannot alter the cache or the package."""
    return [g.copy() for g in _groups(int(Lx), float(g2), _mass(g2, m))]


def step(Lx: int, g2: float, psi, theta: float, m=None) -> np.ndarray:
    """prod_gamma exp(-i theta H_gamma) psi with the first group acting first (skqd.krylov.apply_groups)."""
    return apply_groups(list(_groups(int(Lx), float(g2), _mass(g2, m))), np.asarray(psi, dtype=complex), float(theta))


def coarse_states(Lx: int, g2: float, twoB: int, m=None, kmax: int = KMAX):
    """(refs, {(ref, k): step(e_ref, k dt)}) for the references of skqd.krylov.references and k = 1..kmax."""
    M = model(Lx)
    dt = reference(Lx, g2, twoB, m)["dt"]
    refs = [int(r) for r in references(M.basis, twoB)]
    states = {(r, k): step(Lx, g2, basis_vector(M.basis.dim, r), k * dt, m) for r in refs for k in range(1, int(kmax) + 1)}
    return refs, states


def full_space_check(Lx: int = 2) -> dict:
    """Second route through skqd.fullspace.FullSpace (the un-gauge-fixed 5^4 * 4^4 space at 2 x 2; gate E1 of the package).

    Only Lx = 2 is allowed (ValueError otherwise): at Lx = 3 the space has 5^7 4^6 = 3.2e8 states, far beyond the
    shared 24 GB slice.  Takes about 5 minutes and a few GB.  Returns
      dim_kernel          dimension of ker sum_{x,a} G_a(x)^2
      sector_dims         {2B: n} of that kernel
      max_gauss           max |G_a(x) D| over x, a (D = embedded dressed-site states)
      max_term_deviation  max |D^dag H_full D - H_dressed| over the points of POINTS (H is affine in m, g^2, 1/g^2,
                          so two points exclude a compensating error in one coefficient only; they are not a term-by-term proof)
      deviation_by_point  {"g2=..,m=..": deviation}
      orthonormality      max |D^dag D - 1|
      leakage             max |H_full D - D (D^dag H_full D)|, over the same points: the part of H D outside span(D)
      dim_full_space, points
    """
    if int(Lx) != 2:
        raise ValueError(f"full_space_check supports Lx = 2 only (got {Lx}): the un-gauge-fixed space is too large")

    from skqd.fullspace import FullSpace

    M = model(2)
    fs = FullSpace(M.lat)
    P, twoB = fs.physical_kernel()
    vals, cnt = np.unique(twoB, return_counts=True)
    D = fs.embed_dressed(M.basis, M.builder)
    Ds = sp.csr_matrix(D)
    DH = D.conj().T
    orth = float(np.abs(DH @ D - np.eye(D.shape[1])).max())
    max_gauss = max(float(abs(fs.gauss(x, a) @ Ds).max()) for x in range(M.lat.n_sites) for a in range(3))
    dev, leak = {}, 0.0
    for g2, m in POINTS.items():
        HD = (fs.hamiltonian(g2, m) @ Ds).toarray()
        Hd = DH @ HD
        dev[f"g2={g2},m={m}"] = float(np.abs(Hd - M.H(g2, m).toarray()).max())
        leak = max(leak, float(np.abs(HD - D @ Hd).max()))
    return {
        "dim_kernel": int(P.shape[1]),
        "sector_dims": {int(v): int(c) for v, c in zip(vals, cnt)},
        "max_gauss": max_gauss,
        "max_term_deviation": max(dev.values()),
        "deviation_by_point": dev,
        "orthonormality": orth,
        "leakage": leak,
        "dim_full_space": int(fs.dim),
        "points": {str(k): v for k, v in POINTS.items()},
    }
