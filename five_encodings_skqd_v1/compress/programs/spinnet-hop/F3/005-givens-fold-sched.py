"""SUMMARY: canon-gadget v5: the 843-CX frame + open-walk plans of 004 (roles recipe, sparse exact search, verified hints) followed by an exact, angle-independent post-pass on the lowered gate list: phase folding over path variables in which the theta-free Clebsch Givens rotations rz(+-pi/6) (62 T) are shifted by pi/4 into the odd pi/12 class (58 T) with one T^-1 on the same parity (-3 T on each of the 96 Givens rotations, 21648 -> 21360 T at theta = 0.37 and -288 T at -0.91 and 1.7 too), CZ lowered with its H off the pivot, h/x/cx cancellation, shortest words for one-qubit Clifford runs, the Givens multiplexers walked in the control order that schedules best, and a commutation-aware ASAP layering (max depth 126 -> 104); hint-free fallback 843 CX, 21412 T
DISCOVERY: the Clebsch C2Ry multiplexer's four Walsh angles are +-phi/4 + k pi/2 for every choice that keeps the frame aligned (phi + pi, i.e. bright -> |1>, and every odd-sum Ry(pi) relabel of the other control patterns fail the pivot test on 2x3-hop0 and 2x3-hop4), so rz(+-pi/6) can reach the cheaper pi/12 synthesis class only through an explicit pi/4 shift plus one T^-1 on the same parity: 62 -> 59 T per Givens rotation at every angle
DISCOVERY: a C2-reflection Ry(a) CCX' Ry(-a) with the 4-CX T-walk CCX' = CCX.CS^dag(f, L) needs 2 instead of 4 Givens rotations per side, but its CS^dag(f, L) makes the bright intertwiner pairs imaginary relative to the others; no 4-CX walk visits the parity f xor L and no frame wire-time holds it, so the fix costs a CS (2 CX per side): 2x3-hop0 goes 46 -> 50 CX at 19 -> 15 rotations
DISCOVERY: floors seen: qiskit level-3 two-qubit block resynthesis of the 13 distinct 843-CX circuits saves no CX; a flagless Ry multiplexer for the Givens over (L, o1, o2) needs all 8 Walsh terms (pi/12 is not in (pi/4) Z), so the rccx flag + C2Ry (7 CX per side) is the floor of the multiplexer form; 2-valent links need a sector-dependent (Toffoli-class, 3 CX) move because the M = 0 bright pair differs in (L', vy) and the M = 1 pairs in L' only after any Bell map
"""
import itertools
import math

import numpy as np

FAMILY = "F3"
PARENT = "004"

_H = np.array([[1, 1], [1, -1]], dtype=complex) / math.sqrt(2)

def _ry(a):
    c, s = math.cos(a / 2), math.sin(a / 2)
    return np.array([[c, -s], [s, c]], dtype=complex)


