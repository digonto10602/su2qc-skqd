"""M5 -- noiseless SKQD comparison (plan 003 section 4.2, METHODS section 11); signatures fixed with the m5 tests.
Step 5.2: circuit_rng and sample are implemented; subspace / solve / run_cell are stubs until steps 5.3-5.4."""
from __future__ import annotations

import numpy as np

from .codecs import get_codec


TOL_NORM = 1e-9
_TABLE_BYTES = 1 << 30            # budget of the per-class overlap tables kept between calls (cleared when exceeded)
_tables: dict = {}
_table_bytes = 0


def circuit_rng(seed: int, shots: int, c: int):
    """numpy.random.default_rng([seed, shots, c]) -- the generator of circuit c (plan 003 section 3.2)."""
    return np.random.default_rng([int(seed), int(shots), int(c)])


def _classes(Lx: int):
    """(class_of[dim], members): classes C = (fluxes, occupations) of the labels, numbered in ascending order of their
    smallest label index; members[c] = ascending label indices of class c."""
    hit = _classes_cache.get(Lx)
    if hit is None:
        labels = get_codec("twelve", Lx).basis.labels
        num, members = {}, []
        class_of = np.zeros(len(labels), dtype=np.int64)
        for k, lab in enumerate(labels):
            c = num.setdefault((lab[0], lab[1]), len(num))
            if c == len(members):
                members.append([])
            members[c].append(k)
            class_of[k] = c
        hit = (class_of, [np.asarray(m, dtype=np.int64) for m in members])
        _classes_cache[Lx] = hit
    return hit


_classes_cache: dict = {}


def _class_table(Lx: int, c: int):
    """(keys ascending, T[n_strings, n_members]) with T[s, i] = <s|enc(b_i)>, b_i the members of class c (ascending)."""
    global _table_bytes
    hit = _tables.get((Lx, c))
    if hit is None:
        codec = get_codec("twelve", Lx)
        _, members = _classes(Lx)
        enc = [codec.encode(int(b)) for b in members[c]]
        keys = np.unique(np.concatenate([np.asarray(k, dtype=np.int64) for k, _ in enc]))
        real = all(not np.any(np.imag(a)) for _, a in enc)
        T = np.zeros((len(keys), len(enc)), dtype=np.float64 if real else np.complex128)
        for i, (k, a) in enumerate(enc):
            T[np.searchsorted(keys, np.asarray(k, dtype=np.int64)), i] = np.real(a) if real else a
        hit = (keys, T)
        if _table_bytes + T.nbytes + keys.nbytes > _TABLE_BYTES:
            _tables.clear()
            _table_bytes = 0
        _tables[(Lx, c)] = hit
        _table_bytes += T.nbytes + keys.nbytes
    return hit


def sample(name: str, Lx: int, psi, shots: int, rng) -> dict:
    """Noiseless sampling of the encoded state: {int key: count}; ValueError if |sum |psi|^2 - 1| > 1e-9.

    The FIRST use of `rng` is draws = rng.multinomial(shots, |psi|^2 / sum) over the labels in index order (the package's
    skqd.krylov.sample_counts).  Unit codecs: the codeword of each drawn label.  `twelve` (two-stage sampling, plan 003
    section 3.2): the class counts n_C = sum_{b in C} draws[b] are kept (C = (fluxes, occupations)); then, classes in
    ascending order of their smallest label index, rng.multinomial(n_C, q) over the strings of the class in ascending key
    order, q_s = |A(s)|^2 / sum |A|^2, A(s) = sum_{b in C} psi_b <s|enc(b)>."""
    codec = get_codec(name, Lx)
    psi = np.asarray(psi, dtype=np.complex128)
    if psi.shape != (codec.basis.dim,):
        raise ValueError(f"psi must be a vector of the {codec.basis.dim} labels of the 2x{Lx} basis, got shape {psi.shape}")
    p = np.abs(psi) ** 2
    tot = float(p.sum())
    if not np.isfinite(tot) or abs(tot - 1.0) > TOL_NORM:
        raise ValueError(f"psi is not normalised: sum |psi|^2 = {tot!r} (tolerance {TOL_NORM})")
    draws = rng.multinomial(int(shots), p / tot)
    nz = np.nonzero(draws)[0]
    if codec.unit:
        return {int(codec.encode(int(k))[0][0]): int(draws[k]) for k in nz}
    class_of, members = _classes(Lx)
    n_c = np.bincount(class_of[nz], weights=draws[nz], minlength=len(members)).astype(np.int64)
    out: dict = {}
    for c in np.nonzero(n_c)[0]:
        keys, T = _class_table(Lx, int(c))
        w = p[members[c]].sum()
        pr = np.abs(T @ psi[members[c]]) ** 2
        if abs(pr.sum() - w) > 1e-9 * max(w, 1e-300) + 1e-14:
            raise AssertionError(f"class {int(c)}: sum_s |A(s)|^2 = {pr.sum()} differs from the label weight {w}")
        d = rng.multinomial(int(n_c[c]), pr / pr.sum())
        for i in np.nonzero(d)[0]:
            out[int(keys[i])] = int(d[i])
    return out


def subspace(name: str, Lx: int, counts: dict, twoB: int, refs):
    """(np.ndarray[int64] ascending, info): decoded labels union references; info = {"shots", "accepted",
    "rejected": {reason: shots}, "strings"}."""
    raise NotImplementedError("fenc.skqd_run.subspace: plan 003 step 5.3")


def solve(Lx: int, g2: float, twoB: int, indices, m=None) -> dict:
    """Ritz energy and certificates of the sector Hamiltonian restricted to `indices` (plan 003 section 4.2)."""
    raise NotImplementedError("fenc.skqd_run.solve: plan 003 step 5.3")


def run_cell(name: str, Lx: int, g2: float, twoB: int, shots: int, seed: int, m=None, keep: bool = False) -> dict:
    """solve(...) of the merged sample plus bookkeeping; keep=True adds "indices"."""
    raise NotImplementedError("fenc.skqd_run.run_cell: plan 003 step 5.4")
