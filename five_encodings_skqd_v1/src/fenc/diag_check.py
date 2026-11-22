"""Diagonal-term compression check (prompts/006; METHODS section 15): targets, exactness, cost and the rotation lower bounds.

Words: the *diagonal term* is exp(-i theta H_diag), H_diag = m M + g^2/2 E (the `diag` group of `fenc.ks.groups`); a *code word* is a bit string of the
register that occurs in a physical basis state of the sectors 2B = 0, 2 (`twelve`: every string in the support of |enc(b)>, `codecs.twelve`; `spinnet`:
the one string of b); a *pattern* (METHODS section 8) is what a code word shows on the data wires of a circuit.

  codewords(enc, Lx)                     every (code word, basis index) pair of both sectors (int64 arrays), cached
  target(enc, Lx, wires, theta, g2, m)   (patterns, amps): the distinct patterns of the code words on `wires` (integer bit i = wire i) and
                                         exp(-i theta H_bb) for each; ValueError if H_bb is not a function of the pattern (no circuit on these wires
                                         can then be the term).  Pattern complete by construction: projected from every code word of both sectors.
  exactness(tc, enc, Lx, theta, g2, m)   {"error", "slack", "n_patterns"} of a TermCircuit by `fenc.compress.evaluate.target_error` (one global phase
                                         over BOTH sectors; distance + exact dirty-ancilla norm + pruning bound)
  cost(tc)                               {"cx", "n_rot", "t_fixed", "T", "depth", "wires"}: `fenc.angles.count` (T at eps = 1e-6) + level-0 depth
  skeleton(tc)                           the entangling skeleton: (gate, wires) of every multi-qubit instruction as emitted (the evaluator's rule)
  gate_violations(tc)                    the vendored loop gate-set check (`su2plaq.compress.evaluate._gate_violations`)
  general(enc, Lx, theta, g2, m)         the circuit of variant "general" (= the diagonal of variant "m7" for twelve and spinnet)
  twelve_relations(Lx)                   the real-linear relations of the register bits on the code words, checked against the vertex G^z relations
  min_support_enum / min_support_milp    minimum support of an affine coset h + null(X) (the rotation lower bounds of METHODS section 15)
  spinnet_bound(Lx, dictionary)          that bound for the spin-network diagonal over a parity dictionary ("local" or "all")

Nothing here stores a number: every value is computed from the package model, the codecs and the circuits.
"""
from __future__ import annotations

import functools
import itertools
import types

import numpy as np

from . import angles, counts, ks, terms
from .codecs import get_codec

ENCODINGS = ("twelve", "spinnet")
SECTORS = (0, 2)
TOL = 1e-10                         # exactness tolerance (the loop's evaluator, `fenc.compress.tasks.TOL`)
EPS_T = angles.EPS_T
TOL_FUNC = 1e-12                    # H_bb must agree to this on every code word that shows the same pattern


# ------------------------------------------------------------------------------------------------ code words and targets
@functools.lru_cache(maxsize=None)
def codewords(enc: str, Lx: int):
    """(keys int64[P], labels int64[P]): every pair (code word, basis index) of the sectors 2B = 0, 2 -- for `twelve` all bit strings with a non-zero
    amplitude in |enc(b)> (`TwelveCodec.encode`), for `spinnet` the code word of b."""
    if enc not in ENCODINGS:
        raise ValueError(f"unknown encoding {enc!r}; use one of {ENCODINGS}")
    M = ks.model(int(Lx))
    codec = get_codec(enc, int(Lx))
    keys, labels = [], []
    for t in SECTORS:
        for k in M.basis.sector(t):
            kk, _aa = codec.encode(int(k))
            keys.append(np.asarray(kk, dtype=np.int64))
            labels.append(np.full(len(kk), int(k), dtype=np.int64))
    return np.concatenate(keys), np.concatenate(labels)


def h_diag(Lx: int, g2: float, m: float) -> np.ndarray:
    """H_bb of the `diag` group of `fenc.ks.groups(Lx, g2, m)` on the whole basis (real; the group is diagonal, checked)."""
    H = ks.groups(int(Lx), float(g2), float(m))[ks.group_names(int(Lx)).index("diag")]
    import scipy.sparse as sp

    off = H - sp.diags(H.diagonal())
    if off.nnz and np.abs(off.data).max() > 0:
        raise AssertionError("the diag group is not diagonal")
    d = np.asarray(H.diagonal())
    if np.abs(d.imag).max() > 0:
        raise AssertionError("the diag group is not real")
    return d.real.astype(float)


