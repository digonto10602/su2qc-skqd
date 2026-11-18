

# ------------------------------------------------------------------ Z/8 phase algebra
def _v2(x):
    x %= 8
    if x == 0:
        return 99
    v = 0
    while x % 2 == 0:
        x //= 2
        v += 1
    return v


def solve_mod8(A, b):
    """solutions c of A c = b (mod 8) by Smith elimination over Z/8; b may be a matrix of right-hand sides
    (then a list with one solution or None per column), else one solution or None."""
    A = np.array(A, dtype=np.int64) % 8
    b = np.array(b, dtype=np.int64) % 8
    one = b.ndim == 1
    if one:
        b = b[:, None]
    m, n = A.shape
    Cop = np.eye(n, dtype=np.int64)
    rk = 0
    for r in range(min(m, n)):
        sub = A[r:, r:]
        if not sub.any():
            break
        val = np.full(sub.shape, 99)
        for v in (2, 1, 0):
            val[(sub % (1 << (v + 1)) == (1 << v))] = v
        i, j = np.unravel_index(np.argmin(val), val.shape)
        i += r
        j += r
        A[[r, i]] = A[[i, r]]
        b[[r, i]] = b[[i, r]]
        A[:, [r, j]] = A[:, [j, r]]
        Cop[:, [r, j]] = Cop[:, [j, r]]
        p = int(A[r, r])
        v = _v2(p)
        uinv = pow(p >> v, -1, 8)
        col = A[:, r].copy()
        col[r] = 0
        f = ((col >> v) * uinv) % 8
        A = (A - np.outer(f, A[r])) % 8
        b = (b - np.outer(f, b[r])) % 8
        row = A[r].copy()
        row[r] = 0
        g = ((row >> v) * uinv) % 8
        A = (A - np.outer(A[:, r], g)) % 8
        Cop = (Cop - np.outer(Cop[:, r], g)) % 8
        rk += 1
    out = []
    for q in range(b.shape[1]):
        y = np.zeros(n, dtype=np.int64)
        ok = not np.any(b[rk:, q] % 8)
        for r in range(rk if ok else 0):
            p = int(A[r, r])
            v = _v2(p)
            if int(b[r, q]) % (1 << v):
                ok = False
                break
            y[r] = ((int(b[r, q]) >> v) * pow(p >> v, -1, 8)) % 8
        out.append((Cop @ y) % 8 if ok else None)
    return out[0] if one else out


def solvable_many(F, extra, targets):
    """which target columns are reachable by phase gates on F (+ free columns extra)."""
    A = np.concatenate([F, extra], axis=1) % 8
    T = np.array(targets, dtype=np.int64).T % 8
    aug = np.unique(np.concatenate([A, T], axis=1), axis=0)
    sols = solve_mod8(aug[:, :A.shape[1]], aug[:, A.shape[1]:])
    return [s is not None for s in sols]


def phase_solve(F, extra, target, prune=True):
    """phase gates (coefficients mod 8 on the function columns F, free columns `extra`) whose total phase
    omega^(sum c f) equals omega^target on every code column.  Returns {column index: c} or None."""
    nf = F.shape[1]
    A = np.concatenate([F, extra], axis=1) % 8
    aug = np.concatenate([A, target[:, None] % 8], axis=1)
    aug = np.unique(aug, axis=0)
    A, t = aug[:, :-1], aug[:, -1]
    c = solve_mod8(A, t)
    if c is None:
        return None
    if prune:
        active = [j for j in range(nf) if c[j] % 8]
        for j in sorted(active, key=lambda j: (c[j] % 2 == 0, j)):
            keep = [k for k in range(A.shape[1]) if k != j and (k >= nf or c[k] % 8 or k not in active)]
            keep = [k for k in keep if k >= nf or c[k] % 8]
            c2 = solve_mod8(A[:, keep], t)
            if c2 is not None:
                cn = np.zeros(A.shape[1], dtype=np.int64)
                cn[keep] = c2
                odd_old = sum(1 for k in range(nf) if c[k] % 2)
                odd_new = sum(1 for k in range(nf) if cn[k] % 2)
                if odd_new <= odd_old:
                    c = cn
    return {j: int(c[j]) % 8 for j in range(nf) if c[j] % 8}


