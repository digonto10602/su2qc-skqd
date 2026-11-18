import numpy as np, itertools

def _pc(x):
    return bin(x).count("1")

def tour(terms, exact_max=10):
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
    # nearest neighbour + 2-opt
    def cost(o):
        c, cur = 0, 0
        for t in o:
            c += _pc(cur ^ t)
            cur = t
        return c + _pc(cur)
    best = None
    for st in range(k):
        rem = terms[:]
        o = [rem.pop(st)]
        while rem:
            j = min(range(len(rem)), key=lambda j: _pc(o[-1] ^ rem[j]))
            o.append(rem.pop(j))
        improved = True
        while improved:
            improved = False
            for i in range(len(o) - 1):
                for j in range(i + 1, len(o)):
                    o2 = o[:i] + o[i:j + 1][::-1] + o[j + 1:]
                    if cost(o2) < cost(o):
                        o, improved = o2, True
        c = cost(o)
        if best is None or c < best[0]:
            best = (c, o)
    return best

def _chars(pts, nb):
    masks = np.arange(1 << nb)
    P = np.asarray(pts)[:, None] & masks[None, :]
    par = np.zeros(P.shape, dtype=np.int64)
    x = P.copy()
    while x.any():
        par ^= x & 1
        x >>= 1
    return 1.0 - 2.0 * par

def _functional(idx, vals, bits, tol=1e-9):
    key = np.zeros(len(idx), dtype=np.int64)
    for i, b in enumerate(bits):
        key |= ((idx >> b) & 1) << i
    o = np.argsort(key, kind="stable")
    k2, v2 = key[o], vals[o]
    same = k2[1:] == k2[:-1]
    if np.any(same & (np.abs(v2[1:] - v2[:-1]) > tol)):
        return None
    d = {}
    for kk, vv in zip(k2.tolist(), v2.tolist()):
        d[kk] = vv
    return d

def _supports(idx, vals, nb, nmax=12, rng=None):
    allb = [b for b in range(nb) if ((idx >> b) & 1).min() != ((idx >> b) & 1).max()]
    out = set()
    orders = [allb, allb[::-1]]
    rng = rng or np.random.default_rng(1)
    for _ in range(nmax):
        orders.append(list(rng.permutation(allb)))
    for order in orders:
        cur = list(order)
        for b in list(order):
            t = [x for x in cur if x != b]
            if _functional(idx, vals, t) is not None:
                cur = t
        out.add(tuple(sorted(cur)))
    base = sorted(out, key=len)
    ext = set(out)
    for S in base[:3]:
        for b in allb:
            if b not in S:
                ext.add(tuple(sorted(S + (b,))))
    ext.add(tuple(allb))
    return sorted(ext, key=len)

def _sparse_solutions(A, f, ncols, tries=6, rng=None):
    rng = rng or np.random.default_rng(7)
    sols = []
    c0 = np.linalg.lstsq(A, f, rcond=None)[0]
    if np.abs(A @ c0 - f).max() > 1e-8:
        return sols
    u, s, vt = np.linalg.svd(A)
    r = int((s > 1e-9).sum())
    N = vt[r:].T
    d = N.shape[1]
    cands = [c0]
    if d == 0:
        return [c0]
    if d <= 3 and ncols <= 64:
        rows = list(range(ncols))
        for comb in itertools.combinations(rows, d):
            M = N[list(comb)]
            if abs(np.linalg.det(M)) < 1e-9:
                continue
            t = np.linalg.solve(M, -c0[list(comb)])
            cands.append(c0 + N @ t)
    else:
        for tr in range(tries):
            w = np.ones(ncols) if tr == 0 else rng.uniform(0.5, 2.0, ncols)
            c = c0.copy()
            for it in range(40):
                Wi = 1.0 / w
                AW = A * Wi[None, :]
                try:
                    c = Wi * (A.T @ np.linalg.solve(AW @ A.T + 1e-12 * np.eye(A.shape[0]), f))
                except np.linalg.LinAlgError:
                    break
                w = 1.0 / (np.abs(c) + 1e-3 * (0.5 ** min(it, 10)))
            cands.append(c)
    for c in cands:
        sup = np.nonzero(np.abs(c) > 1e-7)[0]
        # refit exactly on support, greedy prune
        sup = list(sup)
        def fit(sp):
            B = A[:, sp]
            x = np.linalg.lstsq(B, f, rcond=None)[0]
            return x if np.abs(B @ x - f).max() < 1e-8 else None
        x = fit(sup)
        if x is None:
            continue
        changed = True
        while changed:
            changed = False
            for j in sorted(sup, key=lambda j: abs(x[sup.index(j)])):
                sp2 = [k for k in sup if k != j]
                x2 = fit(sp2)
                if x2 is not None:
                    sup, x, changed = sp2, x2, True
                    break
        full = np.zeros(ncols)
        full[sup] = x
        sols.append(full)
    return sols

