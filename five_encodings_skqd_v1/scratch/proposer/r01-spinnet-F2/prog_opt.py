"""SUMMARY: class-mux frame: class bits (L' = L xor q_x, M = q_x xor q_y in place, clean flag f = o1 and o2 at every 3-valent end) steer a theta-free frame W (intertwiner C2Ry(f,L), Bell CX.CH, one class-controlled real Margolus on (not L', not M), CZ + second CH only at 3-valent ends) that makes every bright pair a flip of L; R = H_L . sparse Walsh phase polynomial (IRLS supports chosen by parity-walk cost, greedy CX basis change) . H_L; frame variant chosen per case by an exact emission-time pivot check.
DISCOVERY: the two-valent core needs only 7 CX per frame side (L', M, CX.CH, one real Margolus controlled by not-L' and not-M that moves the L'=0 bright member) and a 10-CX walk: 24 CX per 5-wire link; CZ(L',v) and a second CH are needed only when a 3-valent end adds intertwiner dark states.
DISCOVERY: a clean flag f = o1 and o2 at every 3-valent end, also where L is last in the vertex list and no intertwiner rotation is needed, shrinks the Walsh support of the link rotation (2x3-hop4 72 -> 62 CX, 2x4-hop5 72 -> 64 CX, rotations 28 -> 16).
DISCOVERY: minimal Walsh supports of the same size differ by up to 6 CX in parity-walk cost; choosing among several reweighted-least-squares supports by walk cost matters as much as the support size.
"""
import itertools
import math
import numpy as np

FAMILY = "F2"
PARENT = "000"

_CACHE = {}
SQ2 = 1 / math.sqrt(2)

# ------------------------------------------------------------------ gate algebra
def ry_ops(q, a):
    """ry(a) = S . H . rz(a) . H . Sdg (time order: sdg, h, rz, h, s)."""
    if abs(a - math.pi / 4) < 1e-12:
        mid = ('t', q)
    elif abs(a + math.pi / 4) < 1e-12:
        mid = ('tdg', q)
    else:
        mid = ('rz', q, a)
    return [('sdg', q), ('h', q), mid, ('h', q), ('s', q)]


def marg(a, b, t):
    """real Margolus: Toffoli(a,b->t) times -1 on (a=1,b=0,t=1); 3 CX."""
    q = math.pi / 4
    return ry_ops(t, q) + [('cx', b, t)] + ry_ops(t, q) + [('cx', a, t)] + ry_ops(t, -q) + [('cx', b, t)] + ry_ops(t, -q)


def c2ry(f, c, v, a):
    """ry(a) on v controlled by f and c (uniformly controlled, 4 CX)."""
    return (ry_ops(v, a / 4) + [('cx', f, v)] + ry_ops(v, -a / 4) + [('cx', c, v)]
            + ry_ops(v, a / 4) + [('cx', f, v)] + ry_ops(v, -a / 4) + [('cx', c, v)])


SELF_INV = {'x', 'z', 'h', 'cx', 'cz', 'ch'}
SWAPINV = {'s': 'sdg', 'sdg': 's', 't': 'tdg', 'tdg': 't'}


def inverse(ops):
    out = []
    for op in reversed(ops):
        n_ = op[0]
        if n_ in SELF_INV:
            out.append(op)
        elif n_ in SWAPINV:
            out.append((SWAPINV[n_],) + op[1:])
        elif n_ == 'rz':
            out.append(('rz', op[1], -op[2]))
        else:
            raise ValueError(n_)
    return out


def cx_cost(ops):
    return sum(1 for o in ops if o[0] in ('cx', 'cz', 'ch'))


# ------------------------------------------------------------------ simulator on code columns
_M1 = {
    'x': np.array([[0, 1], [1, 0]], complex), 'z': np.diag([1, -1]).astype(complex),
    's': np.diag([1, 1j]), 'sdg': np.diag([1, -1j]),
    'h': np.array([[1, 1], [1, -1]], complex) * SQ2,
    't': np.diag([1, np.exp(1j * math.pi / 4)]), 'tdg': np.diag([1, np.exp(-1j * math.pi / 4)]),
}


def _apply(psi, idx, w, U, ctrl=None):
    m = ((idx >> w) & 1) == 0
    if ctrl is not None:
        m &= ((idx >> ctrl) & 1) == 1
    i0 = idx[m]
    i1 = i0 | (1 << w)
    a = psi[i0].copy()
    b = psi[i1].copy()
    psi[i0] = U[0, 0] * a + U[0, 1] * b
    psi[i1] = U[1, 0] * a + U[1, 1] * b


