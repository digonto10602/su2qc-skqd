"""engine draft: frame variants + exact pair check + walsh walk solver."""
import itertools
import numpy as np

SELF_INV = {'cx', 'h', 'x', 'z', 'cz', 'ch', 'ccx', 'ccz', 'swap'}
CXC = {'cx': 1, 'cz': 1, 'ch': 1, 'ccx': 6, 'ccz': 6, 'swap': 3}


def inv(op):
    n = op[0]
    if n in SELF_INV:
        return op
    sw = {'s': 'sdg', 'sdg': 's', 't': 'tdg', 'tdg': 't'}
    if n in sw:
        return (sw[n],) + op[1:]
    if n in ('rz', 'p'):
        return (n, -op[1]) + op[2:]
    raise ValueError(n)


def cx_cost(ops):
    return sum(CXC.get(o[0], 0) for o in ops)


def ry4(q, sgn):
    return [('sdg', q), ('h', q), ('t' if sgn > 0 else 'tdg', q), ('h', q), ('s', q)]


def margolus(a, b, t, na=0, nb=0):
    """Toffoli(a^na, b^nb -> t) up to a real sign on one control pattern; 3 CX."""
    pre = ([('x', a)] if na else []) + ([('x', b)] if nb else [])
    core = ry4(t, 1) + [('cx', b, t)] + ry4(t, 1) + [('cx', a, t)] + ry4(t, -1) + [('cx', b, t)] + ry4(t, -1)
    return pre + core + pre


# ------------------------------------------------------------------ walsh walk
def hk_walk(masks):
    """exact min Hamming closed walk from 0 through all masks (Held-Karp), returns (cost, order)."""
    masks = list(masks)
    k = len(masks)
    if k == 0:
        return 0, []
    pc = lambda x: bin(x).count('1')
    if k > 13:
        return greedy_walk(masks)
    INF = 10 ** 9
    dp = {}
    for i in range(k):
        dp[(1 << i, i)] = (pc(masks[i]), None)
    for size in range(2, k + 1):
        for sub in itertools.combinations(range(k), size):
            sm = 0
            for i in sub:
                sm |= 1 << i
            for j in sub:
                prev = sm ^ (1 << j)
                best = (INF, None)
                for i in sub:
                    if i == j:
                        continue
                    v = dp[(prev, i)][0] + pc(masks[i] ^ masks[j])
                    if v < best[0]:
                        best = (v, i)
                dp[(sm, j)] = best
    full = (1 << k) - 1
    best = min(range(k), key=lambda j: dp[(full, j)][0] + pc(masks[j]))
    cost = dp[(full, best)][0] + pc(masks[best])
    order = []
    sm, j = full, best
    while j is not None:
        order.append(j)
        pj = dp[(sm, j)][1]
        sm ^= 1 << j
        j = pj
    return cost, [masks[i] for i in reversed(order)]


def greedy_walk(masks):
    pc = lambda x: bin(x).count('1')
    cur = 0
    rem = list(masks)
    seq = []
    while rem:
        j = min(range(len(rem)), key=lambda i: (pc(rem[i] ^ cur), rem[i]))
        seq.append(rem.pop(j))
        cur = seq[-1]
    n = len(seq)
    improved = True
    while improved and n > 2:
        improved = False
        for i in range(n):
            a = seq[i - 1] if i > 0 else 0
            for j in range(i + 1, n):
                e = seq[j + 1] if j + 1 < n else 0
                if pc(a ^ seq[j]) + pc(seq[i] ^ e) < pc(a ^ seq[i]) + pc(seq[j] ^ e):
                    seq[i:j + 1] = seq[i:j + 1][::-1]
                    improved = True
                    break
            if improved:
                break
    c = 0
    cur = 0
    for m in seq + [0]:
        c += pc(m ^ cur)
        cur = m
    return c, seq


def _fit(cols, vals, sel):
    A = cols[:, sel]
    c, *_ = np.linalg.lstsq(A, vals, rcond=None)
    return c, (np.max(np.abs(vals - A @ c)) if len(vals) else 0.0)


