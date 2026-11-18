"""SUMMARY: r01 phase polynomial (affine in the LSH bits on the code words, plus one n_i XOR n_o parity between a CX pair at 2x2) with the CX orientation fixed from the structure (target column pinned to zero, one skeleton at every coupling incl. m = 0 and g^2 = 0), the rotation support recomputed from ctx (g^2, m) by exact integer Gauss-law relations, and among the minimal-support angle vectors (plus Clifford/T values on zeroed wires and single T toggles) the one with the lowest qiskit-gridsynth T count emitted
DISCOVERY: At the evaluator couplings the minimal-support representation is not unique (distinct angle vectors: 2x2 1 with the pinned CX target, 2x3 2, 2x4 32); their true T(1e-6) spans 750-752 at 2x3 and 1108-1126 at 2x4, and choosing by qiskit's gridsynth T count (which matches the evaluator's pygridsynth count for only about half of single angles) picked the true minimum in both, 2310 -> 2294 T.
DISCOVERY: The code-word relations are integer and mostly unimodular on the zeroing sets (2x4: 40256 of 42232 blocks with det 1, 1968 det 2, 8 det 4), so the equivalent angle vectors form a lattice: shifting a zeroed wire to k pi/4 moves the others by multiples of pi/4 (or pi/8 for det 2). Explicit t + rz(phi - pi/4) toggles would save another 14 T at the evaluator point with the exact count, invisible to the qiskit proxy.
"""
FAMILY = "F1"
PARENT = "001"

import itertools
import math
from fractions import Fraction

import numpy as np
from qiskit.synthesis import gridsynth_rz

_TOL = 1e-9
_LY = 2                      # ladder 2 x Lx: site index s = x1 * Ly + x2 (lattice convention of the study)
_EPS = 1e-6                  # epsilon of the cost key's T count
_QT = math.pi / 4
_NCAND = 64                  # minimal-support zeroing sets examined for the T count
_MAXK = 4096                 # Clifford/T value combinations per zeroing set
_CACHE = {}
_TCACHE = {}