def simulate(states, n, ops):
    C = len(states)
    psi = np.zeros((2 ** n, C), complex)
    psi[np.asarray(states), np.arange(C)] = 1
    idx = np.arange(2 ** n)
    for op in ops:
        n_ = op[0]
        if n_ in _M1:
            _apply(psi, idx, op[1], _M1[n_])
        elif n_ == 'rz':
            a = op[2]
            _apply(psi, idx, op[1], np.diag([np.exp(-0.5j * a), np.exp(0.5j * a)]))
        elif n_ == 'cx':
            _apply(psi, idx, op[2], _M1['x'], op[1])
        elif n_ == 'cz':
            _apply(psi, idx, op[2], _M1['z'], op[1])
        elif n_ == 'ch':
            _apply(psi, idx, op[2], _M1['h'], op[1])
        else:
            raise ValueError(n_)
    return psi


def pivot_D(V, h, p):
    """W h W^dag restricted to the code image must equal P_p D with P = X or Y on wire p and D diagonal
    on the other wires.  Returns (axis, {pattern with bit p clear: d}) or None."""
    T = V @ h
    N = V.shape[0]
    pb = 1 << p
    z = np.arange(N)
    zp = z ^ pb
    nrm = np.einsum('ij,ij->i', V.conj(), V).real
    tn = np.einsum('ij,ij->i', T.conj(), T).real
    src_n = nrm[zp]
    has = src_n > 1e-12
    if np.any(tn[~has] > 1e-12):
        return None
    for typ in ('X', 'Y'):
        if typ == 'X':
            fac = np.ones(N, complex)
        else:
            fac = np.where(z & pb, 1j, -1j)
        S = V[zp] * fac[:, None]
        d = np.einsum('ij,ij->i', S.conj(), T)
        d = np.where(has, d / np.where(has, src_n, 1), 0)
        if np.any(np.abs(d.imag[has]) > 1e-8):
            continue
        res = T - d[:, None] * S
        if np.any(np.einsum('ij,ij->i', res.conj(), res).real[has] > 1e-14):
            continue
        dr = d.real
        both = has & has[zp]
        if np.any(np.abs(dr[both] - dr[zp][both]) > 1e-8):
            continue
        D = {}
        for zz in np.nonzero(has)[0]:
            D[int(zz) & ~pb] = float(dr[zz])
        return typ, D
    return None


# ------------------------------------------------------------------ sparse Walsh fit of D and parity walk
def walsh_matrix(k):
    x = np.arange(2 ** k)
    v = np.bitwise_and.outer(x, x)
    p = np.zeros_like(v)
    while v.any():
        p ^= (v & 1)
        v >>= 1
    return 1.0 - 2.0 * p


def _refit_prune(M, b, a):
    N = M.shape[1]
    order = np.argsort(-np.abs(a), kind='stable')

    def fit(K):
        sup = list(order[:K])
        sol = np.linalg.lstsq(M[:, sup], b, rcond=None)[0]
        return sup, sol, np.linalg.norm(M[:, sup] @ sol - b) < 1e-9
    lo, hi = 1, N
    while lo < hi:
        mid = (lo + hi) // 2
        if fit(mid)[2]:
            hi = mid
        else:
            lo = mid + 1
    sup, sol, _ = fit(lo)
    best = {int(s): float(v) for s, v in zip(sup, sol) if abs(v) > 1e-12}
    changed = True
    while changed:
        changed = False
        for s in sorted(best, key=lambda s: (abs(best[s]), s)):
            sup = [t for t in sorted(best) if t != s]
            if not sup:
                continue
            sol = np.linalg.lstsq(M[:, sup], b, rcond=None)[0]
            if np.linalg.norm(M[:, sup] @ sol - b) < 1e-9:
                best = {int(t): float(v) for t, v in zip(sup, sol) if abs(v) > 1e-12}
                changed = True
                break
    return best