@functools.lru_cache(maxsize=64)
def _patterns(enc: str, Lx: int, wires: tuple):
    """(unique patterns int64[U], inverse int64[P]) of the code words on `wires` (bit i of a pattern = register qubit wires[i])."""
    keys, _ = codewords(enc, Lx)
    loc = np.zeros(len(keys), dtype=np.int64)
    for i, q in enumerate(wires):
        loc |= ((keys >> int(q)) & 1) << i
    u, inv = np.unique(loc, return_inverse=True)
    return u, np.asarray(inv).ravel()


def patterns(enc: str, Lx: int, wires) -> np.ndarray:
    """The distinct patterns of the code words of both sectors on `wires` (sorted int64)."""
    return _patterns(enc, int(Lx), tuple(int(q) for q in wires))[0]


def pattern_energies(enc: str, Lx: int, wires, g2: float, m: float):
    """(patterns, H per pattern): ValueError if two code words with the same pattern have different H_bb (beyond TOL_FUNC)."""
    wires = tuple(int(q) for q in wires)
    u, inv = _patterns(enc, int(Lx), wires)
    _, labels = codewords(enc, int(Lx))
    hb = h_diag(Lx, g2, m)[labels]
    hp = np.full(len(u), np.nan)
    hp[inv] = hb
    dev = np.abs(hb - hp[inv]).max() if len(hb) else 0.0
    if dev > TOL_FUNC:
        raise ValueError(f"H_bb is not a function of the pattern on wires {list(wires)} (deviation {dev:.3g})")
    return u, hp


def target(enc: str, Lx: int, wires, theta: float, g2: float, m: float):
    """(patterns, amps) with amps = exp(-i theta H_bb(pattern)); see the module docstring."""
    u, hp = pattern_energies(enc, Lx, wires, g2, m)
    return u, np.exp(-1j * float(theta) * hp)


def exactness(tc, enc: str, Lx: int, theta: float, g2: float, m: float) -> dict:
    """Error of the TermCircuit `tc` against exp(-i theta H_diag) on every pattern of both sectors, ONE global phase (`evaluate.target_error`)."""
    from .compress.evaluate import target_error

    pats, amps = target(enc, Lx, tc.qubits, theta, g2, m)
    err, slack = target_error(tc.circuit, len(tc.qubits), pats, pats, amps)
    return {"error": float(err), "slack": float(slack), "n_patterns": int(len(pats))}


# ------------------------------------------------------------------------------------------------ cost, skeleton, gate set
def cost(tc) -> dict:
    """CX, rotations, fixed T, T(1e-6) (`fenc.angles.count`, the study's counting), level-0 depth and wire count of a TermCircuit."""
    c = angles.count(tc)
    lg = counts.logical(tc.circuit)
    return {"cx": int(c["cx"]), "n_rot": int(c["n_rot"]), "t_fixed": int(c["t_fixed"]), "T": int(c["T"]), "depth": int(lg["depth"]),
            "wires": int(tc.circuit.num_qubits)}


def skeleton(tc) -> list:
    """(gate name, wires) of every multi-qubit instruction of the circuit as emitted -- the evaluator's entangling skeleton."""
    qc = tc.circuit
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data if len(i.qubits) >= 2]


def gate_violations(tc) -> list:
    """Names of instructions outside the loop's gate set (`compress/specs/*.md`: basic gates and macros), [] if none."""
    from . import paths

    paths.ensure()
    from su2plaq.compress.evaluate import _gate_violations

    return list(_gate_violations(tc.circuit))


def general(enc: str, Lx: int, theta: float, g2: float, m: float):
    """The diagonal of variant "general" (the m7 diagonal of twelve and spinnet is this circuit gate for gate, `fenc.angles.classify`)."""
    return terms.build_term(enc, int(Lx), "diag", 0, float(theta), float(g2), float(m), "general")