PH = {1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}


def phase_ops(c, w):
    return [(g, w) for g in PH.get(c % 8, [])]


# ------------------------------------------------------------------ classical wire-time points of a frame
def _p1(psi, N, w):
    C = psi.shape[1]
    a = psi.reshape(2 ** (N - 1 - w), 2, 2 ** w, C)
    return np.einsum('ibjc,ibjc->bc', a.conj(), a).real[1]


def frame_points(st, N, ops):
    """simulate the frame on the code columns; returns (final state, {function tuple: (t, w)}) where
    function = the classical value of wire w after the first t gates (only points where every code column
    is a Z eigenstate of w)."""
    C = len(st)
    psi = np.zeros((2 ** N, C), complex)
    psi[np.asarray(st), np.arange(C)] = 1
    idx = np.arange(2 ** N)
    funcs = {}
    cur = {}

    def look(w, t):
        p = _p1(psi, N, w)
        if np.all((p < 1e-10) | (p > 1 - 1e-10)):
            v = tuple((p > 0.5).astype(np.int64))
            cur[w] = v
            funcs.setdefault(v, (t, w))
        else:
            cur[w] = None
    for w in range(N):
        look(w, 0)
    for t, op in enumerate(ops):
        _continue(psi, idx, [op])
        for w in _wires(op):
            look(w, t + 1)
    return psi, funcs, cur


def insert_phases(ops, pts, mirror=False):
    """insert phase gates {(t, w): c} into ops at the point after the first t gates; with mirror=True the
    points refer to the frame whose inverse ops are given (point t sits after len-t gates of ops)."""
    n = len(ops)
    at = {}
    for (t, w), c in pts.items():
        k = n - t if mirror else t
        at.setdefault(k, []).extend(phase_ops(c, w))
    out = list(at.get(0, []))
    for k, op in enumerate(ops):
        out.append(op)
        out += at.get(k + 1, [])
    return out


# ------------------------------------------------------------------ open parity tours (Held-Karp by layers)
def _pc(x):
    return bin(x).count('1')


def tour_dp(pts):
    """dp over subsets of pts starting at parity 0; returns (dp, parent) arrays."""
    n = len(pts)
    INF = 10 ** 6
    N = 1 << n
    dp = np.full((N, n), INF, dtype=np.int32)
    par = np.full((N, n), -1, dtype=np.int16)
    d = np.array([[_pc(a ^ b) for b in pts] for a in pts], dtype=np.int32)
    for i in range(n):
        dp[1 << i, i] = _pc(pts[i])
    masks = np.arange(N)
    pcs = np.array([_pc(m) for m in range(N)]) if n <= 16 else None
    for k in range(1, n):
        ms = masks[pcs == k]
        sub = dp[ms]
        for j in range(n):
            sel = (ms >> j) & 1 == 0
            if not sel.any():
                continue
            cand = sub[sel] + d[:, j][None, :]
            arg = np.argmin(cand, axis=1)
            val = cand[np.arange(len(arg)), arg]
            tgt = ms[sel] | (1 << j)
            better = val < dp[tgt, j]
            dp[tgt[better], j] = val[better]
            par[tgt[better], j] = arg[better]
    return dp, par