def walk(sets):
    """order the nonzero parity sets for a CX walk on the pivot (start and end at the empty set)."""
    pts = sorted(s for s in sets if s != 0)
    d = lambda a, b: bin(a ^ b).count('1')
    if not pts:
        return 0, []
    if len(pts) <= 10:
        n = len(pts)
        dp = {(1 << i, i): (d(0, pts[i]), -1) for i in range(n)}
        for mask in range(1, 1 << n):
            for i in range(n):
                if (mask, i) not in dp:
                    continue
                c = dp[(mask, i)][0]
                for j in range(n):
                    if mask >> j & 1:
                        continue
                    key = (mask | (1 << j), j)
                    v = c + d(pts[i], pts[j])
                    if key not in dp or dp[key][0] > v:
                        dp[key] = (v, i)
        full = (1 << n) - 1
        last = min(range(n), key=lambda i: (dp[(full, i)][0] + d(pts[i], 0), i))
        cost = dp[(full, last)][0] + d(pts[last], 0)
        order = []
        mask, i = full, last
        while i != -1:
            order.append(pts[i])
            pi = dp[(mask, i)][1]
            mask ^= 1 << i
            i = pi
        return cost, order[::-1]
    cur, rem, order = 0, set(pts), []
    while rem:
        nx = min(rem, key=lambda s: (d(cur, s), s))
        order.append(nx)
        rem.remove(nx)
        cur = nx

    def tot(o):
        return d(0, o[0]) + sum(d(o[i], o[i + 1]) for i in range(len(o) - 1)) + d(o[-1], 0)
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


def sparse_walsh(Dr, k):
    """minimal-support Walsh expansion of D (dict pattern->value, k bits; other patterns free).
    Reweighted least squares for several l_p, refit + prune; choose by (walk CX, #terms)."""
    W = walsh_matrix(k)
    xs = sorted(Dr)
    M = W[:, xs].T
    b = np.array([Dr[x] for x in xs])
    cands = []
    a0 = M.T @ np.linalg.solve(M @ M.T, b)
    starts = [(p, e, None) for p in (0.5, 0.1, 0.0) for e in (1.0, 0.1)]
    if k >= 9:
        starts = [(0.5, 1.0, None), (0.1, 1.0, None), (0.0, 0.1, None)]
    if k <= 8:
        rng = np.random.default_rng(12345)
        starts += [(0.1, 0.3, rng.uniform(0.2, 1.0, 2 ** k)) for _ in range(12)]
    for p, eps0, w0 in starts:
            a = a0.copy() if w0 is None else w0 * a0
            eps = eps0
            for it in range(45):
                w = (a * a + eps) ** (p / 2 - 1)
                Dinv = 1 / w
                G = (M * Dinv) @ M.T
                y = np.linalg.solve(G, b)
                a = Dinv * (M.T @ y)
                if it % 5 == 4:
                    eps = max(eps * 0.3, 1e-10)
            cands.append(_refit_prune(M, b, a))
    scored = []
    for c in cands:
        wc, order = walk(list(c))
        scored.append(((wc, len(c)), c, order))
    scored.sort(key=lambda t: (t[0], sorted(t[1])))
    return scored[0]


# ------------------------------------------------------------------ problem structure from ctx
def roles(ctx):
    R = ctx.roles
    L = R['link']
    vx = R['x']['vertex']
    vy = R['y']['vertex']
    ox = [w for w in R['x']['links'] if w != L]
    oy = [w for w in R['y']['links'] if w != L]
    return L, vx, vy, ox, oy


def bright_beta(ctx, v, o1, o2, L):
    """angle of the intertwiner bright vector (cos b, sin b) of vertex wire v in the class o1=o2=L=1."""
    h = np.asarray(ctx.h)
    st = [int(s) for s in ctx.states]
    betas = []
    for j, s in enumerate(st):
        if (s >> L) & 1 or not ((s >> o1) & 1 and (s >> o2) & 1):
            continue
        groups = {}
        for i in np.nonzero(np.abs(h[:, j]) > 1e-12)[0]:
            t = st[i]
            groups.setdefault(t & ~(1 << v), {})[(t >> v) & 1] = h[i, j]
        for gr in groups.values():
            a0 = gr.get(0, 0)
            a1 = gr.get(1, 0)
            ph = a0 if abs(a0) > 1e-12 else a1
            u = abs(ph) / ph
            betas.append(math.atan2((a1 * u).real, (a0 * u).real))
    if not betas:
        return None
    b = np.mod(np.array(betas), math.pi)
    b = np.where(b > math.pi / 2 + 1e-9, b - math.pi, b)
    if np.ptp(b) > 1e-6:
        raise RuntimeError('intertwiner bright vector not unique')
    return float(b[0])