# ------------------------------------------------------------------------------------------------ minimum support (rotation lower bounds)
def null_basis(X: np.ndarray, tol: float = 1e-9) -> np.ndarray:
    """Orthonormal basis (columns) of {v : X v = 0} from the SVD of the distinct rows of X."""
    U = np.unique(np.asarray(X, dtype=float), axis=0)
    _, s, vt = np.linalg.svd(U, full_matrices=True)
    r = int((s > tol * max(1.0, s[0] if len(s) else 1.0)).sum())
    return vt[r:].T


def _support(v, tol=1e-9):
    return int((np.abs(v) > tol).sum())


def min_support_enum(h: np.ndarray, N: np.ndarray, skip=(), tol: float = 1e-9) -> dict:
    """Exact minimum of |supp(h + N t)| over t (coordinates in `skip` are not counted, e.g. the constant column), by enumerating every set K of d = dim
    coordinates with an invertible block N_K and solving (h + N t)_K = 0: an optimum is always of this form (moving t inside the solution set of the zeros of
    an optimum would zero a further coordinate).  Returns {"min", "n_sets", "general"} (general = |supp h|)."""
    h = np.asarray(h, dtype=float)
    N = np.asarray(N, dtype=float)
    keep = np.array([j for j in range(len(h)) if j not in set(skip)], dtype=np.int64)
    d = N.shape[1]
    gen = _support(h[keep], tol)
    if d == 0:
        return {"min": gen, "n_sets": 0, "general": gen}
    cand = [int(j) for j in keep if np.abs(N[j]).max() > tol]
    best, n_sets = gen, 0
    combs = itertools.combinations(cand, d)
    while True:
        chunk = np.array(list(itertools.islice(combs, 200000)), dtype=np.int64)
        if not len(chunk):
            break
        A = N[chunk]
        ok = np.abs(np.linalg.det(A)) > 1e-9
        chunk, A = chunk[ok], A[ok]
        n_sets += len(chunk)
        if not len(chunk):
            continue
        t = np.linalg.solve(A, -h[chunk][:, :, None])[:, :, 0]
        Z = h[None, :] + t @ N.T
        nz = (np.abs(Z[:, keep]) > tol).sum(axis=1)
        best = min(best, int(nz.min()))
    return {"min": int(best), "n_sets": int(n_sets), "general": gen}


def min_support_milp(X: np.ndarray, y: np.ndarray, bound: float = 64.0, time_limit: float = 300.0) -> dict:
    """Minimum number of non-zero coefficients w_j (column 0 = the constant, not counted) with X w = y, |w_j| <= bound, by a mixed-integer program
    (scipy.optimize.milp / HiGHS, binary indicator per coefficient).  The rows are reduced to a set that spans the row space of [X | y] first.
    Returns {"min", "status", "mip_gap", "n_cols", "n_rows"}; "min" is None unless HiGHS proves optimality."""
    from scipy.optimize import Bounds, LinearConstraint, milp

    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    A = np.column_stack([X, y])
    U, idx = np.unique(A, axis=0, return_index=True)
    # greedy independent rows
    rows, basis = [], np.zeros((0, A.shape[1]))
    for i in np.argsort(idx):
        r = U[i]
        if np.linalg.matrix_rank(np.vstack([basis, r])) > len(basis):
            basis = np.vstack([basis, r])
            rows.append(r)
    R = np.array(rows)
    Xr, yr = R[:, :-1], R[:, -1]
    n = X.shape[1]
    # variables: w (n), z (n - 1) binaries for the non-constant columns
    c = np.concatenate([np.zeros(n), np.ones(n - 1)])
    cons = [LinearConstraint(np.hstack([Xr, np.zeros((len(Xr), n - 1))]), yr, yr)]
    G = np.zeros((2 * (n - 1), 2 * n - 1))
    for j in range(1, n):
        G[2 * (j - 1), j] = 1.0
        G[2 * (j - 1), n + j - 1] = -bound
        G[2 * (j - 1) + 1, j] = -1.0
        G[2 * (j - 1) + 1, n + j - 1] = -bound
    cons.append(LinearConstraint(G, -np.inf, 0.0))
    lb = np.concatenate([np.full(n, -bound), np.zeros(n - 1)])
    ub = np.concatenate([np.full(n, bound), np.ones(n - 1)])
    integrality = np.concatenate([np.zeros(n), np.ones(n - 1)])
    res = milp(c, constraints=cons, bounds=Bounds(lb, ub), integrality=integrality,
               options={"time_limit": float(time_limit), "mip_rel_gap": 0.0, "disp": False})
    opt = res.status == 0
    val = int(round(res.fun)) if res.x is not None else None
    return {"min": val if opt else None, "best_found": val, "status": int(res.status), "message": str(res.message),
            "mip_gap": float(getattr(res, "mip_gap", float("nan")) or 0.0), "n_cols": int(n - 1), "n_rows": int(len(Xr))}


