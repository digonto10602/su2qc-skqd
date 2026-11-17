"""M5 -- noiseless SKQD comparison (plan 003 section 4.2, METHODS section 11); signatures fixed with the m5 tests.
Steps 5.2-5.4: circuit_rng, sample, subspace, solve (dense and sparse routes) and run_cell."""
from __future__ import annotations

import functools
import hashlib

import numpy as np
import scipy.linalg as sla
import scipy.sparse.linalg as spl

from . import ks
from .codecs import Reject, get_codec
from .params import KMAX, SEED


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
    "rejected": {reason: shots}, "strings"}.  Every measured string is decoded with codec.decode(key, twoB) (twelve: the
    overlap rule, every label with non-zero overlap); a rejected string adds its shots to rejected[reason] and nothing to B."""
    codec = get_codec(name, Lx)
    idx = set(int(r) for r in refs)
    rejected = {r: 0 for r in codec.reasons}
    accepted = 0
    for key, n in counts.items():
        try:
            d = codec.decode(int(key), int(twoB))
        except Reject as e:
            rejected[str(e)] += int(n)
            continue
        accepted += int(n)
        idx.update(int(i) for i in d.indices)
    info = {"shots": int(sum(int(n) for n in counts.values())), "accepted": int(accepted), "rejected": rejected,
            "strings": int(len(counts))}
    return np.array(sorted(idx), dtype=np.int64), info


def indices_sha256(indices) -> str:
    """sha256 of the ascending, de-duplicated indices as little-endian int64 bytes."""
    return hashlib.sha256(np.asarray(sorted(set(int(i) for i in indices)), dtype="<i8").tobytes()).hexdigest()


@functools.lru_cache(maxsize=4)
def _H(Lx: int, g2: float, m: float):
    return ks.model(Lx).H(g2, m)


DEGENERATE_TOL = 1e-8             # relative gap below which the lowest Ritz value counts as degenerate
DENSE_MAX = ks.DENSE_MAX          # |B| above this: sparse route (the package's own switch for exact references, 4000)
DEGENERATE_DENSE_MAX = 6000       # largest block the dense-degenerate fallback of the sparse route will diagonalise (8 n^2 bytes, O(n^3) s)
SPARSE_TOL = 1e-12                # ARPACK tolerance of the sparse route (the stopping residual; plan 003 T19 asks 1e-10 / 1e-8)


def _is_degenerate(w) -> bool:
    return len(w) > 1 and w[1] - w[0] <= DEGENERATE_TOL * max(1.0, abs(w[0]))


def _lowest_two(hb: np.ndarray):
    """(w[:2], v[:, 0], degenerate) of the Hermitian matrix hb: the two lowest eigenvalues and the lowest eigenvector.

    Normal route: LAPACK ?evr with subset_by_index = [0, 1] -- the same eigenpairs as the full `eigh`, found without the O(n^3)
    full solve (E_R, the second Ritz value alpha of the Kato-Temple interval and psi_R are all that is used).
    If the two lowest values coincide (relative gap <= DEGENERATE_TOL: e.g. a subspace made of symmetry-related references),
    psi_R is not unique and r_H depends on the vector chosen inside the eigenspace; the package's own choice
    (skqd.skqd.ritz: numpy.linalg.eigh, column 0) is then used, so that r_H is the package's number.  Such blocks are tiny."""
    n = hb.shape[0]
    if n == 1:
        return np.array([float(np.real(hb[0, 0]))]), np.ones(1, dtype=hb.dtype), False
    w, v = sla.eigh(hb, subset_by_index=[0, 1], driver="evr", check_finite=False)
    if _is_degenerate(w):
        wf, vf = np.linalg.eigh(hb)
        return wf[:2], vf[:, 0], True
    return w, v[:, 0], False