def prefix(ctx, allflags=False, opt=(0, 0, 0, 0)):
    """theta-free class preparation: intertwiner flags (clean ancillas, real Margolus), intertwiner
    rotations, in-place parities q, L' = L xor q_x, M = q_x xor q_y (in place on the q_y wire)."""
    n = ctx.n_data
    L, vx, vy, ox, oy = roles(ctx)
    ops, inter = [], []
    for v, o in ((vx, ox), (vy, oy)):
        if len(o) == 2:
            beta = bright_beta(ctx, v, o[0], o[1], L)
            rot = beta is not None and abs(beta) > 1e-9
            if rot or allflags:
                inter.append((v, o, beta if rot else 0.0))
    flags = []
    for i, (v, o, beta) in enumerate(inter):
        f = n + i
        ops += marg(o[0], o[1], f)
        flags.append(f)
    for (v, o, beta), f in zip(inter, flags):
        if beta != 0.0:
            ops += c2ry(f, L, v, -2 * beta)
    q = {}
    for j, (v, o) in enumerate(((vx, ox), (vy, oy))):
        if len(o) == 2:
            a, b = (o[0], o[1]) if opt[j] == 0 else (o[1], o[0])
            ops.append(('cx', a, b))
            q[v] = b
        else:
            q[v] = o[0]
    qx, qy = q[vx], q[vy]
    if opt[2]:
        qx, qy = qy, qx
    ops.append(('cx', qx, L))
    if opt[3]:
        ops.append(('cx', qy, qx))
        qx, qy = qy, qx
    else:
        ops.append(('cx', qx, qy))
    return ops, len(flags), qx, qy, flags


def core_variants(ctx, qy):
    L, vx, vy, ox, oy = roles(ctx)
    Gs = [[('cx', vy, vx), ('ch', vx, vy)], [('cx', vx, vy), ('ch', vy, vx)],
          [('cx', vy, vx), ('z', vy), ('ch', vx, vy)], [('cx', vx, vy), ('z', vx), ('ch', vy, vx)]]
    czs = [[], [('cz', L, vx)], [('cz', L, vy)]]
    tails = [[], [('ch', vy, vx)], [('ch', vx, vy)], [('z', vx), ('ch', vy, vx)], [('z', vy), ('ch', vx, vy)]]
    out = []
    for G in Gs:
        for cz in czs:
            for t in (vx, vy):
                for pa in (0, 1):
                    for pb in (0, 1):
                        xs = [('x', L)] * pa + [('x', qy)] * pb
                        tof = xs + marg(L, qy, t) + xs
                        for tl in tails:
                            out.append(G + cz + tof + tl)
    return out


VARIANTS_2 = (15, 155, 255, 395)
VARIANTS_3 = (97, 99, 198, 337, 339, 436, 438)


def plan(ctx):
    key = (ctx.task, ctx.case)
    if key in _CACHE:
        return _CACHE[key]
    n = ctx.n_data
    L, vx, vy, ox, oy = roles(ctx)
    h = np.asarray(ctx.h)
    st = [int(s) for s in ctx.states]
    pre, nanc, qx, qy, flags = prefix(ctx, True)
    N = n + nanc
    idx = np.arange(2 ** N)
    Vp = simulate(st, N, pre)
    allv = core_variants(ctx, qy)
    pref = VARIANTS_3 if (len(ox) == 2 or len(oy) == 2) else VARIANTS_2
    best = None
    for tries in (pref, tuple(i for i in range(len(allv)) if i not in pref)):
        for vi in tries:
            core = allv[vi]
            V = _continue(Vp.copy(), idx, core)
            r = pivot_D(V, h, L)
            if r is None:
                continue
            typ, D = r
            others = [w for w in range(N) if w != L]
            Dr = {}
            for k, val in D.items():
                Dr[sum(((k >> w) & 1) << i for i, w in enumerate(others))] = val
            (wc, nt), sup, order = sparse_walsh(Dr, N - 1)
            extras, sup2 = basis_opt(sup, N - 1)
            wc2, order2 = walk(list(sup2))
            W = pre + core + [('cx', others[a], others[b]) for a, b in extras]
            ops = peephole(W + rotation_ops(L, typ, sup2, order2, others, 0.37) + inverse(W))
            score = (cx_cost(ops), len(sup2), vi)
            if best is None or score < best[0]:
                best = (score, W, typ, sup2, order2, others)
        if best is not None:
            break
    if best is None:
        raise RuntimeError('no frame variant gives the link-pivot form')
    res = (pre, nanc, best)
    _CACHE[key] = res
    return res