# ------------------------------------------------------------------------------------------------ twelve: relations and the bound
def twelve_relations(Lx: int) -> dict:
    """The real-linear relations of the register bits on the code words of both sectors (null space of [1, bits]), compared with the vertex relations
    G^z_x = 0 of METHODS section 4: G^z_x = sum_out (b_{q_m} - 1/2) j - sum_in (b_{q_m'} - 1/2) j + (n_0 - n_1)/2 with j = q_j / 2 and b q_j = b on the
    code words.  Returns {"null_dim", "n_vertex_relations", "span_equal", "private_end_bits", "max_violation"}."""
    codec = get_codec("twelve", int(Lx))
    keys, _ = codewords("twelve", int(Lx))
    n = codec.n_qubits
    U = np.unique(keys)
    B = ((U[:, None] >> np.arange(n)) & 1).astype(float)
    X = np.column_stack([np.ones(len(U)), B])
    N = null_basis(X)
    rel = []
    lay = codec.layout()
    owner = {}
    for x in range(codec.n_sites):
        r = np.zeros(n + 1)
        for l, role in codec.ends[x]:
            qj = lay["links"][l]["qj"]
            end = lay["links"][l]["qm"] if role == "out" else lay["links"][l]["qmp"]
            sgn = 1.0 if role == "out" else -1.0
            r[1 + end] += sgn * 0.5
            r[1 + qj] -= sgn * 0.25
            owner.setdefault(end, set()).add(x)
        m0, m1 = lay["sites"][x]["modes"]
        r[1 + m0] += 0.5
        r[1 + m1] -= 0.5
        rel.append(r)
    R = np.array(rel).T
    viol = float(np.abs(X @ R).max())
    rk = np.linalg.matrix_rank(np.hstack([N, R]), tol=1e-9)
    return {"null_dim": int(N.shape[1]), "n_vertex_relations": int(R.shape[1]), "span_equal": bool(rk == N.shape[1] == R.shape[1]),
            "private_end_bits": bool(all(len(v) == 1 for v in owner.values())), "max_violation": viol,
            "N": N, "R": R, "X": X}


def twelve_bound(Lx: int, g2: float, m: float, enumerate_sets: bool = True) -> dict:
    """Rotation lower bound of a 0-CX twelve diagonal: minimum support of h' + null([1, bits]) on the code words, with h' the coefficient vector of the
    general circuit (m s_x on the mode qubits, 3 g^2 / 8 on q_j).  enumerate_sets: exact enumeration (2x2, 2x3); otherwise only the premises of the
    proof of METHODS section 15 are checked (relations = vertex relations, end bits private)."""
    rel = twelve_relations(Lx)
    codec = get_codec("twelve", int(Lx))
    n = codec.n_qubits
    h = np.zeros(n + 1)
    for x in range(codec.n_sites):
        s = 1.0 if codec.lat.parity(x) == 0 else -1.0
        for q in codec.layout()["sites"][x]["modes"]:
            h[1 + q] = float(m) * s
    for l in range(codec.n_links):
        h[1 + 3 * l + 2] = 3.0 * float(g2) / 8.0
    out = {k: v for k, v in rel.items() if k not in ("N", "R", "X")}
    out["general_support"] = _support(h[1:])
    out["ratio_ok"] = bool(abs(3.0 * float(g2) / 8.0 - 0.5 * float(m)) > 1e-12)   # the proof needs q_j coefficient != m / 2 (METHODS section 15)
    if enumerate_sets:
        out["enum"] = min_support_enum(h, rel["N"], skip=(0,))
    return out