# ----------------------------------------------------------------------------------------------- physics on the code words
def _physics(layout, B):
    """(M, E, pairs) on the code words (rows of the bit matrix B); as in r01-F1-001.
    M = sum_x (-1)^(x1+x2) (n_i + n_o);  E = (3/8) sum over site ends of the end flux, corner ends N_L = n_l + n_o (1 - n_i),
    N_R = n_l + n_i (1 - n_o), interior ends N_1 = lv1 + l12, N_2 = l12 + l2v.  pairs: (n_i, n_o) wires per site."""
    M = np.zeros(len(B))
    F = np.zeros(len(B))
    pairs = []
    for s in sorted(layout["sites"]):
        v = layout["sites"][s]
        q = v["qubits"]
        nl, ni, no = (B[:, q[k]] for k in ("n_l", "n_i", "n_o"))
        sign = 1 if ((s // _LY) + (s % _LY)) % 2 == 0 else -1
        M += sign * (ni + no)
        NL = nl + no * (1 - ni)
        NR = nl + ni * (1 - no)
        if v["kind"] == "corner":
            F += NL + NR
        else:
            l12, l2v, lv1 = (B[:, q[k]] for k in ("l12", "l2v", "lv1"))
            F += (lv1 + l12) + (l12 + l2v) + NR
        pairs.append((q["n_i"], q["n_o"]))
    return M, 0.375 * F, pairs


def _design(B, par):
    cols = [np.ones(len(B))] + [B[:, i].astype(float) for i in range(B.shape[1])]
    cols += [(B[:, a] ^ B[:, b]).astype(float) for a, b in par]
    return np.column_stack(cols)


def _exact(X, y):
    c = np.linalg.lstsq(X, y, rcond=None)[0]
    return c, float(np.abs(X @ c - y).max())


def _null(X):
    U = np.unique(X, axis=0)
    _, s, vt = np.linalg.svd(U, full_matrices=False)
    r = int((s > 1e-9 * max(1.0, s[0])).sum())
    return vt[r:].T                                     # (columns, d)


def _zeroings(N, C):
    """As in r01: for every d-subset of the free columns with an invertible block, C + N t vanishing on the subset."""
    d = N.shape[1]
    if d == 0:
        yield C[None]
        return
    free = [j for j in range(1, N.shape[0]) if np.abs(N[j]).max() > _TOL]
    combs = np.array(list(itertools.combinations(free, d)), dtype=np.int64)
    for lo in range(0, len(combs), 100000):
        cb = combs[lo:lo + 100000]
        A = N[cb]
        ok = np.abs(np.linalg.det(A)) > 1e-9
        cb, A = cb[ok], A[ok]
        if not len(cb):
            continue
        T = np.linalg.solve(A, -C[cb])
        yield C[None] + np.einsum("jd,mdk->mjk", N, T)


def _union_support(N, cM, cE):
    best = None
    for Z in _zeroings(N, np.stack([cM, cE], axis=1)):
        nz = (np.abs(Z[:, 1:, :]) > _TOL).any(axis=2).sum(axis=1)
        k = int(nz.min())
        best = k if best is None else min(best, k)
    return best


def _int_relations(X):
    """Exact integer basis R (columns, d) of the linear relations among the design columns on the code words (U R = 0 checked in
    integers), or None if the rationalisation fails."""
    U = np.unique(np.rint(X).astype(np.int64), axis=0)
    N = _null(U.astype(float))
    d = N.shape[1]
    if d == 0:
        return np.zeros((X.shape[1], 0), dtype=np.int64)
    A = N.T.copy()
    r = 0
    for c in range(A.shape[1]):
        if r == d:
            break
        p = r + int(np.argmax(np.abs(A[r:, c])))
        if abs(A[p, c]) < 1e-8:
            continue
        A[[r, p]] = A[[p, r]]
        A[r] = A[r] / A[r, c]
        for i in range(d):
            if i != r:
                A[i] = A[i] - A[i, c] * A[r]
        r += 1
    rows = []
    for i in range(d):
        fr = [Fraction(float(v)).limit_denominator(64) for v in A[i]]
        L = 1
        for f in fr:
            L = L * f.denominator // math.gcd(L, f.denominator)
        rows.append([int(f * L) for f in fr])
    R = np.array(rows, dtype=np.int64).T
    if np.any(U @ R != 0) or np.linalg.matrix_rank(R.astype(float)) != d:
        return None
    return R


def _structure(ctx):
    """Coupling-independent part (cached per case): code-word bits, M, E, the parity pairs with a FIXED orientation, the design,
    the exact integer relations and the coefficient vectors of M and E."""
    S = np.asarray(ctx.states, dtype=np.int64)
    key = (ctx.n_data, repr(ctx.layout), S.tobytes())
    if key in _CACHE:
        return _CACHE[key]
    n = ctx.n_data
    B = ((S[:, None] >> np.arange(n)) & 1).astype(np.int64)
    M, E, site_pairs = _physics(ctx.layout, B)

    def fits(par):
        X = _design(B, par)
        cM, rM = _exact(X, M)
        cE, rE = _exact(X, E)
        return (rM < 1e-9 and rE < 1e-9), X, cM, cE

    par = None
    ok, X, cM, cE = fits([])
    if ok:
        par = []
    else:
        cand = list(site_pairs)
        if n <= 16:
            cand += [p for p in itertools.combinations(range(n), 2) if p not in cand]
        for size in range(1, len(site_pairs) + 1):
            found = []
            for sub in itertools.combinations(cand, size):
                ok, X, cM, cE = fits(list(sub))
                if ok:
                    found.append((_union_support(_null(X), cM, cE), list(sub)))
            if found:
                par = min(found, key=lambda t: t[0])[1]
                break
    if par is None:
        out = None
    else:
        X = _design(B, par)
        cM, _ = _exact(X, M)
        cE, _ = _exact(X, E)
        R = _int_relations(X)
        # fixed orientation (structure only): the target is the wire whose column the relations can zero (second wire first)
        orient = []
        for a, t in par:
            if R is not None and R.shape[1] and not R[1 + t].any() and R[1 + a].any():
                a, t = t, a
            orient.append((a, t))
        out = dict(B=B, M=M, E=E, par=orient, X=X, cM=cM, cE=cE, R=R)
    _CACHE[key] = out
    return out


# ----------------------------------------------------------------------------------------------- T count (proxy) of a rotation
def _tq(phi):
    """T count of p(phi) ~ rz(phi): 0 on multiples of pi/2, 1 on odd multiples of pi/4, else the T count of qiskit's gridsynth at
    the key's epsilon on the representative in [0, pi/4] (the count is invariant under phi -> -phi, phi + pi/2)."""
    x = phi % (math.pi / 2)
    x = min(x, math.pi / 2 - x)
    if x < 1e-9:
        return 0
    if abs(x - _QT) < 1e-9:
        return 1
    key = round(x, 11)
    v = _TCACHE.get(key)
    if v is None:
        ops = gridsynth_rz(float(x), _EPS).count_ops()
        v = int(ops.get("t", 0) + ops.get("tdg", 0))
        _TCACHE[key] = v
    return v


def _is_ct(phi):
    q = phi / _QT
    return abs(q - round(q)) < 1e-9


# ----------------------------------------------------------------------------------------------- representation search
def _candidates(phi0, R, pin_zero):
    """Zeroing sets K (d columns with an invertible integer block) of minimal non-Clifford support; returns list of
    (K, alpha) with phi = phi0 + R alpha zero on K.  Preference: pinned columns (CX targets) exactly zero."""
    ncol, d = R.shape
    if d == 0:
        return [((), np.zeros(0))]
    V = [j for j in range(1, ncol) if R[j].any()]
    combs = np.array(list(itertools.combinations(V, d)), dtype=np.int64)
    Rf = R.astype(float)
    out = []
    for lo in range(0, len(combs), 50000):
        cb = combs[lo:lo + 50000]
        A = Rf[cb]
        ok = np.abs(np.linalg.det(A)) > 0.5
        cb, A = cb[ok], A[ok]
        if not len(cb):
            continue
        al = np.linalg.solve(A, -phi0[cb][:, :, None])[:, :, 0]          # (m, d)
        Z = phi0[None] + al @ Rf.T                                     # (m, ncol)
        Zr = Z[:, 1:] / _QT
        nonct = (np.abs(Zr - np.rint(Zr)) > 1e-9).sum(axis=1)
        pinv = np.zeros(len(cb), dtype=np.int64)
        for j in pin_zero:
            pinv += (np.abs(Z[:, j]) > 1e-9)
        for i in range(len(cb)):
            out.append((int(nonct[i]), int(pinv[i]), tuple(int(x) for x in cb[i]), al[i]))
    best = min((o[0], o[1]) for o in out)
    pool = [(K, al) for (s, p, K, al) in out if (s, p) == best]
    # distinct angle vectors only
    seen, uniq = set(), []
    for K, al in pool:
        key = tuple(np.round(al, 9))
        if key not in seen:
            seen.add(key)
            uniq.append((K, al))
    return uniq


def _choose(phi0, R, pin_zero, no_toggle):
    """Best representation by the T proxy: returns (phi, toggles) with phi the final angle per column, toggles the columns that
    get an explicit T gate (rz(phi - pi/4) t)."""
    ncol = len(phi0)
    d = R.shape[1]
    pool = _candidates(phi0, R, pin_zero)
    if len(pool) > _NCAND:
        idx = np.unique(np.linspace(0, len(pool) - 1, _NCAND).round().astype(int))
        pool = [pool[i] for i in idx]
    Rf = R.astype(float)
    best = None
    for K, al in pool:
        base = phi0 + Rf @ al if d else phi0.copy()
        if d:
            RK = R[list(K)]
            D = int(round(abs(np.linalg.det(RK.astype(float)))))
            adj = np.rint(D * np.linalg.inv(RK.astype(float))).astype(np.int64)
            if np.any(RK @ adj != D * np.eye(d, dtype=np.int64)):
                continue
            Mint = R @ adj                                              # shift of every column in units pi/(4D) per unit k
        else:
            D, Mint = 1, np.zeros((ncol, 0), dtype=np.int64)
        P = 2 * D                                                       # classes per column modulo pi/2
        ranges = [1 if j in pin_zero else P for j in K]
        if int(np.prod(ranges)) > _MAXK:
            ranges = [1 if j in pin_zero else min(P, 2) for j in K]
        ks = np.array(list(itertools.product(*[range(r) for r in ranges])), dtype=np.int64).reshape(-1, d)
        # K columns: phi = k pi/4 (Clifford or one T); shift units for K columns are D per k
        cost = (ks % 2).sum(axis=1).astype(float)
        ngate = (ks != 0).sum(axis=1).astype(float)
        Kset = set(K)
        shifts = ks @ Mint.T if d else np.zeros((len(ks), ncol), dtype=np.int64)   # (combos, ncol) in units pi/(4D)
        tog_choice = {}
        for j in range(1, ncol):
            if j in Kset:
                continue
            col = shifts[:, j]
            if j in pin_zero:
                ok0 = abs(base[j]) < 1e-9
                bad = (col != 0) if ok0 else np.ones(len(ks), dtype=bool)
                cost = cost + np.where(bad, 1e6, 0.0)
                continue
            cls = col % P
            g = np.array([_tq(base[j] + c * _QT / D) for c in range(P)], dtype=float)
            if j in no_toggle:
                tab, tg = g, np.zeros(P, dtype=bool)
            else:
                alt = 1.0 + g[(np.arange(P) + D) % P]
                tg = alt < g
                tab = np.where(tg, alt, g)
            cost = cost + tab[cls]
            ngate = ngate + tg[cls]
            tog_choice[j] = (tg, cls)
        score = cost * 1000 + ngate
        i = int(np.argmin(score))
        if best is None or score[i] < best[0]:
            k = ks[i]
            phi = base.copy()
            if d:
                alpha_k = np.linalg.solve(RK.astype(float), _QT * k.astype(float))
                phi = phi + Rf @ alpha_k
                for jj, kj in zip(K, k):
                    phi[jj] = _QT * int(kj)
            togg = [j for j, (tg, cls) in tog_choice.items() if tg[cls[i]]]
            best = (score[i], phi, togg)
    return best[1], best[2]


# ----------------------------------------------------------------------------------------------- emission
_CT_GATES = {0: (), 1: ("t",), 2: ("s",), 3: ("s", "t"), 4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}
_CT_PHASE = {"t": _QT, "s": 2 * _QT, "z": 4 * _QT, "sdg": -2 * _QT, "tdg": -_QT}


def _one_qubit(ops, w, phi, toggle):
    """Gates realising p(phi) on wire w up to a global phase: named Clifford+T for multiples of pi/4, else [t] rz(phi - pi/4)
    (toggle) or rz(phi)."""
    if _is_ct(phi):
        for g in _CT_GATES[int(round(phi / _QT)) % 8]:
            ops.append((g, (w,), None))
        return
    if toggle:
        ops.append(("t", (w,), None))
        phi = phi - _QT
    ops.append(("rz", (w,), float(phi)))


def _emit_ops(n, par, phi, toggles):
    ops = []
    toggles = set(toggles)
    pair_wires = set()
    for a, t in par:
        pair_wires |= {a, t}
    for w in range(n):                                   # free wires and CX targets (target before its pair)
        if w in pair_wires and any(w == a for a, _ in par):
            continue
        _one_qubit(ops, w, phi[1 + w], (1 + w) in toggles)
    for k, (a, t) in enumerate(par):
        ops.append(("cx", (a, t), None))
        _one_qubit(ops, a, phi[1 + a], False)            # control's own rotation commutes with the pair: inside
        _one_qubit(ops, t, phi[1 + n + k], False)         # parity a XOR t
        ops.append(("cx", (a, t), None))
    return ops


def _simulate(ops, B):
    Bc = B.copy()
    ph = np.zeros(len(B))
    for g, w, ang in ops:
        if g == "cx":
            Bc[:, w[1]] ^= Bc[:, w[0]]
        elif g == "rz":
            ph += ang * (Bc[:, w[0]] - 0.5)
        else:
            ph += _CT_PHASE[g] * Bc[:, w[0]]
    return ph, bool(np.array_equal(Bc, B))


def _phase_ok(amps, phase):
    r = np.asarray(amps) * np.exp(-1j * phase)
    return float(np.abs(r - r[0]).max()) < 1e-10


def _baseline(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b


def build(ctx):
    th, g2, m, n = float(ctx.theta), float(ctx.g2), float(ctx.m), ctx.n_data
    st = _structure(ctx)
    if st is None:
        return _baseline(ctx)
    H = m * st["M"] + 0.5 * g2 * st["E"]
    if not _phase_ok(ctx.amps, -th * H):
        return _baseline(ctx)
    X, par, B = st["X"], st["par"], st["B"]
    cH = m * st["cM"] + 0.5 * g2 * st["cE"]
    if float(np.abs(X @ cH - H).max()) > 1e-9:
        return _baseline(ctx)
    phi0 = -th * cH
    pin_zero = {1 + t for _, t in par}
    no_toggle = set(pin_zero) | {1 + a for a, _ in par} | {1 + n + k for k in range(len(par))}
    attempts = []
    if st["R"] is not None:
        attempts.append(lambda: _choose(phi0, st["R"], pin_zero, no_toggle))
    attempts.append(lambda: (phi0, []))
    for att in attempts:
        phi, togg = att()
        ops = _emit_ops(n, par, phi, togg)
        ph, same = _simulate(ops, B)
        if same and _phase_ok(ctx.amps, ph):
            b = ctx.new_builder()
            for g, w, ang in ops:
                if g == "rz":
                    b.rz(ang, w[0])
                else:
                    getattr(b, g)(*w)
            return b
    return _baseline(ctx)
