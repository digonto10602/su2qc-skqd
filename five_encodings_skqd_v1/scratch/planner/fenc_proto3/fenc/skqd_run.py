"""Prototype of plan 003 M5 (`fenc.skqd_run`): noiseless SKQD in one encoding.  NOT production code.

Conventions (plan 003 section 4.2, METHODS section 11):
  circuits of a cell   c = 4 * i_ref + (k - 1),  references in the order of skqd.krylov.references, k = 1..4
  circuit_rng          numpy.random.default_rng([seed, shots, c])
  sample               FIRST draw of the generator: draws = rng.multinomial(shots, p), p = |psi|^2 / sum (label basis, index
                       order) -- identical to skqd.krylov.sample_counts.  Unit codecs: the codeword of each drawn label.
                       twelve: the class counts n_C = sum_{b in C} draws[b] (C = (fluxes, occupations)); then, classes in
                       ascending order of their smallest label index, rng.multinomial(n_C, |A(s)|^2 / sum) over the strings
                       of the class in ascending key order, A(s) = sum_{b in C} psi_b <s|enc(b)>.
"""
from __future__ import annotations

import functools
import hashlib

import numpy as np

from . import ks
from .codecs import Reject, get_codec
from .params import KMAX

TOL_NORM = 1e-9


def circuit_rng(seed: int, shots: int, c: int):
    return np.random.default_rng([int(seed), int(shots), int(c)])


@functools.lru_cache(maxsize=None)
def _classes(Lx: int):
    """(class_of[dim], first[label index of the smallest member per class], members list) with classes numbered in
    ascending order of their smallest member."""
    basis = ks.model(Lx).basis
    cls, members = {}, []
    class_of = np.zeros(basis.dim, dtype=np.int64)
    for k, (j2, n, _io) in enumerate(basis.labels):
        c = cls.setdefault((j2, n), len(cls))
        if c == len(members):
            members.append([])
        members[c].append(k)
        class_of[k] = c
    return class_of, [np.asarray(m, dtype=np.int64) for m in members]


@functools.lru_cache(maxsize=200000)
def _class_table(Lx: int, c: int):
    """(keys ascending, T[n_strings, n_members]) with T[s, i] = <s|enc(b_i)>, b_i the members of class c."""
    codec = get_codec("twelve", Lx)
    _, members = _classes(Lx)
    enc = [codec.encode(int(b)) for b in members[c]]
    keys = np.unique(np.concatenate([np.asarray(k, dtype=np.int64) for k, _ in enc]))
    T = np.zeros((len(keys), len(enc)))
    for i, (k, a) in enumerate(enc):
        T[np.searchsorted(keys, np.asarray(k, dtype=np.int64)), i] = np.real(a)
    return keys, T


def sample(name: str, Lx: int, psi, shots: int, rng) -> dict:
    codec = get_codec(name, Lx)
    psi = np.asarray(psi, dtype=np.complex128)
    if psi.shape != (codec.basis.dim,):
        raise ValueError("psi must be a vector in the label basis")
    p = np.abs(psi) ** 2
    tot = float(p.sum())
    if abs(tot - 1.0) > TOL_NORM:
        raise ValueError(f"psi is not normalised (norm^2 = {tot})")
    draws = rng.multinomial(int(shots), p / tot)
    nz = np.nonzero(draws)[0]
    if codec.unit:
        return {int(codec.encode(int(k))[0][0]): int(draws[k]) for k in nz}
    class_of, members = _classes(Lx)
    n_c = np.bincount(class_of[nz], weights=draws[nz], minlength=len(members)).astype(np.int64)
    out = {}
    for c in np.nonzero(n_c)[0]:
        keys, T = _class_table(Lx, int(c))
        pr = np.abs(T @ psi[members[c]]) ** 2
        d = rng.multinomial(int(n_c[c]), pr / pr.sum())
        for i in np.nonzero(d)[0]:
            out[int(keys[i])] = int(d[i])
    return out


def subspace(name: str, Lx: int, counts: dict, twoB: int, refs):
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
    info = {"shots": int(sum(counts.values())), "accepted": int(accepted), "rejected": rejected, "strings": int(len(counts))}
    return np.array(sorted(idx), dtype=np.int64), info


def indices_sha256(indices) -> str:
    return hashlib.sha256(np.asarray(sorted(int(i) for i in indices), dtype="<i8").tobytes()).hexdigest()


def solve(Lx: int, g2: float, twoB: int, indices, m=None) -> dict:
    from skqd.skqd import certify, ritz, support_metrics

    M = ks.model(Lx)
    mm = ks._mass(g2, m)
    H = _H(int(Lx), float(g2), float(mm))
    ref = ks._reference(int(Lx), float(g2), int(twoB), mm)
    indices = np.asarray(sorted(set(int(i) for i in indices)), dtype=np.int64)
    if not np.all(M.basis.twoB[indices] == int(twoB)):
        raise ValueError("indices outside the sector")
    res = ritz(H, indices)
    E0, E1 = float(ref.energies[0]), float(ref.energies[1])
    cert = certify(res, exact_E0=E0, exact_E1=E1)
    prob = np.zeros(M.basis.dim)
    prob[ref.indices] = np.abs(ref.ground) ** 2
    met = support_metrics(indices, prob, 1e-3)
    return {"ER": res.ER, "E0": E0, "E1": E1, "error": res.ER - E0, "size": int(len(indices)), "dim": int(ref.dim),
            "recall": met["recall"], "captured_weight": met["captured_weight"], "false_positives": met["false_positives"],
            "exact_support_size": met["exact_support_size"], "rH": res.rH, "weinstein": [res.ER - res.rH, res.ER],
            "kato_temple": None if cert.kato_temple is None else list(cert.kato_temple),
            "gap_assumption_holds": cert.gap_assumption_holds,
            "variational_ok": bool(res.ER >= E0 - 1e-10), "weinstein_contains_E0": bool(res.ER - res.rH <= E0 + 1e-10),
            "indices_sha256": indices_sha256(indices)}


@functools.lru_cache(maxsize=None)
def _H(Lx, g2, m):
    return ks.model(Lx).H(g2, m)


@functools.lru_cache(maxsize=8)
def _states(Lx, g2, twoB, m):
    refs, states = ks.coarse_states(Lx, g2, twoB, m, KMAX)
    return [int(r) for r in refs], [states[(r, k)] for r in refs for k in range(1, KMAX + 1)]


def run_cell(name: str, Lx: int, g2: float, twoB: int, shots: int, seed: int, m=None, keep: bool = False) -> dict:
    mm = ks._mass(g2, m)
    refs, states = _states(int(Lx), float(g2), int(twoB), float(mm))
    counts = {}
    for c, psi in enumerate(states):
        for key, n in sample(name, Lx, psi, shots, circuit_rng(seed, shots, c)).items():
            counts[key] = counts.get(key, 0) + n
    indices, info = subspace(name, Lx, counts, twoB, refs)
    out = solve(Lx, g2, twoB, indices, mm)
    out.update(name=name, Lx=int(Lx), g2=float(g2), m=float(mm), twoB=int(twoB), shots=int(shots), seed=int(seed),
               n_circuits=len(states), shots_total=info["shots"], accepted=info["accepted"], rejected=info["rejected"],
               strings=info["strings"], n_refs=len(refs))
    if keep:
        out["indices"] = indices
        out["counts"] = counts
    return out