def _cands(K, vals, nv, effort):
    """candidate supports (lists of masks over nv vars) exact on rows K."""
    M = 2 ** nv
    bitsm = np.array([[(m >> j) & 1 for j in range(nv)] for m in range(M)], int).reshape(M, nv)
    cols = 1.0 - 2.0 * ((K @ bitsm.T) & 1)
    weight = bitsm.sum(1)
    out = []
    pens = (0.0,) if effort == 0 else (0.0, 0.02, 0.05)
    for pen in pens:
        sel = []
        r = vals.copy()
        while np.max(np.abs(r)) > 1e-10 and len(sel) < M:
            score = np.abs(cols.T @ r) / len(vals) - pen * weight
            score[sel] = -np.inf
            sel.append(int(np.argmax(score)))
            c, res = _fit(cols, vals, sel)
            r = vals - cols[:, sel] @ c
        out.append(sel)
    if effort > 0:
        for wpow in (0.0, 0.5, 1.0):
            w = np.ones(M) * (1 + weight) ** wpow
            for _ in range(30):
                D = 1.0 / w
                AD = cols * D
                G = AD @ cols.T
                lam = np.linalg.lstsq(G, vals, rcond=None)[0]
                c = D * (cols.T @ lam)
                w = (1 + weight) ** wpow / (np.abs(c) + 1e-6)
            order = list(np.argsort(-np.abs(c)))
            sel = []
            for j in order:
                sel.append(int(j))
                cc, res = _fit(cols, vals, sel)
                if res < 1e-10:
                    break
            out.append(sel)
    res_list = []
    for sel in out:
        c, res = _fit(cols, vals, sel)
        if res > 1e-9:
            continue
        changed = True
        while changed:
            changed = False
            for j in sorted(sel, key=lambda j: -weight[j]):
                trial = [x for x in sel if x != j]
                if not trial:
                    continue
                c2, res2 = _fit(cols, vals, trial)
                if res2 < 1e-10:
                    sel = trial
                    changed = True
                    break
        res_list.append(sorted(sel))
    if effort > 1 and nv <= 5:
        # exhaustive small supports (size <= best size), restricted to low weight sets
        best = min(len(s) for s in res_list) if res_list else M
        pool = [m for m in range(M)]
        lim = min(best, 6 if nv <= 4 else 5)
        for k in range(1, lim + 1):
            if len(pool) ** k > 3e6 and k > 3:
                break
            for sel in itertools.combinations(pool, k):
                c, res = _fit(cols, vals, list(sel))
                if res < 1e-10:
                    res_list.append(list(sel))
    return cols, res_list


def walsh_solve(fixed, rest, effort=1):
    """fixed: dict(tuple over rest -> value).  Returns (cost, terms) with terms [(frozenset wires, coeff)]."""
    if all(abs(v) < 1e-12 for v in fixed.values()):
        return 0, []
    keys = list(fixed)
    nr = len(rest)
    Vsets = []
    orders = [list(range(nr)), list(reversed(range(nr)))]
    if effort > 0:
        rng = np.random.RandomState(1)
        for _ in range(4):
            orders.append(list(rng.permutation(nr)))
    for od in orders:
        V = list(range(nr))
        for i in od:
            trial = [x for x in V if x != i]
            if _consistent(fixed, trial) is not None:
                V = trial
        if V not in Vsets:
            Vsets.append(V)
    best = None
    for V in Vsets:
        proj = _consistent(fixed, V)
        kk = list(proj)
        K = np.array(kk, int).reshape(len(kk), len(V))
        vals = np.array([proj[k] for k in kk], float)
        cols, sols = _cands(K, vals, len(V), effort)
        seen = set()
        for sel in sols:
            ts = tuple(sorted(sel))
            if ts in seen:
                continue
            seen.add(ts)
            c, res = _fit(cols, vals, list(ts))
            masks = []
            for m in ts:
                mm = 0
                for j in range(len(V)):
                    if (m >> j) & 1:
                        mm |= 1 << rest[V[j]]
                masks.append(mm)
            cost, _ = hk_walk([m for m in masks if m]) if len(masks) <= 13 else greedy_walk(masks)
            sc = (cost, len(ts))
            if best is None or sc < best[0]:
                terms = [(mm, float(cc)) for mm, cc in zip(masks, c) if abs(cc) > 1e-12]
                best = (sc, terms)
    return best[0][0], best[1]