def _lowest_two_sparse(hb):
    """Same triple for a sparse Hermitian block: ARPACK eigsh(k=2, which="SA", tol=SPARSE_TOL) with the fixed start vector
    v0 = default_rng(SEED).standard_normal(n) (as fenc.ks; deterministic at a fixed thread count).  If the two lowest values
    are degenerate the eigenvector is not unique and ARPACK's pick differs from the package convention (numpy.linalg.eigh,
    column 0), so the block is diagonalised densely (route "dense-degenerate"; refused with a ValueError above DEGENERATE_DENSE_MAX = 6000 states)."""
    n = hb.shape[0]
    v0 = np.random.default_rng(SEED).standard_normal(n)
    w, v = spl.eigsh(hb, k=2, which="SA", tol=SPARSE_TOL, v0=v0, ncv=min(n, 40))
    o = np.argsort(w)
    w, v = w[o], v[:, o]
    if _is_degenerate(w):
        if n > DEGENERATE_DENSE_MAX:
            raise ValueError(f"the two lowest Ritz values of a block of {n} states coincide (gap {w[1] - w[0]:.2e}): the package "
                             f"convention (numpy.linalg.eigh column 0) needs a dense diagonalisation, refused above "
                             f"{DEGENERATE_DENSE_MAX} states (O(n^3) time, 8 n^2 bytes per copy); the Ritz vector is not unique")
        wf, vf = np.linalg.eigh(hb.toarray())
        return wf[:2], vf[:, 0], True
    return w, v[:, 0], False


def solve(Lx: int, g2: float, twoB: int, indices, m=None, route=None) -> dict:
    """Ritz energy and certificates of the sector Hamiltonian restricted to `indices` (plan 003 section 4.2), dense route.

    E_R = lowest eigenvalue of P_B H P_B, psi_R its eigenvector, r_H = ||(H - E_R) psi_R|| with the exact H; E_0, E_1 and the
    ground state come from fenc.ks (exact reference).  Keys: ER, E0, E1, error = ER - E0, size, dim, recall, captured_weight,
    false_positives, exact_support_size (support metrics of skqd.skqd.support_metrics, eps = 1e-3), rH, weinstein = [ER - rH, ER],
    kato_temple = [ER - rH^2 / (alpha - ER), ER] with alpha = second Ritz value (None if alpha - ER <= 1e-6, package rule),
    kato_temple_exact_E1 (same with alpha = E1, None if E1 - ER <= 1e-6), variational_ok (ER >= E0 - 1e-10),
    weinstein_contains_E0 (ER - rH <= E0 + 1e-10), gap_assumption_holds (rH < E1 - ER), indices_sha256, route.
    route=None chooses by size: |B| <= DENSE_MAX (4000) dense, larger sparse (ARPACK, seeded v0); "dense" / "sparse" force one.
    The output key "route" is "dense", "sparse", or "dense-degenerate" (the two lowest Ritz values coincide: numpy.linalg.eigh
    column 0 is used, as skqd.skqd.ritz; on the sparse route this means a dense diagonalisation of that block).
    ValueError for an index outside the sector (or outside the basis) and for an empty set."""
    from skqd.skqd import support_metrics

    Lx, twoB = int(Lx), int(twoB)
    mm = ks._mass(g2, m)
    M = ks.model(Lx)
    idx = np.asarray(sorted(set(int(i) for i in indices)), dtype=np.int64)
    if len(idx) == 0:
        raise ValueError("solve needs at least one index")
    if idx[0] < 0 or idx[-1] >= M.basis.dim:
        raise ValueError(f"index outside the 2x{Lx} basis (0..{M.basis.dim - 1})")
    if not np.all(M.basis.twoB[idx] == twoB):
        raise ValueError(f"indices outside the sector 2B = {twoB}")
    H = _H(Lx, float(g2), float(mm))
    ref = ks._reference(Lx, float(g2), twoB, float(mm))
    if route not in (None, "dense", "sparse"):
        raise ValueError(f"route must be None, 'dense' or 'sparse', got {route!r}")
    use_sparse = (len(idx) > DENSE_MAX) if route is None else route == "sparse"
    hs = H[idx][:, idx]
    if np.iscomplexobj(hs.data) and not np.any(hs.data.imag):
        hs = hs.real.tocsr()                                            # a real symmetric block: half the memory, same spectrum
    hs = ((hs + hs.conj().T) / 2).tocsr()
    if use_sparse:
        w, v0, degenerate = _lowest_two_sparse(hs)
        used = "dense-degenerate" if degenerate else "sparse"
    else:
        w, v0, degenerate = _lowest_two(hs.toarray())
        used = "dense-degenerate" if degenerate else "dense"
    ER = float(w[0])
    psi = np.zeros(M.basis.dim, dtype=complex)
    psi[idx] = v0
    rH = float(np.linalg.norm(H @ psi - ER * psi))
    E0, E1 = float(ref.energies[0]), float(ref.energies[1])
    prob = np.zeros(M.basis.dim)
    prob[ref.indices] = np.abs(ref.ground) ** 2
    met = support_metrics(idx, prob, 1e-3)
    alpha = float(w[1]) if len(w) > 1 else float("inf")
    kt = [ER - rH ** 2 / (alpha - ER), ER] if alpha - ER > 1e-6 else None
    kt1 = [ER - rH ** 2 / (E1 - ER), ER] if E1 - ER > 1e-6 else None
    return {"ER": ER, "E0": E0, "E1": E1, "error": ER - E0, "size": int(len(idx)), "dim": int(ref.dim),
            "recall": float(met["recall"]), "captured_weight": float(met["captured_weight"]),
            "false_positives": int(met["false_positives"]), "exact_support_size": int(met["exact_support_size"]),
            "rH": rH, "weinstein": [ER - rH, ER], "kato_temple": kt, "kato_temple_exact_E1": kt1,
            "variational_ok": bool(ER >= E0 - 1e-10), "weinstein_contains_E0": bool(ER - rH <= E0 + 1e-10),
            "gap_assumption_holds": bool(rH < E1 - ER), "indices_sha256": indices_sha256(idx), "route": used}