def walsh_best(idx, vals, nb, max_bits=8):
    """returns (cost, const, [(mask over rest-bit indices, coef)], order) or None"""
    idx = np.asarray(idx, dtype=np.int64)
    vals = np.asarray(vals, dtype=float)
    if np.abs(vals).max(initial=0) < 1e-12:
        return (0, 0.0, [], [])
    best = None
    for S in _supports(idx, vals, nb):
        if len(S) > max_bits:
            continue
        d = _functional(idx, vals, S)
        pts = sorted(d)
        f = np.array([d[p] for p in pts])
        A = _chars(pts, len(S))
        for c in _sparse_solutions(A, f, 1 << len(S)):
            terms = {}
            for m in np.nonzero(np.abs(c) > 1e-9)[0]:
                mm = 0
                for i, b in enumerate(S):
                    if (m >> i) & 1:
                        mm |= 1 << b
                terms[mm] = terms.get(mm, 0.0) + float(c[m])
            const = terms.pop(0, 0.0)
            cost, order = tour(list(terms))
            if best is None or cost < best[0]:
                best = (cost, const, sorted(terms.items()), order)
    return best


def _par(x):
    x = np.asarray(x, dtype=np.int64)
    p = np.zeros_like(x)
    while x.any():
        p ^= x & 1
        x = x >> 1
    return p

def _vcoords(idx, vmasks):
    key = np.zeros(len(idx), dtype=np.int64)
    for i, m in enumerate(vmasks):
        key |= _par(idx & m) << i
    return key

def _vfunctional(idx, vals, vmasks, tol=1e-9):
    key = _vcoords(idx, vmasks)
    o = np.argsort(key, kind="stable")
    k2, v2 = key[o], vals[o]
    same = k2[1:] == k2[:-1]
    if np.any(same & (np.abs(v2[1:] - v2[:-1]) > tol)):
        return None
    d = {}
    for kk, vv in zip(k2.tolist(), v2.tolist()):
        d[kk] = vv
    return d

def _vbases(idx, vals, nb, rng, ntries=8):
    allb = [1 << b for b in range(nb) if ((idx >> b) & 1).min() != ((idx >> b) & 1).max()]
    out = set()
    for t in range(ntries):
        cur = list(allb) if t == 0 else list(rng.permutation(allb))
        changed = True
        while changed:
            changed = False
            for i in range(len(cur)):
                t2 = cur[:i] + cur[i + 1:]
                if _vfunctional(idx, vals, t2) is not None:
                    cur = t2
                    changed = True
                    break
            if changed:
                continue
            pairs = [(i, j) for i in range(len(cur)) for j in range(len(cur)) if i != j]
            if t:
                rng.shuffle(pairs)
            for i, j in pairs:
                t2 = [m for k, m in enumerate(cur) if k not in (i, j)] + [cur[i] ^ cur[j]]
                if _vfunctional(idx, vals, t2) is not None:
                    cur = t2
                    changed = True
                    break
        out.add(tuple(sorted(cur)))
    return sorted(out, key=len)

def walsh_best2(idx, vals, nb, max_bits=7, seed=3):
    idx = np.asarray(idx, dtype=np.int64)
    vals = np.asarray(vals, dtype=float)
    if np.abs(vals).max(initial=0) < 1e-12:
        return (0, 0.0, [], [])
    rng = np.random.default_rng(seed)
    best = None
    mults = [0] + [1 << b for b in range(nb)]
    for chi in mults:
        sg = 1.0 - 2.0 * _par(idx & chi)
        v2 = vals * sg
        for vm in _vbases(idx, v2, nb, rng):
            if len(vm) > max_bits:
                continue
            d = _vfunctional(idx, v2, list(vm))
            pts = sorted(d)
            f = np.array([d[p] for p in pts])
            A = _chars(pts, len(vm))
            for c in _sparse_solutions(A, f, 1 << len(vm)):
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
                cost, order = tour(list(terms))
                if best is None or cost < best[0]:
                    best = (cost, const, sorted(terms.items()), order)
    return best