def _consistent(fixed, V):
    proj = {}
    for k, v in fixed.items():
        kk = tuple(k[i] for i in V)
        if kk in proj and abs(proj[kk] - v) > 1e-9:
            return None
        proj[kk] = v
    return proj


def walk_ops(L, terms, scale):
    """exp(-i scale sum c Z_L Z_S) as CX walk; terms (mask, c)."""
    nz = [m for m, c in terms if m]
    cmap = {m: c for m, c in terms}
    _, order = hk_walk(nz) if len(nz) <= 13 else greedy_walk(nz)
    ops = []
    if 0 in cmap:
        ops.append(('rz', 2 * scale * cmap[0], L))
    cur = 0
    for m in order:
        d = m ^ cur
        w = 0
        while d:
            if d & 1:
                ops.append(('cx', w, L))
            d >>= 1
            w += 1
        cur = m
        ops.append(('rz', 2 * scale * cmap[m], L))
    w = 0
    d = cur
    while d:
        if d & 1:
            ops.append(('cx', w, L))
        d >>= 1
        w += 1
    return ops


# ------------------------------------------------------------------ sparse state propagation
_PH = {'z': -1.0, 's': 1j, 'sdg': -1j, 't': np.exp(0.25j * np.pi), 'tdg': np.exp(-0.25j * np.pi)}


def start(st):
    m = len(st)
    return (np.array(st, dtype=np.int64), np.arange(m, dtype=np.int64), np.ones(m, complex), m)


