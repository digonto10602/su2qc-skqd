"""M1 -- Kogut-Susskind references through the package `skqd` (read-only), plan 002 section 4.1.

Thin wrappers of skqd.exact and skqd.krylov; nothing is re-derived and no number is stored here.
"""
from __future__ import annotations

import functools

import numpy as np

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


@functools.lru_cache(maxsize=None)
def _groups(Lx: int, g2: float, m: float) -> tuple:
    return tuple(term_groups(model(Lx).terms, g2, m))


def groups(Lx: int, g2: float, m=None) -> list:
    """The term groups H_gamma (sparse), the package's skqd.krylov.term_groups, in group_names order."""
    return list(_groups(int(Lx), float(g2), _mass(g2, m)))


def step(Lx: int, g2: float, psi, theta: float, m=None) -> np.ndarray:
    """prod_gamma exp(-i theta H_gamma) psi with the first group acting first (skqd.krylov.apply_groups)."""
    return apply_groups(groups(Lx, g2, m), np.asarray(psi, dtype=complex), float(theta))


def coarse_states(Lx: int, g2: float, twoB: int, m=None, kmax: int = KMAX):
    """(refs, {(ref, k): step(e_ref, k dt)}) for the references of skqd.krylov.references and k = 1..kmax."""
    M = model(Lx)
    dt = reference(Lx, g2, twoB, m)["dt"]
    refs = [int(r) for r in references(M.basis, twoB)]
    states = {(r, k): step(Lx, g2, basis_vector(M.basis.dim, r), k * dt, m) for r in refs for k in range(1, int(kmax) + 1)}
    return refs, states


def full_space_check(Lx: int = 2) -> dict:
    """Second route through skqd.fullspace.FullSpace (the un-gauge-fixed 5^4 * 4^4 space at 2 x 2; gate E1 of the package).

    Returns dim_kernel (dimension of ker sum_{x,a} G_a(x)^2), sector_dims {2B: n} of that kernel, max_gauss (largest
    |G_a(x) |b>| entry over the embedded dressed-site states), max_term_deviation (largest entry of
    |<b'|H_full|b> - H_dressed[b', b]|, with H at the first parameter point of POINTS) and the parameters used.
    Takes about 7 minutes and a few GB at 2 x 2; other lattices are not feasible."""
    import scipy.sparse as sp

    from skqd.fullspace import FullSpace

    M = model(Lx)
    fs = FullSpace(M.lat)
    P, twoB = fs.physical_kernel()
    vals, cnt = np.unique(twoB, return_counts=True)
    D = fs.embed_dressed(M.basis, M.builder)
    Ds = sp.csr_matrix(D)
    max_gauss = max(float(abs(fs.gauss(x, a) @ Ds).max()) for x in range(M.lat.n_sites) for a in range(3))
    g2, m = next(iter(POINTS.items()))
    Hfull = fs.hamiltonian(g2, m)
    dev = float(np.abs(D.conj().T @ (Hfull @ Ds).toarray() - M.H(g2, m).toarray()).max())
    return {
        "dim_kernel": int(P.shape[1]),
        "sector_dims": {int(v): int(c) for v, c in zip(vals, cnt)},
        "max_gauss": max_gauss,
        "max_term_deviation": dev,
        "dim_full_space": int(fs.dim),
        "g2": float(g2),
        "m": float(m),
    }