@functools.lru_cache(maxsize=4)
def _states(Lx: int, g2: float, twoB: int, m: float):
    """(refs, [state of circuit c]) with c = 4 i + (k - 1): references in the order of skqd.krylov.references, k = 1..KMAX."""
    refs, states = ks.coarse_states(Lx, g2, twoB, m, KMAX)
    return [int(r) for r in refs], [states[(r, k)] for r in refs for k in range(1, KMAX + 1)]


def run_cell(name: str, Lx: int, g2: float, twoB: int, shots: int, seed: int, m=None, keep: bool = False) -> dict:
    """One cell of the grid (plan 003 sections 3.2, 4.2): every circuit c = 4 i + (k - 1) (reference i, coarse step k = 1..4) is
    sampled with `sample(name, Lx, state_c, shots, circuit_rng(seed, shots, c))`; the counts of all circuits are merged, then
    `subspace` (decoded labels + references), then `solve`.  Returns solve's dict plus name, Lx, g2, m, twoB, shots, seed,
    n_circuits, shots_total, accepted, rejected {reason: shots}, strings (distinct strings of the merged counts); keep=True adds
    "indices" (np.ndarray int64); without keep the dict is JSON-serialisable."""
    Lx, twoB, shots, seed = int(Lx), int(twoB), int(shots), int(seed)
    mm = ks._mass(g2, m)
    refs, states = _states(Lx, float(g2), twoB, float(mm))
    counts: dict = {}
    for c, psi in enumerate(states):
        for key, n in sample(name, Lx, psi, shots, circuit_rng(seed, shots, c)).items():
            counts[key] = counts.get(key, 0) + n
    idx, info = subspace(name, Lx, counts, twoB, refs)
    out = solve(Lx, g2, twoB, idx, m=mm)
    out.update({"name": name, "Lx": Lx, "g2": float(g2), "m": float(mm), "twoB": twoB, "shots": shots, "seed": seed,
                "n_circuits": len(states), "shots_total": int(info["shots"]), "accepted": int(info["accepted"]),
                "rejected": info["rejected"], "strings": int(info["strings"])})
    if keep:
        out["indices"] = idx
    return out