def _merge(idx, col, amp, m):
    key = idx * m + col
    u, iv = np.unique(key, return_inverse=True)
    a = np.bincount(iv, weights=amp.real, minlength=len(u)) + 1j * np.bincount(iv, weights=amp.imag, minlength=len(u))
    keep = np.abs(a) > 1e-13
    u = u[keep]
    return (u // m, u % m, a[keep], m)


def sp_apply(state, op):
    idx, col, amp, m = state
    name = op[0]
    if name == 'x':
        return (idx ^ (1 << op[1]), col, amp, m)
    if name == 'cx':
        c, t = op[1], op[2]
        return (idx ^ (((idx >> c) & 1) << t), col, amp, m)
    if name in _PH:
        bit = (idx >> op[1]) & 1
        return (idx, col, amp * np.where(bit == 1, _PH[name], 1.0), m)
    if name == 'rz':
        bit = (idx >> op[2]) & 1
        return (idx, col, amp * np.where(bit == 1, np.exp(0.5j * op[1]), np.exp(-0.5j * op[1])), m)
    if name == 'cz':
        bit = ((idx >> op[1]) & (idx >> op[2])) & 1
        return (idx, col, amp * np.where(bit == 1, -1.0, 1.0), m)
    if name in ('h', 'ch'):
        q = op[-1]
        mask = np.ones(len(idx), bool) if name == 'h' else ((idx >> op[1]) & 1) == 1
        i1, c1, a1 = idx[mask], col[mask], amp[mask] / np.sqrt(2)
        b = (i1 >> q) & 1
        i0 = i1 & ~np.int64(1 << q)
        nidx = np.concatenate([idx[~mask], i0, i0 | (1 << q)])
        ncol = np.concatenate([col[~mask], c1, c1])
        namp = np.concatenate([amp[~mask], a1, a1 * (1 - 2 * b)])
        return _merge(nidx, ncol, namp, m)
    raise ValueError(name)


def run(state, ops):
    for op in ops:
        state = sp_apply(state, op)
    return state


def hnz(h):
    I, J = np.nonzero(np.abs(h) > 1e-14)
    order = np.argsort(J, kind='stable')
    I, J = I[order], J[order]
    uj, starts = np.unique(J, return_index=True)
    return I, h[I, J], uj, starts


def pivot_fixed(state, L, ntot, hz, m):
    """W h W^dag = X_L (x) D (real or imag uniform) on the image?  returns (fixed, rest, imag) or None."""
    idx, col, amp = state[:3]
    rest = [q for q in range(ntot) if q != L]
    rows = np.unique(np.concatenate([idx, idx ^ (1 << L)]))
    A = np.zeros((len(rows), m), complex)
    A[np.searchsorted(rows, idx), col] = amp
    I, V, uj, starts = hz
    HA = np.zeros_like(A)
    HA[:, uj] = np.add.reduceat(A[:, I] * V, starts, axis=1)
    lo_v = rows[((rows >> L) & 1) == 0]
    lo = np.searchsorted(rows, lo_v)
    hi = np.searchsorted(rows, lo_v | (1 << L))
    x = np.sum(HA[hi] * A[lo].conj(), axis=1) + np.sum(A[hi] * HA[lo].conj(), axis=1)
    nrm = np.sum(np.abs(A[lo]) ** 2, axis=1) + np.sum(np.abs(A[hi]) ** 2, axis=1)
    e = np.where(nrm > 1e-12, x / np.maximum(nrm, 1e-300), 0.0)
    nz = np.abs(e) > 1e-9
    if np.any(nz):
        en = e[nz]
        isim = np.abs(en.imag) > np.abs(en.real)
        if isim.any() and not isim.all():
            return None
        if np.max(np.minimum(np.abs(en.real), np.abs(en.imag))) > 1e-9:
            return None
        imag = bool(isim[0])
    else:
        imag = False
    qv = np.where(nz, e.imag if imag else e.real, 0.0)
    ph = 1j if imag else 1.0
    GA = np.zeros_like(A)
    GA[hi] += (ph * qv)[:, None] * A[lo]
    GA[lo] += (np.conj(ph) * qv)[:, None] * A[hi]
    if np.max(np.abs(GA - HA)) > 1e-9:
        return None
    keep = nrm > 1e-12
    lo_v = lo_v[keep]
    qv = qv[keep]
    bits = ((lo_v[:, None] >> np.array(rest)[None, :]) & 1)
    fixed = {tuple(int(x) for x in bits[i]): float(qv[i]) for i in range(len(lo_v))}
    return fixed, rest, imag


def r_ops(L, terms, imag, theta):
    pre = [('sdg', L), ('h', L)] if imag else [('h', L)]
    return pre + walk_ops(L, terms, theta) + [inv(o) for o in reversed(pre)]


def _wcost(masks):
    nz = [m for m in masks if m]
    if len(nz) <= 11:
        return hk_walk(nz)[0]
    return greedy_walk(nz)[0]


def walsh_improve(fixed, rest, effort=1, iters=3, seed=0):
    """local search over Walsh supports minimizing parity-walk CX; returns (cost, terms)."""
    if all(abs(v) < 1e-12 for v in fixed.values()):
        return 0, []
    nr = len(rest)
    V = list(range(nr))
    for i in list(V):
        trial = [x for x in V if x != i]
        if _consistent(fixed, trial) is not None:
            V = trial
    proj = _consistent(fixed, V)
    kk = list(proj)
    nv = len(V)
    K = np.array(kk, int).reshape(len(kk), nv)
    vals = np.array([proj[k] for k in kk], float)
    cols, sols = _cands(K, vals, nv, effort)
    M = 2 ** nv
    tomask = []
    for m in range(M):
        mm = 0
        for j in range(nv):
            if (m >> j) & 1:
                mm |= 1 << rest[V[j]]
        tomask.append(mm)

    def feas(sel):
        if not sel:
            return np.max(np.abs(vals)) < 1e-10
        c, res = _fit(cols, vals, list(sel))
        return res < 1e-10

    def score(sel):
        return (greedy_walk([tomask[m] for m in sel if tomask[m]])[0], len(sel))

    best = None
    rng = np.random.RandomState(seed)
    for sel0 in sols:
        sel = sorted(set(sel0))
        if not feas(sel):
            continue
        cur = score(sel)
        for it in range(iters):
            improved = False
            # removals
            for j in list(sel):
                tr = [x for x in sel if x != j]
                if feas(tr):
                    sc = score(tr)
                    if sc <= cur:
                        sel, cur, improved = tr, sc, True
            # replacements
            order = list(sel)
            rng.shuffle(order)
            for j in order:
                if j not in sel:
                    continue
                for m in range(M):
                    if m in sel:
                        continue
                    tr = sorted([x for x in sel if x != j] + [m])
                    sc = score(tr)
                    if sc < cur and feas(tr):
                        sel, cur, improved = tr, sc, True
                        break
            if not improved:
                break
        if best is None or cur < best[0]:
            best = (cur, sel)
    sel = best[1]
    for cand in [s_ for s_ in sols]:
        pass
    c, res = _fit(cols, vals, sel)
    terms = [(tomask[m], float(cc)) for m, cc in zip(sel, c) if abs(cc) > 1e-12]
    return _wcost([m for m, _ in terms]), terms


def relabel_fixed(fixed, rest, cxs):
    """apply CX(c->t) gates (wire ids in rest) to the keys of fixed."""
    pos = {w: i for i, w in enumerate(rest)}
    out = {}
    for k, v in fixed.items():
        b = list(k)
        for c, t in cxs:
            b[pos[t]] ^= b[pos[c]]
        out[tuple(b)] = v
    return out


def inner_cx_search(fixed, rest, depth=2, effort=0, wires=None):
    """best (total, cxs, wc, terms) with total = 2*len(cxs) + walk cost."""
    base_c, base_t = walsh_solve(fixed, rest, effort)
    best = (base_c, [], base_c, base_t)
    ws = [w for w in rest if (wires is None or w in wires)]
    pairs = [(c, t) for c in ws for t in ws if c != t]
    frontier = [[]]
    for d in range(depth):
        nf = []
        for cx0 in frontier:
            for p in pairs:
                cxs = cx0 + [p]
                fx = relabel_fixed(fixed, rest, cxs)
                c, terms = walsh_solve(fx, rest, effort)
                tot = 2 * len(cxs) + c
                if tot < best[0]:
                    best = (tot, cxs, c, terms)
                if tot <= best[0] + 2:
                    nf.append(cxs)
        frontier = nf[:30]
    return best


def walsh_exhaust(fixed, rest, extra=1, cap=400000):
    """exhaustive minimal-cost support over the reduced variable set (small nv only)."""
    nr = len(rest)
    V = list(range(nr))
    for i in list(V):
        trial = [x for x in V if x != i]
        if _consistent(fixed, trial) is not None:
            V = trial
    proj = _consistent(fixed, V)
    kk = list(proj)
    nv = len(V)
    K = np.array(kk, int).reshape(len(kk), nv)
    vals = np.array([proj[k] for k in kk], float)
    M = 2 ** nv
    bitsm = np.array([[(m >> j) & 1 for j in range(nv)] for m in range(M)], int).reshape(M, nv)
    cols = 1.0 - 2.0 * ((K @ bitsm.T) & 1)
    tomask = []
    for m in range(M):
        mm = 0
        for j in range(nv):
            if (m >> j) & 1:
                mm |= 1 << rest[V[j]]
        tomask.append(mm)
    rank = np.linalg.matrix_rank(cols)
    best = None
    import itertools as it
    from math import comb
    for k in range(1, M + 1):
        if comb(M, k) > cap:
            break
        for sel in it.combinations(range(M), k):
            A = cols[:, sel]
            c, *_ = np.linalg.lstsq(A, vals, rcond=None)
            if np.max(np.abs(A @ c - vals)) < 1e-10:
                cost = _wcost([tomask[m] for m in sel])
                if best is None or (cost, k) < best[0]:
                    best = ((cost, k), sel, c)
        if best is not None and k >= best[0][1] + extra:
            break
    if best is None:
        return None
    return best[0], [(tomask[m], float(cc)) for m, cc in zip(best[1], best[2]) if abs(cc) > 1e-12], nv
