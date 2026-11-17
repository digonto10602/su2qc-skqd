"""M1 -- Kogut-Susskind references through the package `skqd` (read-only), plan 002 section 4.1.

Thin wrappers of skqd.exact and skqd.krylov; nothing is re-derived and no number is stored here.
"""
from __future__ import annotations

import functools

import numpy as np
import scipy.sparse as sp

from . import paths

paths.ensure()

from skqd.exact import Model  # noqa: E402
from skqd.krylov import apply_groups, basis_vector, references, term_groups  # noqa: E402

from .params import KMAX, POINTS  # noqa: E402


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


@functools.lru_cache(maxsize=None)
def _reference(Lx: int, g2: float, twoB: int, m: float):
    return model(Lx).reference(g2, twoB, m=m)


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