def _rccx_mat():
    # RCCX = H(t) T(t) CX(c2,t) Tdg(t) CX(c1,t) T(t) CX(c2,t) Tdg(t) H(t)
    seq = [("h", 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("cx", 0, 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("h", 2)]
    U = np.eye(8, dtype=complex)
    T = np.diag([1, np.exp(0.25j * math.pi)])
    TD = np.diag([1, np.exp(-0.25j * math.pi)])
    for op in seq:
        M = np.zeros((8, 8), dtype=complex)
        for i in range(8):
            if op[0] in ("h", "t", "tdg"):
                q = op[1]
                g = {"h": _H, "t": T, "tdg": TD}[op[0]]
                b = (i >> q) & 1
                for nb in (0, 1):
                    M[(i & ~(1 << q)) | (nb << q), i] += g[nb, b]
            else:
                c, t = op[1], op[2]
                j = i ^ (1 << t) if (i >> c) & 1 else i
                M[j, i] = 1
        U = M @ U
    return U


_RCCX = _rccx_mat()


_CCX = np.eye(8, dtype=complex)
_CCX[[3, 7]] = _CCX[[7, 3]]


_MGM = np.eye(8, dtype=complex)
_MGM[[3, 7]] = _MGM[[7, 3]]
_MGM[5, 5] = -1.0


class _Hs:
    def __init__(self, h):
        I, J = np.nonzero(np.abs(h) > 1e-13)
        self.I, self.J, self.V, self.m = I, J, h[I, J], h.shape[0]


def _apply_h(WC, hs):
    out = np.zeros((hs.m, WC.shape[0]), dtype=complex)
    np.add.at(out, hs.J, (WC[:, hs.I] * hs.V).T)
    return out.T


def _make_partab(nbits=16):
    t = np.zeros(1, dtype=np.int64)
    for _ in range(nbits):
        t = np.concatenate([t, t ^ 1])
    return t


_PARTAB = _make_partab()


def _par_arr(x):
    return _PARTAB[np.asarray(x, dtype=np.int64)]


def _pc(x):
    return bin(x).count("1")


def _tour2(terms, exact_max=7):
    terms = [t for t in dict.fromkeys(terms) if t]
    k = len(terms)
    if k == 0:
        return 0, []
    if k <= exact_max:
        INF = 10 ** 9
        dp = [[INF] * k for _ in range(1 << k)]
        pr = [[-1] * k for _ in range(1 << k)]
        for i, t in enumerate(terms):
            dp[1 << i][i] = _pc(t)
        D = [[_pc(a ^ b) for b in terms] for a in terms]
        for S in range(1, 1 << k):
            row = dp[S]
            for i in range(k):
                ci = row[i]
                if ci >= INF:
                    continue
                Di = D[i]
                for j in range(k):
                    if (S >> j) & 1:
                        continue
                    c = ci + Di[j]
                    T = S | (1 << j)
                    if c < dp[T][j]:
                        dp[T][j] = c
                        pr[T][j] = i
        full = (1 << k) - 1
        best, bi = min((dp[full][i] + _pc(terms[i]), i) for i in range(k))
        order = []
        S, i = full, bi
        while i != -1:
            order.append(terms[i])
            pi = pr[S][i]
            S ^= 1 << i
            i = pi
        return best, order[::-1]

    nodes = [0] + terms
    D = [[_pc(a ^ b) for b in nodes] for a in nodes]
    best = None
    for st in range(min(k, 4)):
        rem = list(range(1, k + 1))
        o = [rem.pop(st)]
        while rem:
            j = min(range(len(rem)), key=lambda j: D[o[-1]][rem[j]])
            o.append(rem.pop(j))
        t = [0] + o + [0]
        improved = True
        while improved:
            improved = False
            for i in range(1, len(t) - 2):
                for j in range(i + 1, len(t) - 1):
                    a, oi, oj, b = t[i - 1], t[i], t[j], t[j + 1]
                    if D[a][oj] + D[oi][b] < D[a][oi] + D[oj][b]:
                        t[i:j + 1] = t[i:j + 1][::-1]
                        improved = True
        c = sum(D[t[i]][t[i + 1]] for i in range(len(t) - 1))
        if best is None or c < best[0]:
            best = (c, [nodes[x] for x in t[1:-1]])
    return best


def _charmat(pts, nb):
    masks = np.arange(1 << nb)
    return 1.0 - 2.0 * _par_arr(np.asarray(pts)[:, None] & masks[None, :])


def _vfun(idx, vals, vmasks, tol=1e-9):
    key = np.zeros(len(idx), dtype=np.int64)
    for i, m in enumerate(vmasks):
        key |= _par_arr(idx & m) << i
    o = np.argsort(key, kind="stable")
    k2, v2 = key[o], vals[o]
    same = k2[1:] == k2[:-1]
    if np.any(same & (np.abs(v2[1:] - v2[:-1]) > tol)):
        return None
    d = {}
    for kk, vv in zip(k2.tolist(), v2.tolist()):
        d[kk] = vv
    return d


def _vbases(idx, vals, nb, rng, ntries=6):
    """greedy small sets of virtual parity masks on which vals is a function (memoised functional test)"""
    allb = [1 << b for b in range(nb) if ((idx >> b) & 1).min() != ((idx >> b) & 1).max()]
    _, vid = np.unique(np.round(np.asarray(vals, dtype=float), 8), return_inverse=True)
    nv = int(vid.max()) + 1 if len(vid) else 1
    pc, memo = {}, {}

    def ok(ms):
        key = frozenset(ms)
        r = memo.get(key)
        if r is None:
            k = np.zeros(len(idx), dtype=np.int64)
            for i, mk in enumerate(ms):
                p = pc.get(mk)
                if p is None:
                    p = pc[mk] = _par_arr(idx & mk)
                k |= p << i
            u = np.unique(k * nv + vid)
            r = memo[key] = len(np.unique(u // nv)) == len(u)
        return r
    out = set()
    for t in range(ntries):
        cur = list(allb) if t == 0 else [allb[i] for i in rng.permutation(len(allb))]
        changed = True
        while changed:
            changed = False
            for i in range(len(cur)):
                t2 = cur[:i] + cur[i + 1:]
                if ok(t2):
                    cur, changed = t2, True
                    break
            if changed:
                continue
            pairs = [(i, j) for i in range(len(cur)) for j in range(len(cur)) if i != j]
            if t:
                pairs = [pairs[i] for i in rng.permutation(len(pairs))]
            for i, j in pairs:
                t2 = [m for k, m in enumerate(cur) if k not in (i, j)] + [cur[i] ^ cur[j]]
                if ok(t2):
                    cur, changed = t2, True
                    break
        out.add(tuple(sorted(cur)))
    return sorted(out, key=len)


def _sparse_sols(A, f, ncols, rng, tries=None):
    tries = _RLS[0] if tries is None else tries
    sols = []
    c0 = np.linalg.lstsq(A, f, rcond=None)[0]
    if np.abs(A @ c0 - f).max() > 1e-8:
        return sols
    u, s, vt = np.linalg.svd(A)
    r = int((s > 1e-9).sum())
    N = vt[r:].T
    d = N.shape[1]
    if d == 0:
        cands = [c0]
    elif (d <= 3 and ncols <= 16) or (d <= 2 and ncols <= 64):
        cands = [c0]
        for comb in itertools.combinations(range(ncols), d):
            M = N[list(comb)]
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            cands.append(c0 + N @ np.linalg.solve(M, -c0[list(comb)]))
    else:
        cands = [c0]
        for tr in range(tries):
            w = np.ones(ncols) if tr == 0 else rng.uniform(0.5, 2.0, ncols)
            c = c0.copy()
            for it in range(_RLS[1]):
                Wi = 1.0 / w
                AW = A * Wi[None, :]
                try:
                    c = Wi * (A.T @ np.linalg.solve(AW @ A.T + 1e-12 * np.eye(A.shape[0]), f))
                except np.linalg.LinAlgError:
                    break
                w = 1.0 / (np.abs(c) + 1e-3 * (0.5 ** min(it, 10)))
            cands.append(c)
    seen = set()
    for c in cands:
        sup = [int(j) for j in np.nonzero(np.abs(c) > 1e-7)[0]]
        key = tuple(sup)
        if key in seen:
            continue
        seen.add(key)

        def fit(sp):
            B = A[:, sp]
            x = np.linalg.lstsq(B, f, rcond=None)[0]
            return x if np.abs(B @ x - f).max() < 1e-8 else None
        x = fit(sup)
        if x is None:
            continue
        changed = True
        while changed and len(sup) <= 40:
            changed = False
            for j in sorted(sup, key=lambda j: abs(x[sup.index(j)]))[:6]:
                sp2 = [k for k in sup if k != j]
                x2 = fit(sp2)
                if x2 is not None:
                    sup, x, changed = sp2, x2, True
                    break
        full = np.zeros(ncols)
        full[sup] = x
        sols.append(full)
    return sols


_WTRIES = (4, 2)
_RLS = (3, 20)


def _walsh2(idx, vals, nb, max_bits=7, seed=3):
    """sparse Walsh expansion of vals on the defined patterns idx (bits over the rest wires), over virtual
    parity bits and with one sign-character multiplier; cost = CX of the parity walk on the pivot.
    Returns (cost, const, [(mask, coef)], order) or None."""
    idx = np.asarray(idx, dtype=np.int64)
    vals = np.asarray(vals, dtype=float)
    if np.abs(vals).max(initial=0) < 1e-12:
        return (0, 0.0, [], [])
    rng = np.random.default_rng(seed)
    best = None
    sizes = {}
    for chi in [0] + [1 << b for b in range(nb)]:
        v2 = vals * (1.0 - 2.0 * _par_arr(idx & chi))
        sizes[chi] = len(_vbases(idx, v2, nb, rng, ntries=1)[0])
    smin = min(sizes.values())
    chis = [c for c in sizes if sizes[c] <= smin + 1]
    seen_vm = set()
    for chi in chis:
        v2 = vals * (1.0 - 2.0 * _par_arr(idx & chi))
        for vm in _vbases(idx, v2, nb, rng, ntries=_WTRIES[0] if sizes[chi] == smin else _WTRIES[1]):
            if (chi, vm) in seen_vm:
                continue
            seen_vm.add((chi, vm))
            if len(vm) > max_bits:
                continue
            d = _vfun(idx, v2, list(vm))
            pts = sorted(d)
            fv = np.array([d[p] for p in pts])
            A = _charmat(pts, len(vm))
            for c in _sparse_sols(A, fv, 1 << len(vm), rng):
                if best is not None and int((np.abs(c) > 1e-9).sum()) > best[0] + 1:
                    continue
                terms = {}
                for m in np.nonzero(np.abs(c) > 1e-9)[0]:
                    mm = 0
                    for i, vmask in enumerate(vm):
                        if (m >> i) & 1:
                            mm ^= vmask
                    mm ^= chi
                    terms[mm] = terms.get(mm, 0.0) + float(c[m])
                terms = {k: v for k, v in terms.items() if abs(v) > 1e-12}
                const = terms.pop(0, 0.0)
                if len(terms) > 16:
                    continue
                cost, order = _tour2(list(terms))
                if best is None or cost < best[0]:
                    best = (cost, const, sorted(terms.items()), order)
    return best


def _ccry(t, c, v, phi):
    a = phi / 4
    return [("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v),
            ("ry", v, a), ("cx", t, v), ("ry", v, -a), ("cx", c, v)]


def _mg(c1, c2, t, p1=0, p2=0, pt=0):
    xs = ([("x", c1)] if p1 else []) + ([("x", c2)] if p2 else []) + ([("x", t)] if pt else [])
    return xs + [("mg", c1, c2, t)] + xs


def _ends(ctx):
    r = ctx.roles
    L = r["link"]
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h, dtype=complex)
    pos = {s: i for i, s in enumerate(st)}
    ends = {}
    for side in ("x", "y"):
        o = [w for w in r[side]["links"] if w != L]
        ends[side] = {"v": r[side]["vertex"], "o": o, "sq": None}
    for side in ("x", "y"):
        e = ends[side]
        if len(e["o"]) != 2:
            continue
        v, o = e["v"], e["o"]
        found = None
        for j, sj in enumerate(st):
            if (sj >> L) & 1 or not all((sj >> w) & 1 for w in o):
                continue
            col = h[:, j]
            for i in np.nonzero(np.abs(col) > 1e-12)[0]:
                si = st[i]
                if (si >> L) & 1 and not (si >> v) & 1:
                    p = si | (1 << v)
                    if p in pos and abs(col[pos[p]]) > 1e-12:
                        w0, w1 = col[i], col[pos[p]]
                        ph = w0 / abs(w0)
                        found = math.atan2((w1 / ph).real, (w0 / ph).real)
                        break
            if found is not None:
                break
        e["sq"] = found
    btw = [w for grp in r["between"] for w in grp]
    allo = set(ends["x"]["o"]) | set(ends["y"]["o"])
    pure = [w for w in btw if w not in allo and w != L]
    return L, ends, pure


def _core_family(L, q, vx, vy, three):
    cores = []
    for zz in ([], [("z", vy)], [("z", vx)]):
        for vo in (0, 1):
            A, B = (vx, vy) if vo == 0 else (vy, vx)
            V = zz + [("cx", A, B), ("ch", B, A)]
            for tgt in (vx, vy):
                for pl, pq, pt in itertools.product((0, 1), repeat=3):
                    M = _mg(L, q, tgt, pl, pq, pt)
                    exs = [[]]
                    if three:
                        exs += [[("cz", L, A), ("ch", B, A)], [("cz", L, B), ("ch", A, B)]]
                    for ex in exs:
                        cores.append(V + M + ex)
    return cores


_PHK = {k: np.diag([1, np.exp(0.25j * math.pi * k)]) for k in range(8)}


_COST3 = {"cx": 1, "cz": 1, "ch": 1, "mg": 3, "rccx": 3, "rccxdg": 3, "ccx": 6, "cs": 2, "csdg": 2}


def _cx3(ops):
    return sum(_COST3.get(o[0], 0) for o in ops)


def _solve_mod8(A, b):
    """x with A x = b (mod 8), A integer matrix, or None (Smith-type elimination over Z/8)"""
    A = np.array(A, dtype=np.int64) % 8
    b = np.array(b, dtype=np.int64) % 8
    r, n = A.shape
    Cc = np.eye(n, dtype=np.int64)
    p = 0
    diag = []
    while p < min(r, n):
        sub = A[p:, p:]
        if not sub.any():
            break
        vv = np.full(sub.shape, 3)
        vv[sub % 2 == 1] = 0
        vv[sub % 4 == 2] = 1
        vv[sub % 8 == 4] = 2
        i, j = np.unravel_index(np.argmin(vv), vv.shape)
        v = int(vv[i, j])
        i += p
        j += p
        A[[p, i]] = A[[i, p]]
        b[[p, i]] = b[[i, p]]
        A[:, [p, j]] = A[:, [j, p]]
        Cc[:, [p, j]] = Cc[:, [j, p]]
        u = int(A[p, p]) >> v
        A[p] = (A[p] * u) % 8
        b[p] = (b[p] * u) % 8
        d = 1 << v
        col = A[:, p].copy()
        col[p] = 0
        k = (col // d) % 8
        nz = np.nonzero(k)[0]
        if len(nz):
            A[nz] = (A[nz] - np.outer(k[nz], A[p])) % 8
            b[nz] = (b[nz] - k[nz] * b[p]) % 8
        row = A[p].copy()
        row[p] = 0
        k = (row // d) % 8
        nz = np.nonzero(k)[0]
        if len(nz):
            A[:, nz] = (A[:, nz] - np.outer(A[:, p], k[nz])) % 8
            Cc[:, nz] = (Cc[:, nz] - np.outer(Cc[:, p], k[nz])) % 8
        diag.append(d)
        p += 1
    if b[p:].any():
        return None
    y = np.zeros(n, dtype=np.int64)
    for q in range(p):
        if b[q] % diag[q]:
            return None
        y[q] = b[q] // diag[q]
    return (Cc @ y) % 8


def _prune8(A, b, x):
    n = A.shape[1]
    zero = set(int(v) for v in np.nonzero(x == 0)[0])
    for u in sorted(np.nonzero(x)[0].tolist(), key=lambda u: (x[u] % 2 == 0, u)):
        z2 = zero | {u}
        cols = [v for v in range(n) if v not in z2]
        if cols:
            y = _solve_mod8(A[:, cols], b)
        else:
            y = None if b.any() else np.zeros(0, dtype=np.int64)
        if y is not None:
            zero = z2
            x = np.zeros(n, dtype=np.int64)
            x[cols] = y
    return x


def _pair_form(WC, hs, L, ntot, tol=1e-8):
    rows = np.nonzero(np.abs(WC).max(1) > 1e-12)[0]
    WCr = WC[rows]
    WChr = _apply_h(WCr, hs)
    base = np.unique(rows & ~(1 << L))
    m = WC.shape[1]

    def take(M, ids):
        pos = np.minimum(np.searchsorted(rows, ids), len(rows) - 1)
        hit = rows[pos] == ids
        out = np.zeros((len(ids), m), dtype=complex)
        out[hit] = M[pos[hit]]
        return out
    i0, i1 = base, base | (1 << L)
    A0, A1, B0, B1 = take(WCr, i0), take(WCr, i1), take(WChr, i0), take(WChr, i1)
    n1 = (np.abs(A1) ** 2).sum(1)
    n0 = (np.abs(A0) ** 2).sum(1)
    k0 = np.where(n1 > 1e-12, (np.conj(A1) * B0).sum(1) / np.maximum(n1, 1e-300), 0)
    k1 = np.where(n0 > 1e-12, (np.conj(A0) * B1).sum(1) / np.maximum(n0, 1e-300), 0)
    res = np.abs(k0[:, None] * A1 - B0).sum(1) + np.abs(k1[:, None] * A0 - B1).sum(1)
    if res.max() > tol or np.abs(k1 - np.conj(k0)).max() > tol:
        return None
    rest = [w for w in range(ntot) if w != L]
    idx = np.zeros(len(base), dtype=np.int64)
    for k, w in enumerate(rest):
        idx |= ((base >> w) & 1) << k
    return rest, idx, k0, base


def _sign_patterns(kappa, base, L, sl, WC, maxK=5):
    """sign patterns of the pivot rotation reachable by image-diagonal Z/8 slot conjugations:
    {bits over the bright pairs: slot assignment}"""
    bright = np.nonzero(np.abs(kappa) > 1e-12)[0]
    ph = np.angle(kappa[bright]) / (math.pi / 4)
    phr = np.round(ph)
    if np.abs(ph - phr).max() > 1e-7:
        return {}
    phr = phr.astype(np.int64) % 8
    rows = np.nonzero(np.abs(WC).max(1) > 1e-12)[0]
    nz = np.abs(WC[rows]) > 1e-12
    Y = np.array([y for _, _, y in sl]) if sl else np.zeros((0, WC.shape[1]), dtype=np.int64)
    val = {}
    okk = np.ones(len(sl), dtype=bool)
    for r, msk in zip(rows.tolist(), nz):
        sub = Y[:, msk]
        mn, mx = sub.min(1), sub.max(1)
        okk &= mn == mx
        val[r] = mn
    dys = {}
    for k in np.nonzero(okk)[0]:
        dy = np.array([val[int(base[b] | (1 << L))][k] - val[int(base[b])][k] for b in bright])
        if not dy.any():
            continue
        if dy.tobytes() not in dys and (-dy).tobytes() not in dys:
            dys[dy.tobytes()] = (int(k), dy)
    D = list(dys.values())[:maxK]
    pats = {}
    if D:
        Dm = np.array([dy for _, dy in D], dtype=np.int64)
        combos = np.array(list(itertools.product(range(8), repeat=len(D))), dtype=np.int64)
        tot = (phr[None, :] - combos @ Dm) % 8
        okc = np.all(tot % 4 == 0, axis=1)
        tcs = (combos % 2).sum(1)
        for ii in np.nonzero(okc)[0][np.argsort(tcs[okc], kind="stable")]:
            key = tuple((tot[ii] // 4).tolist())
            if key not in pats:
                pats[key] = [(D[i][0], int(combos[ii][i])) for i in range(len(D)) if combos[ii][i]]
    elif np.all(phr % 4 == 0):
        pats[tuple((phr // 4).tolist())] = []
    return pats


def _rot_ops3(L, rest, theta, c0, coef, path, s0, e0):
    """exp(-i theta (c0 + sum c_T Z_T) X_L) = H_L . parity walk . H_L, the walk starting at mask s0 and
    ending at mask e0 (0 = closed; otherwise a CZ(s0, L) / CZ(e0, L) is left for the phase slots)"""
    wires = lambda mk: [rest[i] for i in range(len(rest)) if (mk >> i) & 1]
    ops = [("h", L)]
    cur = s0
    for t in path:
        for w in wires(cur ^ t):
            ops.append(("cx", w, L))
        cur = t
        c = coef.get(t, 0.0) if t else c0
        if abs(c) > 1e-12:
            ops.append(("rz", L, 2 * theta * c))
    for w in wires(cur ^ e0):
        ops.append(("cx", w, L))
    ops.append(("h", L))
    return ops


def _place(W0, phases):
    nW = len(W0)
    Wi = _inv(W0)
    ins_p, ins_s = {}, {}
    for side, pos, w, c in phases:
        if side == 0:
            ins_p.setdefault(pos, []).append(("p", w, c))
        else:
            ins_s.setdefault(nW - pos, []).append(("p", w, c))
    pre, suf = [], []
    for i in range(nW + 1):
        pre += ins_p.get(i, [])
        suf += ins_s.get(i, [])
        if i < nW:
            pre.append(W0[i])
            suf.append(Wi[i])
    return pre, suf


_D1 = ("z", "s", "sdg", "p", "rz")


_PHN = {"z": 4, "s": 2, "sdg": 6}


def _q3(op):
    if op[0] in ("h", "x", "z", "s", "sdg", "ry", "rz", "p"):
        return (op[1],)
    if op[0] in ("cx", "cz", "ch", "cs", "csdg"):
        return (op[1], op[2])
    return (op[1], op[2], op[3])


def _commute(a, b):
    qa, qb = set(_q3(a)), set(_q3(b))
    if not (qa & qb):
        return True
    da = a[0] in _D1 or a[0] == "cz"
    db = b[0] in _D1 or b[0] == "cz"
    if da and db:
        return True
    for u, v in ((a, b), (b, a)):
        if v[0] == "cx":
            c, t = v[1], v[2]
            if u[0] in _D1 and u[1] == c:
                return True
            if u[0] == "x" and u[1] == t:
                return True
            if u[0] == "cz" and t not in (u[1], u[2]):
                return True
            if u[0] == "cx" and u[1] != t and c != u[2]:
                return True
            if u[0] in ("mg", "rccx", "ccx") and t not in _q3(u) and c in u[1:3]:
                return True
    return False


def _cancel(a, b):
    if a[0] in ("cx", "ch", "h", "x", "mg", "ccx") and b == a:
        return []
    if a[0] == "cz" and b[0] == "cz" and set(a[1:]) == set(b[1:]):
        return []
    if (a[0], b[0]) in (("rccx", "rccxdg"), ("rccxdg", "rccx")) and a[1:] == b[1:]:
        return []
    pa = a[2] if a[0] == "p" else _PHN.get(a[0])
    pb = b[2] if b[0] == "p" else _PHN.get(b[0])
    if pa is not None and pb is not None and a[1] == b[1]:
        k = (pa + pb) % 8
        return [] if k == 0 else [("p", a[1], k)]
    return None


def _peep3(ops):
    ops = [("p", o[1], _PHN[o[0]]) if o[0] in _PHN else o for o in ops]
    ops = [o for o in ops if not (o[0] == "p" and o[2] % 8 == 0)]
    changed = True
    while changed:
        changed = False
        for i in range(len(ops)):
            a = ops[i]
            for j in range(i + 1, len(ops)):
                b = ops[j]
                r = _cancel(a, b)
                if r is not None:
                    ops = ops[:i] + r + ops[i + 1:j] + ops[j + 1:]
                    changed = True
                    break
                if not _commute(a, b):
                    break
            if changed:
                break
    return ops


def _rcpol(o1, o2, t, p1, p2, kind):
    xs = ([("x", o1)] if p1 else []) + ([("x", o2)] if p2 else [])
    return xs + [(kind, o1, o2, t)] + xs


def _frame_family3(ctx, sel=None):
    """frames W = [JW CZ(j, L)] [flags] [Clebsch C2Ry] [data-XOR flags] [statics with an L path] + core;
    sel: optional tag to generate only that frame.  Yields (pre, L, q, vx, vy, ph, nanc, tag)"""
    L, ends, pure = _ends(ctx)
    n = ctx.n_data
    vx, vy = ends["x"]["v"], ends["y"]["v"]
    h = np.asarray(ctx.h)
    ph = [("s", L)] if np.abs(h.imag).max() > np.abs(h.real).max() else []
    three = [s for s in ("x", "y") if len(ends[s]["o"]) == 2]
    btw = [w for grp in ctx.roles["between"] for w in grp if w != L]
    fopts = {}
    for s in three:
        if ends[s]["sq"] is not None:
            fopts[s] = [("anc", None, (0, 0), sg) for sg in (0, 1)]
        else:
            pols = [(0, 0), (1, 0), (0, 1), (1, 1)]
            fl = [("anc", None, p, 0) for p in pols] + [("data", w, p, 0) for w in pure for p in pols]
            fopts[s] = fl + [("none", None, (0, 0), 0)]
    jl = [()] + [(w,) for w in btw] + list(itertools.combinations(btw, 2)) + [("c", a, b) for a in btw for b in btw if a != b and b in pure]
    out = []
    for fl in itertools.product(*[fopts[s] for s in three]):
        if sel is not None and tuple(fl) != sel[0]:
            continue
        pre, a, flags = [], n, {}
        for s, (k, w, pol, sg) in zip(three, fl):
            if k == "anc":
                flags[s] = a
                pre += _rcpol(ends[s]["o"][0], ends[s]["o"][1], a, pol[0], pol[1], "rccx")
                a += 1
        for s, (k, w, pol, sg) in zip(three, fl):
            if ends[s]["sq"] is not None:
                pre += _ccry(flags[s], L, ends[s]["v"], -2 * ends[s]["sq"] + 2 * math.pi * sg)
        for s, (k, w, pol, sg) in zip(three, fl):
            if k == "data":
                pre += _rcpol(ends[s]["o"][0], ends[s]["o"][1], w, pol[0], pol[1], "mg")
        for porient in itertools.product((0, 1), repeat=len(three)):
            if sel is not None and tuple(porient) != tuple(sel[1]):
                continue
            pw, par = {}, {}
            for s in ("x", "y"):
                oo = ends[s]["o"]
                if len(oo) == 1:
                    pw[s], par[s] = oo[0], None
                else:
                    src, dst = (oo[0], oo[1]) if porient[three.index(s)] == 0 else (oo[1], oo[0])
                    par[s], pw[s] = (src, dst), dst
            for Ls in ("x", "y"):
                if sel is not None and Ls != sel[2]:
                    continue
                oth = "y" if Ls == "x" else "x"
                q = pw[oth]
                for lv in (["direct", "B"] if par[Ls] is not None else ["direct"]) + ["M", "M2", "Q"] + (["QB"] if par[Ls] is not None else []):
                    if sel is not None and lv != sel[3]:
                        continue
                    q = pw[oth]
                    stat = [("cx",) + par[oth]] if par[oth] is not None else []
                    if lv == "M":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], q), ("cx", q, L)]
                    elif lv == "M2":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], L), ("cx", pw[Ls], q), ("cx", q, L)]
                    elif lv == "Q":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], L), ("cx", pw[oth], pw[Ls])]
                        q = pw[Ls]
                    elif lv == "QB":
                        sa, sb = par[Ls]
                        stat += [("cx", sa, L), ("cx", sa, sb), ("cx", sb, L), ("cx", sa, L), ("cx", pw[oth], sb)]
                        q = sb
                    elif lv == "direct":
                        stat += ([("cx",) + par[Ls]] if par[Ls] is not None else []) + [("cx", pw[Ls], L)]
                    else:
                        sa, sb = par[Ls]
                        stat += [("cx", sa, L), ("cx", sa, sb), ("cx", sb, L), ("cx", sa, L)]
                    if lv not in ("M", "M2", "Q", "QB"):
                        stat.append(("cx", pw[Ls], q))
                    for jw in jl:
                        if sel is not None and tuple(jw) != tuple(sel[4]):
                            continue
                        if jw and jw[0] == "c":
                            jz = [("cx", jw[1], jw[2]), ("cz", jw[2], L)]
                        else:
                            jz = [("cz", w, L) for w in jw]
                        out.append((jz + pre + stat, L, q, vx, vy, ph, a - n, (tuple(fl), tuple(porient), Ls, lv, tuple(jw))))
    return out, three


def _fit_support(idx, vals, nb, masks):
    """least-squares Walsh coefficients on a given support (masks over the rest bits); exact or None"""
    masks = [0] + [m for m in masks if m]
    A = 1.0 - 2.0 * _par_arr(np.asarray(idx)[:, None] & np.asarray(masks)[None, :])
    c = np.linalg.lstsq(A, vals, rcond=None)[0]
    if np.abs(A @ c - vals).max() > 1e-9:
        return None
    coef = {m: float(cc) for m, cc in zip(masks[1:], c[1:]) if abs(cc) > 1e-12}
    return float(c[0]), coef


_PGATES = {0: (), 1: ("t",), 2: ("s",), 3: ("s", "t"), 4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}


def _target(h, theta):
    w, V = np.linalg.eigh(h)
    return (V * np.exp(-1j * theta * w)) @ V.conj().T


# ==============================================================================================
# sparse column simulator: a state is (rows, cols, amps) over the code columns; every frame gate is
# monomial or splits one amplitude into two, so a whole hop circuit costs a few thousand entries
# ==============================================================================================
def _mono(M):
    lo = np.argmax(np.abs(M), axis=0)
    ph = M[lo, np.arange(M.shape[0])]
    return lo.astype(np.int64), ph


_MONO = {"rccx": _mono(_RCCX), "rccxdg": _mono(_RCCX.conj().T), "ccx": _mono(_CCX), "mg": _mono(_MGM)}
_DPH = {"z": np.array([1, -1], dtype=complex), "s": np.array([1, 1j]), "sdg": np.array([1, -1j])}


def _merge(r, c, a, m):
    key = r * m + c
    u, inv = np.unique(key, return_inverse=True)
    amp = np.bincount(inv, weights=a.real, minlength=len(u)) + 1j * np.bincount(inv, weights=a.imag, minlength=len(u))
    keep = np.abs(amp) > 1e-13
    u = u[keep]
    return (u // m, u % m, amp[keep])


def _u1(S, q, U, m, ctrl=None):
    r, c, a = S
    on = ((r >> ctrl) & 1) == 1 if ctrl is not None else np.ones(len(r), dtype=bool)
    r1, c1, a1 = r[on], c[on], a[on]
    b = (r1 >> q) & 1
    base = r1 & ~(1 << q)
    return _merge(np.concatenate([r[~on], base, base | (1 << q)]), np.concatenate([c[~on], c1, c1]),
                  np.concatenate([a[~on], U[0, b] * a1, U[1, b] * a1]), m)


def _sapply(S, op, m):
    nm = op[0]
    r, c, a = S
    if nm in _DPH or nm in ("p", "rz"):
        b = (r >> op[1]) & 1
        if nm == "p":
            ph = np.array([1, np.exp(0.25j * math.pi * (op[2] % 8))])
        elif nm == "rz":
            ph = np.array([np.exp(-0.5j * op[2]), np.exp(0.5j * op[2])])
        else:
            ph = _DPH[nm]
        return (r, c, a * ph[b])
    if nm == "x":
        return (r ^ (1 << op[1]), c, a)
    if nm == "cx":
        return (r ^ (((r >> op[1]) & 1) << op[2]), c, a)
    if nm in ("cz", "cs", "csdg"):
        s = ((r >> op[1]) & 1) & ((r >> op[2]) & 1)
        ph = np.array([1, {"cz": -1, "cs": 1j, "csdg": -1j}[nm]], dtype=complex)
        return (r, c, a * ph[s])
    if nm == "h":
        return _u1(S, op[1], _H, m)
    if nm == "ry":
        return _u1(S, op[1], _ry(op[2]), m)
    if nm == "ch":
        return _u1(S, op[2], _H, m, ctrl=op[1])
    lo, ph = _MONO[nm]
    q = op[1:4]
    li = np.zeros(len(r), dtype=np.int64)
    for i, w in enumerate(q):
        li |= ((r >> w) & 1) << i
    nl = lo[li]
    nr = r.copy()
    for i, w in enumerate(q):
        nr = (nr & ~(1 << w)) | (((nl >> i) & 1) << w)
    return (nr, c, a * ph[li])


def _srun(ops, S, m):
    for op in ops:
        S = _sapply(S, op, m)
    return S


def _sstart(ctx):
    st = np.asarray([int(s) for s in ctx.states], dtype=np.int64)
    return (st.copy(), np.arange(len(st), dtype=np.int64), np.ones(len(st), dtype=complex)), len(st)


def _dense(S, ntot, m):
    out = np.zeros((1 << ntot, m), dtype=complex)
    np.add.at(out, (S[0], S[1]), S[2])
    return out


def _inv(ops):
    out = []
    for op in reversed(ops):
        nm = op[0]
        if nm in ("ry", "rz"):
            out.append((nm, op[1], -op[2]))
        elif nm == "p":
            out.append(("p", op[1], (-op[2]) % 8))
        elif nm in ("s", "sdg", "cs", "csdg", "rccx", "rccxdg"):
            sw = {"s": "sdg", "sdg": "s", "cs": "csdg", "csdg": "cs", "rccx": "rccxdg", "rccxdg": "rccx"}[nm]
            out.append((sw,) + tuple(op[1:]))
        else:
            out.append(op)
    return out


def _classical(S, wires, m):
    """{wire: 0/1 vector over the code columns} for the wires that are classical on every column"""
    r, c, a = S
    tot = np.bincount(c, minlength=m)
    res = {}
    for w in wires:
        one = np.bincount(c, weights=((r >> w) & 1).astype(float), minlength=m)
        if np.all((one == 0) | (one == tot)):
            res[w] = (one > 0).astype(np.int64)
    return res


def _slots(ops, ntot, S0, m):
    """distinct non-constant classical wire-time functions of the code columns: [(position, wire, y)]"""
    out, seen = [], set()
    S = S0
    for pos in range(len(ops) + 1):
        if pos > 0:
            op = ops[pos - 1]
            S = _sapply(S, op, m)
            touched = () if op[0] == "p" else _q3(op)
        else:
            touched = range(ntot)
        if not touched:
            continue
        for w, y in _classical(S, touched, m).items():
            k1, k2 = y.tobytes(), (1 - y).tobytes()
            if k1 in seen or k2 in seen or not y.any() or y.all():
                continue
            seen.add(k1)
            out.append((pos, w, y))
    return out


def _cmat(S, st, m):
    """the code-row block <st_i| S |col j> and the leak (norm outside the code rows)"""
    r, c, a = S
    pos = {s: i for i, s in enumerate(st)}
    idx = np.array([pos.get(int(x), -1) for x in r], dtype=np.int64)
    inside = idx >= 0
    M = np.zeros((m, m), dtype=complex)
    np.add.at(M, (idx[inside], c[inside]), a[inside])
    leak = np.bincount(c[~inside], weights=np.abs(a[~inside]) ** 2, minlength=m)
    return M, leak


def _solve_phases(ctx, W0, Rf, S0, m, sl, thetas=(0.37, -0.91)):
    """Z/8 phases on the slots of W0 (prefix) and of W0^dag (suffix) making W0^dag R' W0 exact on the
    code columns at two generic angles; [(side, pos, wire, k)] or None"""
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h, dtype=complex)
    Winv = _inv(W0)
    SW = _srun(W0, S0, m)
    Y = np.array([y for _, _, y in sl]) if sl else np.zeros((0, m), dtype=np.int64)
    K = len(sl)
    rowsA, rhs = [], []
    g = None
    for th in thetas:
        Mc, leak = _cmat(_srun(Rf(th) + Winv, SW, m), st, m)
        if np.abs(leak).max() > 1e-9:
            return None
        T = _tgt(ctx, th)
        if np.abs(np.abs(Mc) - np.abs(T)).max() > 1e-8:
            return None
        I, J = np.nonzero(np.abs(T) > 1e-9)
        ratio = T[I, J] / Mc[I, J]
        if g is None:
            g = np.angle(ratio[np.argmax(np.abs(T[I, J]))])
        d = (np.angle(ratio) - g) / (math.pi / 4)
        dr = np.round(d)
        if np.abs(d - dr).max() > 1e-6:
            return None
        rowsA.append(np.concatenate([Y[:, J].T, Y[:, I].T], 1))
        rhs.append(dr.astype(np.int64) % 8)
    Ab = np.unique(np.concatenate([np.concatenate(rowsA, 0), np.concatenate(rhs)[:, None]], 1), axis=0)
    A, b = Ab[:, :-1], Ab[:, -1]
    x = _solve_mod8(A, b)
    if x is None:
        return None
    x = _prune8(A, b, x)
    res = []
    for v in np.nonzero(x)[0]:
        pos, w, _ = sl[v % K]
        res.append((0 if v < K else 1, pos, w, int(x[v])))
    return res


_TGT = {}


def _tgt(ctx, theta):
    h = np.ascontiguousarray(np.asarray(ctx.h, dtype=complex))
    key = (h.shape, hash(h.tobytes()), float(theta))
    if key not in _TGT:
        if len(_TGT) > 8:
            _TGT.clear()
        _TGT[key] = _target(h, theta)
    return _TGT[key]


def _verify(ctx, ops, theta, tol=1e-9):
    S0, m = _sstart(ctx)
    st = [int(s) for s in ctx.states]
    Mc, leak = _cmat(_srun(ops, S0, m), st, m)
    if np.abs(leak).max() > tol:
        return False
    T = _tgt(ctx, theta)
    ph = np.vdot(T.ravel(), Mc.ravel())
    ph = ph / abs(ph) if abs(ph) > 1e-12 else 1.0
    return np.abs(Mc - ph * T).max() < tol


# ---------------------------------------------------------------- open parity walks
def _hk_paths(nodes, starts, ends):
    """Held-Karp over the walk nodes with per-node start/end costs; [(cost, path, start_i, end_i)]"""
    k = len(nodes)
    D = np.array([[_pc(a ^ b) for b in nodes] for a in nodes], dtype=np.int64)
    INF = 10 ** 9
    N = 1 << k
    dp = np.full((N, k), INF, dtype=np.int64)
    pr = np.full((N, k), -1, dtype=np.int64)
    for i, c in starts.items():
        dp[1 << i, i] = c
    for S in range(1, N):
        row = dp[S]
        if row.min() >= INF:
            continue
        cand = row[:, None] + D
        bi = np.argmin(cand, axis=0)
        bc = cand[bi, np.arange(k)]
        for j in range(k):
            if (S >> j) & 1:
                continue
            T = S | (1 << j)
            if bc[j] < dp[T, j]:
                dp[T, j] = bc[j]
                pr[T, j] = bi[j]
    out = []
    full = N - 1
    for e, c in ends.items():
        if dp[full, e] >= INF:
            continue
        path, S, i = [], full, e
        while i != -1:
            path.append(i)
            pi = pr[S, i]
            S ^= 1 << i
            i = pi
        path = path[::-1]
        out.append((int(dp[full, e] + c), [nodes[x] for x in path], path[0], e))
    out.sort(key=lambda x: x[0])
    return out


def _heur_paths(nodes, starts, ends):
    cyc = _tour2([mk for mk in nodes if mk], exact_max=0)[1]
    seq = [nodes.index(mk) for mk in cyc]
    if 0 in nodes:
        seq = [nodes.index(0)] + seq
    out = []
    D = lambda a, b: _pc(nodes[a] ^ nodes[b])
    for direction in (seq, seq[::-1]):
        for r in range(len(direction)):
            p = direction[r:] + direction[:r]
            c = starts[p[0]] + sum(D(p[i], p[i + 1]) for i in range(len(p) - 1)) + ends[p[-1]]
            out.append((c, [nodes[x] for x in p], p[0], p[-1]))
    out.sort(key=lambda x: x[0])
    return out


_WALSH_CACHE = {}
_SLACK = 3
_COLLECT = None  # optional list that records every exact plan an evaluation meets (offline tie analysis)
_TFIX = {"rccx": 4, "rccxdg": 4, "mg": 4, "ch": 2, "ccx": 7}


def _score(ops):
    """(CX, arbitrary-angle rotations, fixed T gates): the cost key without reference to the angle"""
    nrot = sum(1 for o in ops if o[0] in ("rz", "ry"))
    tfix = sum(_TFIX.get(o[0], 0) for o in ops) + sum(1 for o in ops if o[0] == "p" and o[2] % 2)
    return (_cx3(ops), nrot, tfix)


def _evaluate(ctx, W0, nanc, L, max_pats=3, tried=8, bound=None):
    """frame W0 -> (cost, plan) with plan in the hint layout (W0, nanc, L, rest, c0, coef, path, s0, e0, phs):
    complex pair form, reachable sign patterns, sparse Walsh fits, open walks whose ends are representable
    masks, one Z/8 phase solve; or None"""
    ntot = ctx.n_data + nanc
    if ntot > 14:
        return None
    S0, m = _sstart(ctx)
    SW = _srun(W0, S0, m)
    WC = _dense(SW, ntot, m)
    hs = _Hs(np.asarray(ctx.h, dtype=complex))
    pf = _pair_form(WC, hs, L, ntot)
    if pf is None:
        return None
    rest, idx, kappa, base = pf
    sl = _slots(W0, ntot, S0, m)
    pats = _sign_patterns(kappa, base, L, sl, WC)
    if not pats:
        return None
    bright = np.abs(kappa) > 1e-12
    rng = np.random.default_rng(1)
    scored = []
    for bits, cl in pats.items():
        sg = np.zeros(len(kappa))
        sg[bright] = np.abs(kappa[bright]) * (1 - 2 * np.array(bits))
        vb = _vbases(idx, sg, len(rest), rng, ntries=1)[0]
        scored.append((len(vb), len(cl), bits, sg))
    scored.sort(key=lambda x: (x[0], x[1]))
    fits = []
    fw = 2 * _cx3(W0)
    for _, _, bits, sg in scored[:max_pats]:
        wk = (len(rest), idx.tobytes(), np.round(sg, 9).tobytes())
        if wk not in _WALSH_CACHE:
            _WALSH_CACHE[wk] = _walsh2(idx, sg, len(rest))
        fit = _WALSH_CACHE[wk]
        if fit is not None:
            fits.append((fit[0], fit, bits))
    fits.sort(key=lambda x: x[0])
    cls = _classical(SW, range(ntot), m)
    Lf = cls.get(L)
    Ys = np.array([y for _, _, y in sl] + [np.ones(m, dtype=np.int64)]).T
    repc, repf = {}, {}

    def rep(mk):
        if mk not in repc:
            ok = Lf is not None
            e = np.zeros(m, dtype=np.int64)
            for i in range(len(rest)):
                if ok and (mk >> i) & 1:
                    if rest[i] not in cls:
                        ok = False
                    else:
                        e ^= cls[rest[i]]
            if ok:
                f4 = ((4 * Lf * e) % 8).astype(np.int64)
                fk = f4.tobytes()
                if fk not in repf:
                    Ab = np.unique(np.concatenate([Ys, f4[:, None]], 1), axis=0)
                    repf[fk] = _solve_mod8(Ab[:, :-1], Ab[:, -1]) is not None
                ok = repf[fk]
            repc[mk] = ok
        return repc[mk]
    nb = len(rest)
    best = None
    for _, fit, bits in fits:
        cost, c0, terms, order = fit
        coef = dict(terms)
        nodes = list(coef) + ([0] if abs(c0) > 1e-12 else [])
        if len(nodes) > 22:
            continue
        cand = set()
        for mk in nodes:
            cand.add(mk)
            for i in range(nb):
                cand.add(mk ^ (1 << i))
        reps = [0] + [r for r in sorted(cand) if r and _pc(r) <= 4 and rep(r)]
        starts, ends, sarg = {}, {}, {}
        for i, mk in enumerate(nodes):
            c, r = min((_pc(mk ^ r), r) for r in reps)
            starts[i] = ends[i] = c
            sarg[i] = r
        variants = _hk_paths(nodes, starts, ends) if len(nodes) <= 13 else _heur_paths(nodes, starts, ends)
        done = False
        for c, path, si, ei in variants[:tried]:
            lim = best[0][0] if best is not None else bound
            if lim is not None and fw + c >= lim + _SLACK:
                break
            s0, e0 = sarg[si], sarg[ei]
            trials = [(s0, e0, c)]
            for s1, e1 in ((s0, 0), (0, e0), (0, 0)):
                if (s1, e1) != (s0, e0) and (s1, e1) not in [(t[0], t[1]) for t in trials]:
                    c1 = c - starts[si] - ends[ei] + (starts[si] if s1 else _pc(path[0])) + (ends[ei] if e1 else _pc(path[-1]))
                    trials.append((s1, e1, c1))
            for s1, e1, c1 in trials:
                if lim is not None and fw + c1 >= lim + _SLACK:
                    continue
                Rf = lambda th, path=path, s1=s1, e1=e1: _rot_ops3(L, rest, th, c0, coef, path, s1, e1)
                phs = _solve_phases(ctx, W0, Rf, S0, m, sl)
                if phs is None:
                    continue
                plan = (W0, nanc, L, rest, c0, coef, path, s1, e1, phs)
                ops = _assemble3(ctx, plan, 0.37)
                sc = _score(ops)
                if _COLLECT is not None:
                    _COLLECT.append((sc, plan, bits))
                if (best is None or sc < best[0]) and _verify(ctx, ops, 0.37):
                    best = (sc, plan, bits, sorted(coef))
                done = True
                break
            if done:
                break
    return best


def _assemble3(ctx, plan, theta):
    W0, nanc, L, rest, c0, coef, path, s0, e0, phs = plan
    pre, suf = _place(W0, phs)
    return _peep3(pre + _rot_ops3(L, rest, theta, c0, coef, path, s0, e0) + suf)


def _from_hint(ctx, hint):
    """rebuild the hinted frame, sign pattern, Walsh support and walk; every step is checked exactly"""
    tag, cspec, bits, masks, path, s0, e0 = hint
    fam, three = _frames(ctx, [tag[0]], [tag[1]], (tag[2],), [tag[3]], [tag[4]])
    if len(fam) != 1:
        return None
    pre, L, q, vx, vy, ph, nanc, _ = fam[0]
    cores = _canon_cores(L, q, vx, vy, three) if cspec[0] == "c" else _core_family(L, q, vx, vy, three)
    if cspec[1] >= len(cores):
        return None
    W0 = pre + cores[cspec[1]] + ph
    ntot = ctx.n_data + nanc
    if ntot > 14:
        return None
    S0, m = _sstart(ctx)
    WC = _dense(_srun(W0, S0, m), ntot, m)
    pf = _pair_form(WC, _Hs(np.asarray(ctx.h, dtype=complex)), L, ntot)
    if pf is None:
        return None
    rest, idx, kappa, base = pf
    sl = _slots(W0, ntot, S0, m)
    if tuple(bits) not in _sign_patterns(kappa, base, L, sl, WC):
        return None
    bright = np.abs(kappa) > 1e-12
    sg = np.zeros(len(kappa))
    sg[bright] = np.abs(kappa[bright]) * (1 - 2 * np.array(bits))
    fs = _fit_support(idx, sg, len(rest), masks)
    if fs is None:
        return None
    c0, coef = fs
    need = set(coef) | ({0} if abs(c0) > 1e-12 else set())
    if set(path) != need or len(path) != len(need):
        return None
    Rf = lambda th: _rot_ops3(L, rest, th, c0, coef, path, s0, e0)
    phs = _solve_phases(ctx, W0, Rf, S0, m, sl)
    if phs is None:
        return None
    return (W0, nanc, L, rest, c0, coef, path, s0, e0, phs)


# ==============================================================================================
# hint-free planner: a roles-derived recipe (no per-case data), evaluated exactly; a wider scan of the
# whole frame family if the recipe finds nothing; the production circuit as the last resort
# ==============================================================================================
def _frames(ctx, flag_sets, porients, lss, lvs, jws):
    """frame prefixes [(pre, L, q, vx, vy, ph, nanc, tag)] of the v3 family restricted to the given options"""
    L, ends, pure = _ends(ctx)
    n = ctx.n_data
    vx, vy = ends["x"]["v"], ends["y"]["v"]
    h = np.asarray(ctx.h)
    ph = [("s", L)] if np.abs(h.imag).max() > np.abs(h.real).max() else []
    three = [s for s in ("x", "y") if len(ends[s]["o"]) == 2]
    out = []
    for fl in flag_sets:
        pre, a, flags = [], n, {}
        for s, (k, w, pol, sg) in zip(three, fl):
            if k == "anc":
                flags[s] = a
                pre += _rcpol(ends[s]["o"][0], ends[s]["o"][1], a, pol[0], pol[1], "rccx")
                a += 1
        if any(ends[s]["sq"] is not None and s not in flags for s in three):
            continue
        for s, (k, w, pol, sg) in zip(three, fl):
            if ends[s]["sq"] is not None:
                pre += _ccry(flags[s], L, ends[s]["v"], -2 * ends[s]["sq"] + 2 * math.pi * sg)
        for s, (k, w, pol, sg) in zip(three, fl):
            if k == "data":
                pre += _rcpol(ends[s]["o"][0], ends[s]["o"][1], w, pol[0], pol[1], "mg")
        for porient in porients:
            pw, par = {}, {}
            for s in ("x", "y"):
                oo = ends[s]["o"]
                if len(oo) == 1:
                    pw[s], par[s] = oo[0], None
                else:
                    src, dst = (oo[0], oo[1]) if porient[three.index(s)] == 0 else (oo[1], oo[0])
                    par[s], pw[s] = (src, dst), dst
            for Ls in lss:
                oth = "y" if Ls == "x" else "x"
                for lv in lvs:
                    if lv in ("B", "QB") and par[Ls] is None:
                        continue
                    q = pw[oth]
                    stat = [("cx",) + par[oth]] if par[oth] is not None else []
                    own = [("cx",) + par[Ls]] if par[Ls] is not None else []
                    if lv == "M":
                        stat += own + [("cx", pw[Ls], q), ("cx", q, L)]
                    elif lv == "M2":
                        stat += own + [("cx", pw[Ls], L), ("cx", pw[Ls], q), ("cx", q, L)]
                    elif lv == "Q":
                        stat += own + [("cx", pw[Ls], L), ("cx", pw[oth], pw[Ls])]
                        q = pw[Ls]
                    elif lv == "QB":
                        sa, sb = par[Ls]
                        stat += [("cx", sa, L), ("cx", sa, sb), ("cx", sb, L), ("cx", sa, L), ("cx", pw[oth], sb)]
                        q = sb
                    elif lv == "direct":
                        stat += own + [("cx", pw[Ls], L), ("cx", pw[Ls], q)]
                    else:
                        sa, sb = par[Ls]
                        stat += [("cx", sa, L), ("cx", sa, sb), ("cx", sb, L), ("cx", sa, L), ("cx", pw[Ls], q)]
                    for jw in jws:
                        if jw and jw[0] == "c":
                            jz = [("cx", jw[1], jw[2]), ("cz", jw[2], L)]
                        else:
                            jz = [("cz", w, L) for w in jw]
                        out.append((jz + pre + stat, L, q, vx, vy, ph, a - n, (tuple(fl), tuple(porient), Ls, lv, tuple(jw))))
    return out, three


def _canon_cores(L, q, vx, vy, three):
    """the pivot core by the roles: Bell CX(vx -> vy).CH(vy -> vx), real Margolus on (not L', not q) -> vy with
    both target polarities, optional Z gauge on vy, and the CZ(L', vx).CH(vy -> vx) tail iff an end is
    3-valent (it separates the dark intertwiner states)"""
    out = []
    for zz in ([], [("z", vy)]):
        for pt in (0, 1):
            core = zz + [("cx", vx, vy), ("ch", vy, vx)] + _mg(L, q, vy, 1, 1, pt)
            if three:
                core += [("cz", L, vx), ("ch", vy, vx)]
            out.append(core)
    return out


def _jw_options(ctx, L, merged=False):
    """JW sign gates CZ(j, L) on one or two between wires (merged: CX(a -> b).CZ(b, L) pairs as well)"""
    btw = [w for grp in ctx.roles["between"] for w in grp if w != L]
    _, _, pure = _ends(ctx)
    out = [(w,) for w in btw] + list(itertools.combinations(btw, 2))
    if merged:
        out += [("c", a, b) for a in btw for b in btw if a != b and b in pure]
    return out


def _valid_frames(ctx, fam, three, core_fn, cap):
    """(2 frame CX, W0, nanc, L, tag, core index) for the frames whose image has the complex pivot pair form"""
    S0, m = _sstart(ctx)
    hs = _Hs(np.asarray(ctx.h, dtype=complex))
    out = []
    tests = 0
    for pre, L, q, vx, vy, ph, nanc, tag in fam:
        ntot = ctx.n_data + nanc
        if ntot > 14:
            continue
        SP = _srun(pre, S0, m)
        for ci, core in enumerate(core_fn(L, q, vx, vy, three)):
            if tests >= cap:
                return out
            tests += 1
            W0 = pre + core + ph
            WC = _dense(_srun(core + ph, SP, m), ntot, m)
            if _pair_form(WC, hs, L, ntot) is not None:
                out.append((2 * _cx3(W0), W0, nanc, L, tag, ci))
    return out


def _plan_general(ctx, n_eval=4, n_jw=4, cap=24, n_full=2):
    L, ends, pure = _ends(ctx)
    three = [s for s in ("x", "y") if len(ends[s]["o"]) == 2]
    fl_opts = []
    for s in three:
        if ends[s]["sq"] is not None:
            fl_opts.append([("anc", None, (0, 0), 0)])
        else:
            fl_opts.append([("none", None, (0, 0), 0), ("anc", None, (0, 0), 0)])
    flag_sets = list(itertools.product(*fl_opts))
    p0 = [tuple(0 for _ in three)]
    lvs = ["direct", "B", "Q", "M", "M2", "QB"]
    best = None
    # stage 1: recipe frames without JW sign gates, canonical cores
    fam, _ = _frames(ctx, flag_sets, p0, ("x",), lvs, [()])
    cand = _valid_frames(ctx, fam, three, _canon_cores, 400)
    cand.sort(key=lambda c: c[0])
    stage1 = []
    nev = since = 0
    for fc, W0, nanc, L_, tag, ci in cand:
        if best is not None and (fc >= best[0][0] or since >= n_eval):
            break
        if nev >= cap:
            break
        nev += 1
        since += best is not None
        ev = _evaluate(ctx, W0, nanc, L_, bound=best[0][0] if best else None)
        if ev is not None:
            stage1.append((ev[0], tag, ci))
            if best is None or ev[0] < best[0]:
                best = (ev[0], ev[1], (tag, ("c", ci), ev[2]))
    # stage 2: JW sign gates (single between wires on every near-best recipe frame, then pairs on the best)
    stage1.sort(key=lambda x: x[0])
    near = []
    for c, tag, ci in stage1:
        if c[0] <= stage1[0][0][0] + 1 and (tag, ci) not in near and len(near) < n_jw:
            near.append((tag, ci))
    jwo = _jw_options(ctx, L)
    quick = []
    for tag, ci in near:
        fam2, _ = _frames(ctx, [tag[0]], [tag[1]], (tag[2],), [tag[3]], jwo)
        for pre, L_, q, vx, vy, ph, nanc, tag2 in fam2:
            W0 = pre + _canon_cores(L_, q, vx, vy, three)[ci] + ph
            ev = _evaluate(ctx, W0, nanc, L_, max_pats=3, tried=3)
            if ev is not None:
                quick.append((ev[0], len(quick), W0, nanc, L_, tag2, ci))
                if best is None or ev[0] < best[0]:
                    best = (ev[0], ev[1], (tag2, ("c", ci), ev[2]))
    quick.sort(key=lambda x: (x[0], x[1]))
    for c, _, W0, nanc, L_, tag2, ci2 in quick[:n_full]:
        ev = _evaluate(ctx, W0, nanc, L_, bound=best[0][0] if best else None)
        if ev is not None and (best is None or ev[0] < best[0]):
            best = (ev[0], ev[1], (tag2, ("c", ci2), ev[2]))
    if best is not None:
        return best
    # wide scan: every flag / polarity / orientation / L-end / L-path option and the whole core family
    fl_w = []
    for s in three:
        if ends[s]["sq"] is not None:
            fl_w.append([("anc", None, (0, 0), sg) for sg in (0, 1)])
        else:
            pols = [(0, 0), (1, 0), (0, 1), (1, 1)]
            fl_w.append([("none", None, (0, 0), 0)] + [("anc", None, p, 0) for p in pols] +
                        [("data", w, p, 0) for w in pure for p in pols])
    fam, _ = _frames(ctx, list(itertools.product(*fl_w)), list(itertools.product((0, 1), repeat=len(three))),
                     ("x", "y"), lvs, [()])
    cand = _valid_frames(ctx, fam, three, _core_family, 3000)
    cand.sort(key=lambda c: c[0])
    for fc, W0, nanc, L_, tag, ci in cand[:cap]:
        if best is not None and fc >= best[0][0]:
            break
        ev = _evaluate(ctx, W0, nanc, L_, bound=best[0][0] if best else None)
        if ev is not None and (best is None or ev[0] < best[0]):
            best = (ev[0], ev[1], (tag, ("f", ci), ev[2]))
    return best


# ==============================================================================================
# structural hint table: key = a hash of the local problem (roles, code patterns, generator), so every
# link with the same local problem -- on any lattice -- finds its entry; entries are search results that
# are rebuilt and checked exactly, never trusted
# ==============================================================================================
def _signature(ctx):
    h = np.asarray(ctx.h, dtype=complex)
    I, J = np.nonzero(np.abs(h) > 1e-12)
    vals = np.round(np.concatenate([h[I, J].real, h[I, J].imag]) * 1e6).astype(np.int64)
    roles = ctx.roles
    rk = (roles["link"], roles["direction"], tuple(roles["x"]["links"]), roles["x"]["vertex"],
          tuple(roles["y"]["links"]), roles["y"]["vertex"], tuple(tuple(g) for g in roles["between"]))
    text = repr((ctx.n_data, rk, [int(s) for s in ctx.states], I.tolist(), J.tolist(), vals.tolist()))
    x = 0xCBF29CE484222325
    for ch in text.encode():
        x = ((x ^ ch) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return "%016x" % x

# search results keyed by the local-problem signature; among plans of equal (CX, rotations, fixed T) the one
# with the fewest gridsynth T at the nominal angle 0.37 was kept (offline tie-break; the skeleton is angle-free)
_HINTS = {
    # 2x2-hop0: (25, 9, 12)
    '485930fc023596d6': (((), (), 'x', 'direct', ()), ('c', 2), (1, 1, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 1, 0, 0, 1), [2, 3, 11, 14, 15, 18, 19, 30, 31], [3, 11, 15, 14, 30, 31, 19, 18, 2], 1, 0),
    # 2x2-hop1, 2x3-hop1, 2x4-hop1: (23, 9, 12)
    '75864645cf5d6fb5': (((), (), 'x', 'direct', ()), ('c', 0), (0, 0, 1, 0, 1, 0, 0, 1), [1, 5, 6, 7, 8, 9, 14, 15], [0, 8, 9, 15, 14, 6, 7, 5, 1], 0, 1),
    # 2x2-hop2: (25, 9, 12)
    'c5aa893b421ec75f': (((), (), 'x', 'direct', ()), ('c', 2), (1, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 0, 1, 0), [1, 3, 9, 13, 15, 17, 19, 29, 31], [3, 19, 17, 29, 31, 15, 13, 9, 1], 2, 0),
    # 2x2-hop3, 2x4-hop9: (23, 9, 12)
    'b94de6658f71847f': (((), (), 'x', 'direct', ()), ('c', 0), (1, 0, 0, 0, 0, 0, 1, 1), [1, 4, 6, 7, 8, 9, 14, 15], [0, 4, 6, 7, 15, 14, 8, 9, 1], 0, 1),
    # 2x3-hop0, 2x4-hop0: (46, 19, 24)
    'eefee799df38c91f': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', ()), ('c', 3), (1, 0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1), [2, 10, 11, 19, 26, 27, 34, 42, 43, 51, 59], [11, 43, 59, 51, 19, 27, 26, 10, 42, 34, 2], 9, 0),
    # 2x3-hop2, 2x4-hop2: (48, 19, 24)
    'c703f53429a93f69': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', (0,)), ('c', 3), (0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0), [4, 20, 22, 36, 38, 54, 68, 70, 84, 102, 118], [22, 20, 84, 68, 70, 102, 118, 54, 38, 36, 4], 18, 0),
    # 2x3-hop3, 2x4-hop6: (50, 19, 24)
    'f2ccb83729c89b7c': (((('anc', None, (0, 0), 0),), (0,), 'x', 'Q', (1, 3)), ('c', 3), (1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0), [8, 28, 44, 56, 60, 72, 88, 92, 104, 108, 120], [28, 92, 88, 120, 56, 60, 44, 108, 104, 72, 8], 20, 0),
    # 2x3-hop4, 2x4-hop4: (55, 24, 32)
    'ff0b2943d70fb713': (((('none', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'B', ()), ('c', 0), (0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), [4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60], [4, 12, 8, 24, 16, 20, 28, 60, 44, 36, 52, 48, 56, 40, 32, 0], 4, 0),
    # 2x3-hop5, 2x4-hop8: (36, 11, 24)
    '75a481a8c02f5e5e': (((('none', None, (0, 0), 0),), (0,), 'x', 'B', ()), ('c', 3), (1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0), [2, 10, 14, 18, 22, 30, 38, 42, 46, 50, 54], [14, 30, 22, 18, 50, 54, 38, 46, 42, 10, 2], 12, 0),
    # 2x3-hop6: (23, 9, 12)
    '52039fd9d969b7fb': (((), (), 'x', 'direct', ()), ('c', 0), (0, 1, 1, 1, 1, 1, 0, 0), [1, 4, 6, 7, 8, 9, 14, 15], [0, 4, 6, 7, 15, 14, 8, 9, 1], 0, 1),
    # 2x4-hop3: (71, 32, 32)
    '861ec7f1f2966c2c': (((('anc', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'direct', (1, 3)), ('c', 2), (1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0), [8, 12, 40, 44, 72, 76, 104, 108, 136, 140, 168, 172, 200, 204, 232, 236], [12, 44, 40, 104, 72, 76, 108, 236, 172, 140, 204, 200, 232, 168, 136, 8], 4, 0),
    # 2x4-hop5: (59, 24, 32)
    '064eae86969a1029': (((('none', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'B', (1,)), ('c', 2), (0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1), [8, 12, 40, 44, 72, 76, 104, 108, 136, 140, 168, 172, 200, 204, 232, 236], [12, 44, 40, 104, 72, 76, 108, 236, 172, 140, 204, 200, 232, 168, 136, 8], 4, 0),
    # 2x4-hop7: (55, 24, 32)
    '5996199f2f4d48ff': (((('none', None, (0, 0), 0), ('anc', None, (0, 0), 0)), (0, 0), 'x', 'B', ()), ('c', 0), (1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1), [4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60], [4, 12, 8, 24, 16, 20, 28, 60, 44, 36, 52, 48, 56, 40, 32, 0], 4, 0),
}


_MG_SEQ = ((1, 1), (0, 1), (1, 1), (0, 0), (1, -1), (0, 1), (1, -1))


def _lower_y(ops):
    """expand the real Margolus into its Ry(pi/4) / CX chain; every Ry is later emitted in the Y frame"""
    out = []
    for op in ops:
        if op[0] == "mg":
            c1, c2, t = op[1], op[2], op[3]
            for kind, a in _MG_SEQ:
                if kind:
                    out.append(("ry4", t, a))
                else:
                    out.append(("cx", c2 if a else c1, t))
        else:
            out.append(op)
    return out


def _emit(b, ops, wires):
    """emit; a run of Ry rotations on one wire, separated only by CX gates that target it (or X), is emitted
    as V'^dag (Rz chain) V' with V' = H Sdg H (V'^dag Y V' = Z, V' X V'^dag = X): same CX and rotations,
    fewer one-qubit layers"""
    yopen = set()

    def close(w):
        if w in yopen:
            q = wires[w]
            b.h(q)
            b.sdg(q)
            b.h(q)
            yopen.discard(w)
    for op in _lower_y(ops):
        nm = op[0]
        if nm in ("ry", "ry4"):
            w = op[1]
            q = wires[w]
            if w not in yopen:
                b.h(q)
                b.s(q)
                b.h(q)
                yopen.add(w)
            if nm == "ry4":
                b.t(q) if op[2] > 0 else b.tdg(q)
            else:
                b.rz(op[2], q)
            continue
        touched = _q3(op)
        for w in list(yopen):
            if w in touched and not ((nm == "cx" and op[2] == w) or nm == "x"):
                close(w)
        if nm in ("h", "x", "z", "s", "sdg"):
            getattr(b, nm)(wires[op[1]])
        elif nm == "rz":
            b.rz(op[2], wires[op[1]])
        elif nm == "p":
            for g in _PGATES[op[2] % 8]:
                getattr(b, g)(wires[op[1]])
        elif nm in ("cx", "cz", "ch"):
            getattr(b, nm)(wires[op[1]], wires[op[2]])
        elif nm in ("rccx", "rccxdg"):
            # the relative-phase Toffoli is an involution
            b.rccx(wires[op[1]], wires[op[2]], wires[op[3]])
        elif nm == "ccx":
            b.ccx(wires[op[1]], wires[op[2]], wires[op[3]])
        else:
            raise ValueError(nm)
    for w in list(yopen):
        close(w)


_PLANS = {}
_USE_HINTS = True


def _plan_for(ctx):
    key = (_signature(ctx), _USE_HINTS)
    if key in _PLANS:
        return _PLANS[key]
    plan = None
    hint = _HINTS.get(key[0]) if _USE_HINTS else None
    if hint is not None:
        plan = _from_hint(ctx, hint)
        if plan is not None and not _verify(ctx, _assemble3(ctx, plan, 0.37), 0.37):
            plan = None
    if plan is None:
        g = _plan_general(ctx)
        plan = g[1] if g is not None else None
    _PLANS[key] = plan
    return plan




# ==============================================================================================
# post-processing of the emitted gate list (exact rewrites only, angle-independent structure):
#   1. lowering of the macros to cx h s sdg t tdg x z rz (CZ with its H on the wire that is not the pivot)
#   2. phase folding over path variables: every diagonal phase is a term on the affine parity its wire
#      holds; equal parities are merged at their first occurrence.  A rotation whose angle does not depend
#      on theta and is an even multiple of pi/12 (the Clebsch Givens rz(+-pi/6)) is moved by pi/4 into the
#      odd pi/12 class, compensated by one T^-1 on the same parity (gridsynth: 58 + 1 T instead of 62)
#   3. cancellation of adjacent h.h, x.x, cx.cx
#   4. commutation-aware ASAP layering (Z-type / X-type per wire), forward and on the reversed list
# The gate pattern (names and wires) is computed from the plan alone, so the skeleton is the same at every
# angle; only rz angles carry theta.
# ==============================================================================================
_PK = {"t": 1, "s": 2, "z": 4, "sdg": 6, "tdg": 7}
_KG = {0: (), 1: ("t",), 2: ("s",), 3: ("s", "t"), 4: ("z",), 5: ("z", "t"), 6: ("sdg",), 7: ("tdg",)}
_Q4 = math.pi / 4


class _Rec:
    """records the Builder calls of _emit"""

    def __init__(self):
        self.g = []

    def _add(self, nm, qs, p=None):
        self.g.append((nm, tuple(qs), p))

    def h(self, q): self._add("h", (q,))
    def x(self, q): self._add("x", (q,))
    def z(self, q): self._add("z", (q,))
    def s(self, q): self._add("s", (q,))
    def sdg(self, q): self._add("sdg", (q,))
    def t(self, q): self._add("t", (q,))
    def tdg(self, q): self._add("tdg", (q,))
    def rz(self, a, q): self._add("rz", (q,), a)
    def cx(self, c, t): self._add("cx", (c, t))
    def cz(self, a, b): self._add("cz", (a, b))
    def ch(self, c, t): self._add("ch", (c, t))
    def rccx(self, a, b, t): self._add("rccx", (a, b, t))
    def ccx(self, a, b, t): self._add("ccx", (a, b, t))


def _lower_basis(gates, avoid):
    out = []
    for nm, qs, p in gates:
        if nm == "cz":
            a, b = qs
            if b in avoid and a not in avoid:
                a, b = b, a
            out += [("h", (b,), None), ("cx", (a, b), None), ("h", (b,), None)]
        elif nm == "ch":
            c, t = qs
            out += [("s", (t,), None), ("h", (t,), None), ("t", (t,), None), ("cx", (c, t), None),
                    ("tdg", (t,), None), ("h", (t,), None), ("sdg", (t,), None)]
        elif nm == "rccx":
            a, b, t = qs
            out += [("h", (t,), None), ("t", (t,), None), ("cx", (b, t), None), ("tdg", (t,), None),
                    ("cx", (a, t), None), ("t", (t,), None), ("cx", (b, t), None), ("tdg", (t,), None),
                    ("h", (t,), None)]
        elif nm == "ccx":
            a, b, t = qs
            out += [("h", (t,), None), ("cx", (b, t), None), ("tdg", (t,), None), ("cx", (a, t), None),
                    ("t", (t,), None), ("cx", (b, t), None), ("tdg", (t,), None), ("cx", (a, t), None),
                    ("t", (b,), None), ("t", (t,), None), ("h", (t,), None), ("cx", (a, b), None),
                    ("t", (a,), None), ("tdg", (b,), None), ("cx", (a, b), None)]
        else:
            out.append((nm, qs, p))
    return out


def _fold(gates, n):
    """gates with rz parameter (angle at theta, angle at a second theta); returns the folded list"""
    nv = n
    par = [(1 << q, 0) for q in range(n)]
    groups = {}
    out = []
    for nm, qs, p in gates:
        if nm in _PK or nm == "rz":
            q = qs[0]
            m, cst = par[q]
            k = _PK.get(nm, 0)
            r = p if nm == "rz" else (0.0, 0.0)
            if cst:
                k, r = (-k) % 8, (-r[0], -r[1])
            if m not in groups:
                groups[m] = [0, 0.0, 0.0, 0]
                out.append(("PH", m, None))
            g = groups[m]
            g[0] = (g[0] + k) % 8
            g[1] += r[0]
            g[2] += r[1]
            g[3] += 1 if nm == "rz" else 0
            continue
        if nm == "cx":
            c, t = qs
            par[t] = (par[t][0] ^ par[c][0], par[t][1] ^ par[c][1])
        elif nm == "x":
            par[qs[0]] = (par[qs[0]][0], par[qs[0]][1] ^ 1)
        elif nm == "h":
            par[qs[0]] = (1 << nv, 0)
            nv += 1
        else:
            raise ValueError(nm)
        out.append((nm, qs, p))
    nv = n
    par = [(1 << q, 0) for q in range(n)]
    res = []
    for nm, qs, p in out:
        if nm == "PH":
            m = qs
            k, r, r2, nrot = groups[m]
            q = next(qq for qq in range(n) if par[qq][0] == m)
            if par[q][1]:
                k, r, r2 = (-k) % 8, -r, -r2
            dep = abs(r - r2) > 1e-12
            if nrot and (dep or abs(math.remainder(r, 2 * math.pi)) > 1e-12):
                kc, kt = (k // 2) * 2, k % 2
                ang = math.remainder(r + kc * _Q4, 4 * math.pi)
                u = ang / (math.pi / 12)
                mu = int(round(u))
                if not dep and abs(u - mu) < 1e-9 and mu % 3 == 0:
                    for gname in _KG[(mu // 3 + kt) % 8]:
                        res.append((gname, (q,), None))
                elif not dep and abs(u - mu) < 1e-9 and mu % 2 == 0:
                    res.append(("rz", (q,), ang + _Q4))
                    if not kt:
                        res.append(("tdg", (q,), None))
                else:
                    res.append(("rz", (q,), ang))
                    if kt:
                        res.append(("t", (q,), None))
            else:
                if nrot:
                    k = (k + int(round(math.remainder(r, 2 * math.pi) / _Q4))) % 8
                for gname in _KG[k % 8]:
                    res.append((gname, (q,), None))
            continue
        if nm == "cx":
            c, t = qs
            par[t] = (par[t][0] ^ par[c][0], par[t][1] ^ par[c][1])
        elif nm == "x":
            par[qs[0]] = (par[qs[0]][0], par[qs[0]][1] ^ 1)
        elif nm == "h":
            par[qs[0]] = (1 << nv, 0)
            nv += 1
        res.append((nm, qs, p))
    return res


def _cancel1(gates):
    changed = True
    while changed:
        changed = False
        last = {}
        kill = set()
        for i, (nm, qs, p) in enumerate(gates):
            prev = [last.get(q) for q in qs]
            j = prev[0]
            if (nm in ("h", "x") or (nm == "cx" and prev[0] == prev[1])) and j is not None and j not in kill \
                    and gates[j][0] == nm and gates[j][1] == qs:
                kill.update((i, j))
                changed = True
                for q in qs:
                    last.pop(q, None)
                continue
            for q in qs:
                last[q] = i
        if kill:
            gates = [g for i, g in enumerate(gates) if i not in kill]
    return gates


_C1 = {"h": np.array([[1, 1], [1, -1]], dtype=complex) / math.sqrt(2), "s": np.diag([1, 1j]),
       "sdg": np.diag([1, -1j]), "z": np.diag([1.0 + 0j, -1]), "x": np.array([[0, 1], [1, 0]], dtype=complex)}


def _ckey(U):
    k = np.argmax(np.abs(U.ravel()) > 1e-9)
    V = U / (U.ravel()[k] / abs(U.ravel()[k]))
    return tuple(np.round(V.ravel(), 6).tolist())


def _cwords():
    """shortest words over h s sdg z x for the 24 one-qubit Cliffords (up to phase)"""
    words = {_ckey(np.eye(2, dtype=complex)): ()}
    frontier = [((), np.eye(2, dtype=complex))]
    while frontier:
        nxt = []
        for w, U in frontier:
            for g in ("h", "s", "sdg", "z", "x"):
                V = _C1[g] @ U
                kk = _ckey(V)
                if kk not in words:
                    words[kk] = w + (g,)
                    nxt.append((w + (g,), V))
        frontier = nxt
    return words


_CWORDS = _cwords()


def _cliffmin(gates):
    """replace every run of one-qubit Clifford gates on a wire (no other gate on that wire in between) by a
    shortest equivalent word"""
    runs = {}
    out = []
    for nm, qs, p in gates:
        if nm in _C1:
            q = qs[0]
            if q in runs:
                runs[q][1].append(nm)
                continue
            runs[q] = [len(out), [nm]]
            out.append(None)
            continue
        for q in qs:
            if q in runs:
                pos, seq = runs.pop(q)
                out[pos] = (q, seq)
        out.append((nm, qs, p))
    for q, (pos, seq) in runs.items():
        out[pos] = (q, seq)
    res = []
    for item in out:
        if item is None:
            continue
        if len(item) == 2:
            q, seq = item
            U = np.eye(2, dtype=complex)
            for g in seq:
                U = _C1[g] @ U
            w = _CWORDS[_ckey(U)]
            if len(w) > len(seq):
                w = tuple(seq)
            res += [(g, (q,), None) for g in w]
        else:
            res.append(item)
    return res


def _gtypes(nm, qs):
    if nm == "cx":
        return {qs[0]: "Z", qs[1]: "X"}
    if nm in _PK or nm == "rz":
        return {qs[0]: "Z"}
    if nm == "x":
        return {qs[0]: "X"}
    return {q: "G" for q in qs}


def _asap(gates, n):
    occ = [set() for _ in range(n)]
    lastb = [{"Z": -1, "X": -1, "G": -1} for _ in range(n)]
    placed = []
    for idx, (nm, qs, p) in enumerate(gates):
        ty = _gtypes(nm, qs)
        start = 0
        for q, t in ty.items():
            lb = lastb[q]
            b = max(lb.values()) if t == "G" else max(lb["X" if t == "Z" else "Z"], lb["G"])
            start = max(start, b + 1)
        lay = start
        while any(lay in occ[q] for q in qs):
            lay += 1
        for q, t in ty.items():
            occ[q].add(lay)
            lastb[q][t] = max(lastb[q][t], lay)
        placed.append((lay, idx))
    placed.sort()
    depth = 1 + placed[-1][0] if placed else 0
    return [gates[i] for _, i in placed], depth


def _schedule(gates, n, rounds=3):
    best, bd = _asap(gates, n)
    cur = best
    for _ in range(rounds):
        r, _ = _asap(cur[::-1], n)
        cur, d = _asap(r[::-1], n)
        if d < bd:
            best, bd = cur, d
    return best


def _record(ops, n):
    rec = _Rec()
    _emit(rec, ops, list(range(n)))
    return rec.g


def _post(ctx, plan, theta):
    """the post-processed basis gate list of the plan at theta (structure fixed by the plan)"""
    n = ctx.n_data + plan[1]
    L = plan[2]
    g1 = _lower_basis(_record(_assemble3(ctx, plan, theta), n), {L})
    g2 = _lower_basis(_record(_assemble3(ctx, plan, theta + 0.2137), n), {L})
    if len(g1) != len(g2) or any(a[0] != b[0] or a[1] != b[1] for a, b in zip(g1, g2)):
        return None
    g = [(a[0], a[1], (a[2], b[2]) if a[0] == "rz" else None) for a, b in zip(g1, g2)]
    return _schedule(_cliffmin(_cancel1(_fold(g, n))), n)


def _as_ops(gates):
    out = []
    for nm, qs, p in gates:
        if nm == "cx":
            out.append(("cx", qs[0], qs[1]))
        elif nm in ("h", "x"):
            out.append((nm, qs[0]))
        elif nm in _PK:
            out.append(("p", qs[0], _PK[nm]))
        elif nm == "rz":
            out.append(("rz", qs[0], p))
        else:
            raise ValueError(nm)
    return out


def _ccry_blocks(W0):
    """start indices of the C2Ry multiplexers (ry, cx(t), ry, cx(c), ry, cx(t), ry, cx(c)) in a frame"""
    out = []
    i = 0
    while i + 8 <= len(W0):
        w = W0[i:i + 8]
        if all(w[j][0] == "ry" for j in (0, 2, 4, 6)) and all(w[j][0] == "cx" for j in (1, 3, 5, 7)):
            v = w[0][1]
            t, c = w[1][1], w[3][1]
            if (all(w[j][1] == v for j in (0, 2, 4, 6)) and all(w[j][2] == v for j in (1, 3, 5, 7))
                    and w[5][1] == t and w[7][1] == c and t != c):
                out.append(i)
                i += 8
                continue
        i += 1
    return out


def _reorder(ctx, plan, flips):
    """the plan with the C2Ry multiplexers walked in the other control order where flips[k] (same unitary: the
    multiplexer angle a(1 - Z_t - Z_c + Z_t Z_c) is symmetric in t and c); Z/8 phases solved again"""
    W0, nanc, L, rest, c0, coef, path, s0, e0, phs = plan
    W1 = list(W0)
    for k, i in enumerate(_ccry_blocks(W0)):
        if k < len(flips) and flips[k]:
            t, c = W0[i + 1][1], W0[i + 3][1]
            for j in (1, 5):
                W1[i + j] = ("cx", c, W0[i + j][2])
            for j in (3, 7):
                W1[i + j] = ("cx", t, W0[i + j][2])
    if W1 == list(W0):
        return plan
    S0, m = _sstart(ctx)
    sl = _slots(W1, ctx.n_data + nanc, S0, m)
    Rf = lambda th: _rot_ops3(L, rest, th, c0, coef, path, s0, e0)
    ph1 = _solve_phases(ctx, W1, Rf, S0, m, sl)
    if ph1 is None:
        return None
    p1 = (W1, nanc, L, rest, c0, coef, path, s0, e0, ph1)
    return p1 if _verify(ctx, _assemble3(ctx, p1, 0.37), 0.37) else None


def _gl_depth(gl):
    lay = {}
    for nm, qs, p in gl:
        d = 1 + max(lay.get(q, 0) for q in qs)
        for q in qs:
            lay[q] = d
    return max(lay.values()) if lay else 0


_FINAL = {}


def _final_plan(ctx):
    """among the control orders of the Givens multiplexers (equal CX and T), the plan whose post-processed
    circuit is shallowest at the reference angle (a structural choice, the same at every angle)"""
    key = (_signature(ctx), _USE_HINTS)
    if key in _FINAL:
        return _FINAL[key]
    plan = _plan_for(ctx)
    best = None
    if plan is not None:
        nb = len(_ccry_blocks(plan[0]))
        for flips in itertools.product((0, 1), repeat=min(nb, 3)):
            p1 = _reorder(ctx, plan, flips)
            if p1 is None:
                continue
            gl = _post(ctx, p1, 0.37)
            if gl is None:
                continue
            sc = (_gl_depth(gl), len(gl))
            if best is None or sc < best[0]:
                best = (sc, p1)
    out = best[1] if best is not None else plan
    _FINAL[key] = out
    return out


def build(ctx):
    b = ctx.new_builder()
    n = ctx.n_data
    plan = _final_plan(ctx)
    ops = _assemble3(ctx, plan, ctx.theta) if plan is not None else None
    if ops is None or not _verify(ctx, ops, ctx.theta):
        qc = ctx.baseline()
        anc = b.alloc(qc.num_qubits - n) if qc.num_qubits > n else []
        b.append_qiskit(qc, list(range(n)) + anc)
        return b
    nanc = plan[1]
    anc = b.alloc(nanc) if nanc else []
    wires = list(range(n)) + list(anc)
    gl = _post(ctx, plan, ctx.theta)
    if gl is not None and _verify(ctx, _as_ops(gl), ctx.theta):
        for nm, qs, p in gl:
            if nm == "rz":
                b.rz(p, wires[qs[0]])
            elif nm == "cx":
                b.cx(wires[qs[0]], wires[qs[1]])
            else:
                getattr(b, nm)(wires[qs[0]])
    else:
        _emit(b, ops, wires)
    if anc:
        b.free(anc)
    return b