def _continue(psi, idx, ops):
    for op in ops:
        n_ = op[0]
        if n_ in _M1:
            _apply(psi, idx, op[1], _M1[n_])
        elif n_ == 'rz':
            a = op[2]
            _apply(psi, idx, op[1], np.diag([np.exp(-0.5j * a), np.exp(0.5j * a)]))
        elif n_ == 'cx':
            _apply(psi, idx, op[2], _M1['x'], op[1])
        elif n_ == 'cz':
            _apply(psi, idx, op[2], _M1['z'], op[1])
        elif n_ == 'ch':
            _apply(psi, idx, op[2], _M1['h'], op[1])
        else:
            raise ValueError(n_)
    return psi


def _walk_fast(sets):
    pts = sorted(s for s in sets if s != 0)
    d = lambda a, b: bin(a ^ b).count('1')
    cur, rem, order = 0, set(pts), []
    while rem:
        nx = min(rem, key=lambda s: (d(cur, s), s))
        order.append(nx)
        rem.remove(nx)
        cur = nx
    if not order:
        return 0
    def tot(o):
        return d(0, o[0]) + sum(d(o[i], o[i + 1]) for i in range(len(o) - 1)) + d(o[-1], 0)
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
    return best


def basis_opt(sup, k):
    """greedy linear change of the control basis by CX(a->b) before the walk (undone after it):
    a parity set S containing b becomes S xor {a}.  Accept while walk + 2 per CX decreases."""
    extras = []
    cur = dict(sup)
    cost = _walk_fast(cur)
    while True:
        best = None
        used = 0
        for S in cur:
            used |= S
        bits = [i for i in range(k) if used >> i & 1]
        for a in bits:
            for b in bits:
                if a == b:
                    continue
                new = {}
                for S, v in cur.items():
                    S2 = S ^ (1 << a) if (S >> b) & 1 else S
                    new[S2] = new.get(S2, 0) + v
                c = _walk_fast(new) + 2
                if c < cost and (best is None or c < best[0]):
                    best = (c, a, b, new)
        if best is None:
            return extras, cur
        cost, a, b, cur = best[0] - 2 * 0, best[1], best[2], best[3]
        cost = _walk_fast(cur)
        extras.append((a, b))


def _wires(op):
    return op[1:3] if op[0] in ('cx', 'cz', 'ch') else op[1:2]


def peephole(ops):
    """cancel pairs of identical self-inverse gates (and s/sdg, t/tdg) separated only by gates on other wires."""
    inv_of = {'s': 'sdg', 'sdg': 's', 't': 'tdg', 'tdg': 't'}
    out = []
    for op in ops:
        n_ = op[0]
        w = set(_wires(op))
        j = len(out) - 1
        done = False
        while j >= 0:
            prev = out[j]
            pw = set(_wires(prev))
            if pw & w:
                if n_ in ('cx', 'cz', 'ch', 'h', 'x', 'z') and prev == op:
                    del out[j]
                    done = True
                elif n_ in inv_of and prev[0] == inv_of[n_] and prev[1] == op[1]:
                    del out[j]
                    done = True
                break
            j -= 1
        if not done:
            out.append(op)
    return out


def rotation_ops(L, typ, sup, order, others, theta):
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
        if cur >> i & 1:
            ops.append(('cx', others[i], L))
    ops.append(('h', L))
    if typ == 'Y':
        ops.append(('s', L))
    return ops


def build(ctx):
    pre, nanc, best = plan(ctx)
    score, W, typ, sup, order, others = best
    L = ctx.roles['link']
    ops = peephole(W + rotation_ops(L, typ, sup, order, others, float(ctx.theta)) + inverse(W))
    b = ctx.new_builder()
    n = ctx.n_data
    anc = b.alloc(nanc) if nanc else []
    wmap = list(range(n)) + list(anc)
    for op in ops:
        n_ = op[0]
        if n_ == 'rz':
            b.rz(op[2], wmap[op[1]])
        elif n_ in ('cx', 'cz', 'ch'):
            getattr(b, n_)(wmap[op[1]], wmap[op[2]])
        else:
            getattr(b, n_)(wmap[op[1]])
    if nanc:
        b.free(anc)
    return b