def open_tour(sets, ends):
    """cheapest CX walk 0 -> all nonzero sets -> some end in `ends`; returns (cost, order, end)."""
    pts = sorted(s for s in sets if s != 0)
    if not pts:
        e = min(ends, key=_pc)
        return _pc(e), [], e
    if len(pts) > 16:
        best = None
        for e in ends:
            c, o = _greedy_path(pts, e)
            if best is None or c < best[0]:
                best = (c, o, e)
        return best
    dp, par = tour_dp(pts)
    full = (1 << len(pts)) - 1
    best = None
    for e in ends:
        tot = dp[full] + np.array([_pc(p ^ e) for p in pts])
        i = int(np.argmin(tot))
        if best is None or tot[i] < best[0] or (tot[i] == best[0] and _pc(e) < _pc(best[2])):
            best = (int(tot[i]), i, e)
    cost, last, e = best
    order = []
    mask, i = full, last
    while i != -1:
        order.append(pts[i])
        pi = int(par[mask, i])
        mask ^= 1 << i
        i = pi
    return cost, order[::-1], e


def _greedy_path(pts, e):
    cur, rem, order = 0, set(pts), []
    while rem:
        nx = min(rem, key=lambda s: (_pc(cur ^ s), s))
        order.append(nx)
        rem.remove(nx)
        cur = nx

    def tot(o):
        return _pc(o[0]) + sum(_pc(o[i] ^ o[i + 1]) for i in range(len(o) - 1)) + _pc(o[-1] ^ e)
    best = tot(order)
    improved = True
    while improved:
        improved = False
        for i in range(len(order)):
            for j in range(i + 2, len(order) + 1):
                o = order[:i] + order[i:j][::-1] + order[j:]
                c = tot(o)
                if c < best:
                    best, order, improved = c, o, True
    return best, order


def sparse_walsh(Dr, k, ends, light=False):
    """minimal-support Walsh expansions of D (dict pattern -> value over k bits, other patterns free) by
    reweighted least squares + refit/prune; scored by (open tour CX, #terms)."""
    W = walsh_matrix(k)
    xs = sorted(Dr)
    M = W[:, xs].T
    b = np.array([Dr[x] for x in xs])
    a0 = M.T @ np.linalg.lstsq(M @ M.T, b, rcond=None)[0]
    starts = [(p, e, None) for p in (0.5, 0.1, 0.0) for e in (1.0, 0.1)]
    if k >= 9 or light:
        starts = [(0.5, 1.0, None), (0.1, 1.0, None), (0.0, 0.1, None)]
    elif k <= 8:
        rng = np.random.default_rng(12345)
        starts += [(0.1, 0.3, rng.uniform(0.2, 1.0, 2 ** k)) for _ in range(12)]
    seen = {}
    for p, eps0, w0 in starts:
        a = a0.copy() if w0 is None else w0 * a0
        eps = eps0
        for it in range(45):
            w = (a * a + eps) ** (p / 2 - 1)
            Dinv = 1 / w
            G = (M * Dinv) @ M.T
            y = np.linalg.lstsq(G, b, rcond=None)[0]
            a = Dinv * (M.T @ y)
            if it % 5 == 4:
                eps = max(eps * 0.3, 1e-10)
        c = _refit_prune(M, b, a)
        key = tuple(sorted(c))
        if key not in seen:
            seen[key] = c
    scored = []
    for c in seen.values():
        wc, order, e = open_tour(list(c), ends)
        scored.append(((wc, len(c)), c, order, e))
    scored.sort(key=lambda t: (t[0], sorted(t[1])))
    return scored


def rotation_ops(L, typ, sup, order, others, theta, end):
    ops = [('sdg', L)] if typ == 'Y' else []
    ops.append(('h', L))
    if 0 in sup:
        ops.append(('rz', L, 2 * theta * sup[0]))
    cur = 0
    for S in order:
        for i in range(len(others)):
            if (cur ^ S) >> i & 1:
                ops.append(('cx', others[i], L))
        ops.append(('rz', L, 2 * theta * sup[S]))
        cur = S
    for i in range(len(others)):
        if (cur ^ end) >> i & 1:
            ops.append(('cx', others[i], L))
    ops.append(('h', L))
    if typ == 'Y':
        ops.append(('s', L))
    return ops
