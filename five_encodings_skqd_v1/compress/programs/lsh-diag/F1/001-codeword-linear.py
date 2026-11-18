"""SUMMARY: LSH diagonal as a phase polynomial on the code words: M (staggered occupation) and E (link Casimir from the site flux bits) built from the layout, each reduced to affine-in-the-bits plus the fewest per-site parity terms valid for both (2x2: one cx-rz-cx, 2x3/2x4: none), one rz per wire of a minimal-support representation of m M + g^2/2 E
DISCOVERY: On the code words of 2B = 0, 2 the electric term E = (3/8) sum over site ends of the end flux is affine in the LSH bits at 2x3 and 2x4 (0 CX); at 2x2 it needs exactly one parity n_i XOR n_o of one site (2 CX); the mass term is affine everywhere. The skeleton follows from M and E separately, so it is valid for every (g^2, m).
DISCOVERY: The code words satisfy d = 1 / 3 / 6 linear relations among the bits (2x2 / 2x3 / 2x4: Gauss-law identities of the loop and quark bits); using them as don't-care freedom cuts the rotations to the minimal support (generic (g^2, m): 14 at 2x3, 20 at 2x4; at g^2/m = 16/3 a further 2 coefficients cancel).
"""
FAMILY = "F1"
PARENT = "000"

import itertools

import numpy as np

_TOL = 1e-9
_LY = 2                      # ladder 2 x Lx: site index s = x1 * Ly + x2 (lattice convention of the study)
_CACHE = {}


# ----------------------------------------------------------------------------------------------- physics on the code words
def _physics(layout, B):
    """(M, E, pairs) on the code words (rows of the bit matrix B).
    M = sum_x (-1)^(x1+x2) (n_i + n_o)          staggered quark occupation
    E = sum_links j(j+1) = (3/4) sum_links N_l = (3/8) sum over all site ends of the end flux (both ends agree on a code word)
    with corner ends N_L = n_l + n_o (1 - n_i), N_R = n_l + n_i (1 - n_o) and interior ends N_1 = lv1 + l12, N_2 = l12 + l2v,
    N_R = n_l + n_i (1 - n_o).  pairs: the (n_i, n_o) wires of each site (the only products the end fluxes contain)."""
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
    """For every d-subset of the free columns (rows of N with nonzero entries, constant column 0 excluded) with an invertible
    block, the vectors C + N t (C: (columns, k)) that vanish on the subset.  Yields arrays (m, columns, k)."""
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
        T = np.linalg.solve(A, -C[cb])                  # (m, d, k)
        yield C[None] + np.einsum("jd,mdk->mjk", N, T)


def _union_support(N, cM, cE):
    """Smallest number of non-constant columns on which (M, E) need a nonzero coefficient, over the don't-care freedom (the null
    space of the code-word design): the rotation count at a generic (g^2, m)."""
    best = None
    for Z in _zeroings(N, np.stack([cM, cE], axis=1)):
        nz = (np.abs(Z[:, 1:, :]) > _TOL).any(axis=2).sum(axis=1)
        k = int(nz.min())
        best = k if best is None else min(best, k)
    return best


def _structure(ctx):
    """Coupling-independent part: code-word bits, M, E, the parity columns (union of what M and E need), the null space and the
    exact coefficient vectors of M and E.  Cached per case (it does not depend on theta, g^2 or m)."""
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
                    N = _null(X)
                    found.append((_union_support(N, cM, cE), list(sub)))
            if found:
                par = min(found, key=lambda t: t[0])[1]          # fewest generic rotations; ties: first in site order
                break
    if par is None:
        out = None
    else:
        X = _design(B, par)
        cM, _ = _exact(X, M)
        cE, _ = _exact(X, E)
        out = dict(B=B, M=M, E=E, par=par, X=X, N=_null(X), cM=cM, cE=cE)
    _CACHE[key] = out
    return out


# ----------------------------------------------------------------------------------------------- per (g^2, m)
def _depth_penalty(c, n, par):
    """1 for every parity term whose both wires also need a linear rotation (then one rotation must sit outside the cx pair)."""
    return sum(1 for k, (a, b) in enumerate(par) if abs(c[1 + a]) > _TOL and abs(c[1 + b]) > _TOL)


def _min_support(st, cH):
    X, N, par, n = st["X"], st["N"], st["par"], st["B"].shape[1]
    best = None
    for Z in _zeroings(N, cH[:, None]):
        Z = Z[:, :, 0]
        nz = (np.abs(Z[:, 1:]) > _TOL).sum(axis=1)
        k = int(nz.min())
        for i in np.flatnonzero(nz == k)[:64]:
            score = (k, _depth_penalty(Z[i], n, par))
            if best is None or score < best[0]:
                best = (score, Z[i].copy())
    supp = [j for j in range(1, X.shape[1]) if abs(best[1][j]) > _TOL]
    # polish: exact least squares on the chosen support (plus the constant)
    cols = [0] + supp
    return cols, best[1]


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
    if not _phase_ok(ctx.amps, -th * H):                # the layout physics must reproduce the target diagonal exactly
        return _baseline(ctx)
    X, par = st["X"], st["par"]
    cH = m * st["cM"] + 0.5 * g2 * st["cE"]
    cols, _ = _min_support(st, cH)
    c = np.zeros(X.shape[1])
    c[cols] = np.linalg.lstsq(X[:, cols], H, rcond=None)[0]
    if float(np.abs(X @ c - H).max()) > 1e-9:
        return _baseline(ctx)

    # emission: phase e^{-i th H}; rz(l) = diag(e^{-il/2}, e^{il/2}) gives e^{il b} up to a global phase, so l = -th * coef
    b = ctx.new_builder()
    inside = set()
    plan = []
    for k, (a, t) in enumerate(par):
        if abs(c[1 + t]) > _TOL and abs(c[1 + a]) <= _TOL:
            a, t = t, a                                   # the target should carry no linear rotation (depth)
        plan.append((a, t, c[1 + n + k]))
        if abs(c[1 + a]) > _TOL:
            inside.add(a)                                 # the control's rotation commutes with the cx pair: place it inside
    rot = []
    done_inside = set(inside)
    for i in range(n):
        if abs(c[1 + i]) > _TOL and i not in done_inside:
            b.rz(-th * c[1 + i], i)
            rot.append((("bit", i), c[1 + i]))
    for a, t, cp in plan:
        b.cx(a, t)
        if a in inside:
            inside.discard(a)
            b.rz(-th * c[1 + a], a)
            rot.append((("bit", a), c[1 + a]))
        if abs(cp) > _TOL:
            b.rz(-th * cp, t)
            rot.append((("par", a, t), cp))
        b.cx(a, t)

    # final check: the diagonal of the emitted gate list on every code word equals the target up to one global phase
    B = st["B"]
    ph = np.zeros(len(B))
    for key, coef in rot:
        v = B[:, key[1]] if key[0] == "bit" else (B[:, key[1]] ^ B[:, key[2]])
        ph += -th * coef * v
    if not _phase_ok(ctx.amps, ph):
        return _baseline(ctx)
    return b