# ------------------------------------------------------------------------------------------------ spinnet: parity dictionaries and the bound
def spinnet_terms(Lx: int, g2: float, m: float):
    """The phase polynomial of the spin-network diagonal used by the compressed builders (METHODS section 15): {parity (sorted wire tuple): coefficient}
    with H_bb = sum coefficient * parity on every code word: corner x: m s_x (f_x + 2 b_x), f_x = XOR of its link bits; 3-valent x: m s_x (b_x + p_x),
    p_x = XOR of b_x and its link bits; link l: 3 g^2 / 8 q_l."""
    codec = get_codec("spinnet", int(Lx))
    lat = ks.model(int(Lx)).lat
    poly = {}

    def add(S, c):
        S = tuple(sorted(int(q) for q in S))
        poly[S] = poly.get(S, 0.0) + float(c)

    for x in range(lat.n_sites):
        s = 1.0 if lat.parity(x) == 0 else -1.0
        L = [int(q) for q in codec.dedup.link_qubits(x)]
        b = int(codec.dedup.vertex_qubit(x))
        if len(L) == 2:
            add(L, float(m) * s)
            add([b], 2.0 * float(m) * s)
        else:
            add([b], float(m) * s)
            add(L + [b], float(m) * s)
    for l in range(lat.n_links):
        add([l], 3.0 * float(g2) / 8.0)
    return poly


def spinnet_bound(Lx: int, g2: float, m: float, dictionary: str = "local", time_limit: float = 300.0) -> dict:
    """Minimum number of parity terms (rotations of a CX + phase circuit without ancillas) whose sum equals H_bb up to a constant on the code words of
    both sectors.  dictionary "local": every parity of a subset of {b_x} + links of x, for every vertex x (contains the terms of the general circuit);
    "all": every non-empty parity of the register (2^n - 1 columns).  Exact enumeration when C(columns, null dim) <= 2e6, else the MILP."""
    codec = get_codec("spinnet", int(Lx))
    lat = ks.model(int(Lx)).lat
    keys, labels = codewords("spinnet", int(Lx))
    n = codec.n_qubits
    B = ((keys[:, None] >> np.arange(n)) & 1).astype(np.int64)
    if dictionary == "local":
        sets = set()
        for x in range(lat.n_sites):
            w = sorted([int(q) for q in codec.dedup.link_qubits(x)] + [int(codec.dedup.vertex_qubit(x))])
            for k in range(1, len(w) + 1):
                sets.update(itertools.combinations(w, k))
        sets = sorted(sets, key=lambda S: (len(S), S))
    elif dictionary == "all":
        sets = [tuple(q for q in range(n) if (S >> q) & 1) for S in range(1, 1 << n)]
    else:
        raise ValueError(f"unknown dictionary {dictionary!r}")
    X = np.column_stack([np.ones(len(keys))] + [B[:, list(S)].sum(axis=1) % 2 for S in sets]).astype(float)
    y = h_diag(Lx, g2, m)[labels]
    poly = spinnet_terms(Lx, g2, m)
    col = {S: j + 1 for j, S in enumerate(sets)}
    out = {"dictionary": dictionary, "n_columns": len(sets), "general_terms": None}
    if all(S in col for S in poly):
        h = np.zeros(len(sets) + 1)
        for S, c in poly.items():
            h[col[S]] += c
        resid = X @ h - y
        h[0] = -float(np.mean(resid))
        if np.abs(X @ h - y).max() > 1e-9:
            raise AssertionError("the phase polynomial of spinnet_terms does not reproduce H_bb on the code words")
        out["general_terms"] = _support(h[1:])
        N = null_basis(X)
        out["null_dim"] = int(N.shape[1])
        from math import comb

        ncand = sum(1 for j in range(1, len(h)) if np.abs(N[j]).max() > 1e-9) if N.shape[1] else 0
        if N.shape[1] == 0 or comb(ncand, N.shape[1]) <= 2_000_000:
            out["method"] = "enumeration"
            out["result"] = min_support_enum(h, N, skip=(0,))
            out["min"] = out["result"]["min"]
            return out
    out["method"] = "milp"
    out["result"] = min_support_milp(X, y, time_limit=time_limit)
    out["min"] = out["result"]["min"]
    return out


__all__ = ["codewords", "target", "exactness", "cost", "skeleton", "gate_violations", "general", "patterns", "pattern_energies",
           "twelve_relations", "twelve_bound", "spinnet_terms", "spinnet_bound", "min_support_enum", "min_support_milp", "h_diag"]
