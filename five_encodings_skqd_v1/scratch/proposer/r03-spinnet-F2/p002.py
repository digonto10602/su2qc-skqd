"""SUMMARY: class-mux frame of 001 (L' = L xor q, M = q_x xor q_y, flags at 3-valent ends, intertwiner C2Ry(f,L), Bell CX.CH, class-controlled real Margolus, CZ + CH tail, R = H_L . Walsh phase polynomial . H_L) where an intertwiner-free 3-valent end gets a free flag literal polarity and may write its flag into a data wire between the hop ends instead of an ancilla; per-case choices and Walsh supports memoised under a role-label signature, refitted and verified exactly at emission time, general search as fallback.
DISCOVERY: at a 3-valent end without intertwiner rotation the flag only linearises the walk, so any AND of literals (o0^p0)&(o2^p2) serves: X-conjugating the flag Margolus controls costs no CX and is a free affine basis change f -> f xor o0 / o2 / o0 xor o2 of the walk; on the y-link two-3-valent-end cases (2x3-hop4, 2x4-hop4, 2x4-hop7) the flag o0 & not o2 gives 62 -> 60 CX each.
DISCOVERY: the same flag need not be clean: a Margolus that XORs o0 & o2 into a between-ends data wire b (b -> b xor o0 o2, undone by W^dagger) frees the ancilla and shortens the walk, 42 -> 40 CX on 2x3-hop5 / 2x4-hop8 and 64 -> 62 on 2x4-hop5 (one wire fewer each); at intertwiner ends the flag must stay clean because the C2Ry needs the bare AND.
DISCOVERY: the 2-valent core (7 CX per side, 10-CX walk, 24 CX) is a strong local optimum (no 1-CX Clifford two-vertex map + 3-CX relative-phase doubly controlled gate, no Pauli decoration, no CH/CZ polarity, no free sign branch, no block reordering lowers it), and a 3-CX intertwiner C2Ry exists only up to a CZ/CX(f,v) correction that no core variant absorbs; the CZ + CH tail is needed only for the dark intertwiner states.
"""
import itertools
import math
import numpy as np

FAMILY = "F2"
PARENT = "001"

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


def simulate(states, n, ops):
    C = len(states)
    psi = np.zeros((2 ** n, C), complex)
    psi[np.asarray(states), np.arange(C)] = 1
    return _continue(psi, np.arange(2 ** n), ops)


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


def _parity_cols(xs, sets):
    """Walsh columns chi_S(x) for the patterns xs and parity sets S (no 2^k matrix)."""
    xs = np.asarray(xs, dtype=np.int64)
    out = np.empty((len(xs), len(sets)))
    for j, S in enumerate(sets):
        v = xs & S
        par = np.zeros(len(xs), dtype=np.int64)
        while v.any():
            par ^= (v & 1)
            v >>= 1
        out[:, j] = 1.0 - 2.0 * par
    return out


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
        a, b, cur = best[1], best[2], best[3]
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


def ends_info(ctx):
    """per 3-valent end (x first, then y): (tag, vertex, other links, beta or 0.0, flag wire)."""
    n = ctx.n_data
    L, vx, vy, ox, oy = roles(ctx)
    out = []
    for tag, v, o in (('x', vx, ox), ('y', vy, oy)):
        if len(o) == 2:
            beta = bright_beta(ctx, v, o[0], o[1], L)
            rot = beta is not None and abs(beta) > 1e-9
            out.append((tag, v, o, beta if rot else 0.0, n + len(out)))
    return out


def flag_wires(ctx, ends, tgt):
    """flag wire per 3-valent end: a clean ancilla, or (intertwiner-free end, tgt[tag] given) a data wire
    between the hop ends, into which the Margolus writes o0 & o1 reversibly (W is undone by W^dagger)."""
    n = ctx.n_data
    fw = {}
    na = 0
    for tag, v, o, beta, f in ends:
        if beta == 0.0 and tgt.get(tag) is not None:
            fw[tag] = tgt[tag]
        else:
            fw[tag] = n + na
            na += 1
    return fw, na


def prefix(ctx, cfg):
    """theta-free class preparation.  cfg = (lm, orient, pol): lm = (end whose parity enters L', end wire
    that holds M); orient[tag] = 0/1 parity orientation at a 3-valent end; pol[tag] = (p0, p1) literal
    polarity of the flag at an intertwiner-free 3-valent end (flag = (o0^p0) & (o1^p1)); optional cfg[3] =
    tgt[tag] = data wire that receives the flag instead of an ancilla (see flag_wires)."""
    lm, orient, pol = cfg[:3]
    tgt = cfg[3] if len(cfg) > 3 else {}
    L, vx, vy, ox, oy = roles(ctx)
    ends = ends_info(ctx)
    fw, nanc = flag_wires(ctx, ends, tgt)
    ops = []
    for tag, v, o, beta, f in ends:
        p0, p1 = pol.get(tag, (0, 0)) if beta == 0.0 else (0, 0)
        xs = [('x', o[0])] * p0 + [('x', o[1])] * p1
        ops += xs + marg(o[0], o[1], fw[tag]) + xs
    for tag, v, o, beta, f in ends:
        if beta != 0.0:
            ops += c2ry(fw[tag], L, v, -2 * beta)
    q = {'x': ox[0] if len(ox) == 1 else None, 'y': oy[0] if len(oy) == 1 else None}
    for tag, v, o, beta, f in ends:
        a, b = (o[0], o[1]) if orient.get(tag, 0) == 0 else (o[1], o[0])
        ops.append(('cx', a, b))
        q[tag] = b
    ls = q[lm[0]]
    mt = q[lm[1]]
    ms = q['x'] if lm[1] == 'y' else q['y']
    ops += [('cx', ls, L), ('cx', ms, mt)]
    return ops, nanc, mt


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


# ------------------------------------------------------------------ role labels, signature, memo
def label_map(ctx, ends, fw=None):
    L, vx, vy, ox, oy = roles(ctx)
    lab = {L: 'L', vx: 'vx', vy: 'vy'}
    for i, w in enumerate(ox):
        lab[w] = 'x%d' % i
    for i, w in enumerate(oy):
        lab.setdefault(w, 'y%d' % i)
    rest = sorted(w for w in range(ctx.n_data) if w not in lab)
    for i, w in enumerate(rest):
        lab[w] = 'b%d' % i
    if fw is None:
        fw = {tag: f for tag, v, o, beta, f in ends}
    for tag, w in fw.items():
        if w >= ctx.n_data:
            lab[w] = 'f' + tag
    return lab


def signature(ctx, ends, lab):
    R = ctx.roles
    btw = sorted(lab[w] for grp in R['between'] for w in grp)
    rot = tuple((tag, int(round(3 * beta / math.pi))) for tag, v, o, beta, f in ends)
    return '%s|%d|%d|%d,%d|%s|%s' % (R['direction'], ctx.n_data, len(ctx.states), len(R['x']['links']),
                                       len(R['y']['links']), rot, ','.join(btw))


# signature -> candidate entries (lm, orient, pol, variant, axis, support, walk order, basis CX) found offline
# by the same _search; parity sets as '+'-joined role labels.  Coefficients are refitted from ctx.h and
# every entry is verified exactly at emission time; a miss falls back to _search.
MEMO = {
    'x|6|36|2,2|()|b0,x0': [(['x', 'y'], {}, {}, 255, 'Y', ['b0+y0', 'x0+b0+y0', 'b0+y0+vx', 'x0+b0+y0+vx', 'b0+vy', 'x0+b0+vy', 'x0+b0+y0+vy', 'b0+vx+vy', 'x0+b0+vx+vy'], ['b0+vy', 'b0+vx+vy', 'x0+b0+vx+vy', 'x0+b0+vy', 'x0+b0+y0+vy', 'x0+b0+y0', 'x0+b0+y0+vx', 'b0+y0+vx', 'b0+y0'], [], {})],
    'x|6|36|2,2|()|b0,y0': [(['x', 'y'], {}, {}, 395, 'Y', ['b0', 'b0+x0', 'b0+vx', 'b0+y0+vx', 'b0+x0+y0+vx', 'b0+vy', 'b0+x0+vy', 'b0+y0+vx+vy', 'b0+x0+y0+vx+vy'], ['b0+vx', 'b0+y0+vx', 'b0+x0+y0+vx', 'b0+x0+y0+vx+vy', 'b0+y0+vx+vy', 'b0+vy', 'b0+x0+vy', 'b0+x0', 'b0'], [], {})],
    "x|7|78|2,3|(('y', -1),)|b0,x0": [(['x', 'y'], {'y': 0}, {}, 337, 'Y', ['b0', 'x0+b0+y1', 'b0+vx', 'b0+y1+vx', 'x0+b0+y1+vx', 'x0+b0+vy', 'b0+y1+vy', 'x0+b0+y1+vy', 'b0+vx+vy', 'x0+b0+vx+vy', 'b0+y1+vx+vy'], ['b0', 'b0+vx', 'b0+y1+vx', 'x0+b0+y1+vx', 'x0+b0+y1', 'x0+b0+y1+vy', 'x0+b0+vy', 'x0+b0+vx+vy', 'b0+vx+vy', 'b0+y1+vx+vy', 'b0+y1+vy'], [], {})],
    "x|7|78|3,2|(('x', 0),)|b0,y0": [(['x', 'y'], {'x': 0}, {'x': [0, 0]}, 337, 'Y', ['b0', 'b0+x1', 'b0+y0', 'b0+x1+vx', 'b0+y0+vx', 'b0+x1+y0+vx', 'b0+y0+vy', 'b0+x1+y0+vy', 'b0+vx+vy', 'b0+x1+vx+vy', 'b0+x1+y0+vx+vy'], ['b0', 'b0+x1', 'b0+x1+vx', 'b0+x1+y0+vx', 'b0+y0+vx', 'b0+y0', 'b0+y0+vy', 'b0+x1+y0+vy', 'b0+x1+y0+vx+vy', 'b0+x1+vx+vy', 'b0+vx+vy'], [], {'x': 'b0'}), (['x', 'y'], {'x': 0}, {'x': [0, 0]}, 337, 'Y', ['b0', 'b0+x1', 'b0+y0+fx', 'b0+x1+vx+fx', 'b0+y0+vx+fx', 'b0+x1+y0+vx+fx', 'b0+y0+vy+fx', 'b0+x1+y0+vy+fx', 'b0+vx+vy+fx', 'b0+x1+vx+vy+fx', 'b0+x1+y0+vx+vy+fx'], ['b0', 'b0+x1', 'b0+x1+vx+fx', 'b0+x1+y0+vx+fx', 'b0+y0+vx+fx', 'b0+y0+fx', 'b0+y0+vy+fx', 'b0+x1+y0+vy+fx', 'b0+x1+y0+vx+vy+fx', 'b0+x1+vx+vy+fx', 'b0+vx+vy+fx'], [], {})],
    "x|8|156|2,3|(('y', 1),)|b0,b1,y0": [(['x', 'y'], {'y': 0}, {}, 337, 'Y', ['b0+b1', 'b0+b1+y1', 'b0+x0+b1+y1', 'b0+b1+vx', 'b0+x0+b1+vx', 'b0+x0+b1+y1+vx', 'b0+x0+b1+vy', 'b0+b1+y1+vy', 'b0+x0+b1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+x0+b1+y1+vx+vy'], ['b0+b1', 'b0+b1+y1', 'b0+x0+b1+y1', 'b0+x0+b1+y1+vx', 'b0+x0+b1+y1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+b1+y1+vy', 'b0+x0+b1+vy', 'b0+x0+b1+vx+vy', 'b0+x0+b1+vx', 'b0+b1+vx'], [], {})],
    "x|8|156|3,2|(('x', 1),)|b0,b1,x1": [(['x', 'y'], {'x': 0}, {}, 337, 'Y', ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+x1+b1+y0', 'x0+b0+b1+vx', 'x0+b0+b1+y0+vx', 'x0+b0+x1+b1+y0+vx', 'x0+b0+b1+y0+vy', 'x0+b0+x1+b1+y0+vy', 'x0+b0+b1+vx+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y0+vx+vy'], ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+x1+b1+y0', 'x0+b0+x1+b1+y0+vx', 'x0+b0+b1+y0+vx', 'x0+b0+b1+y0+vx+vy', 'x0+b0+b1+y0+vy', 'x0+b0+x1+b1+y0+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+vx+vy', 'x0+b0+b1+vx'], [], {})],
    "x|9|340|3,3|(('x', 0), ('y', 1))|b0,b1,y0": [(['x', 'y'], {'x': 0, 'y': 0}, {'x': [0, 0]}, 337, 'Y', ['b0+b1', 'b0+x1+b1', 'b0+b1+y1', 'b0+x1+b1+y1', 'b0+b1+vx', 'b0+x1+b1+vx', 'b0+b1+y1+vx', 'b0+x1+b1+y1+vx', 'b0+b1+vy', 'b0+x1+b1+vy', 'b0+b1+y1+vy', 'b0+x1+b1+y1+vy', 'b0+b1+vx+vy', 'b0+x1+b1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+x1+b1+y1+vx+vy'], ['b0+b1', 'b0+x1+b1', 'b0+x1+b1+y1', 'b0+b1+y1', 'b0+b1+y1+vx', 'b0+b1+vx', 'b0+x1+b1+vx', 'b0+x1+b1+y1+vx', 'b0+x1+b1+y1+vx+vy', 'b0+x1+b1+y1+vy', 'b0+x1+b1+vy', 'b0+x1+b1+vx+vy', 'b0+b1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+b1+y1+vy', 'b0+b1+vy'], [], {'x': 'b0'}), (['x', 'y'], {'x': 0, 'y': 0}, {'x': [0, 0]}, 337, 'Y', ['b0+b1+fx', 'b0+x1+b1+fx', 'b0+b1+y1+fx', 'b0+x1+b1+y1+fx', 'b0+b1+vx+fx', 'b0+x1+b1+vx+fx', 'b0+b1+y1+vx+fx', 'b0+x1+b1+y1+vx+fx', 'b0+b1+vy+fx', 'b0+x1+b1+vy+fx', 'b0+b1+y1+vy+fx', 'b0+x1+b1+y1+vy+fx', 'b0+b1+vx+vy+fx', 'b0+x1+b1+vx+vy+fx', 'b0+b1+y1+vx+vy+fx', 'b0+x1+b1+y1+vx+vy+fx'], ['b0+b1+fx', 'b0+x1+b1+fx', 'b0+x1+b1+y1+fx', 'b0+b1+y1+fx', 'b0+b1+y1+vx+fx', 'b0+b1+vx+fx', 'b0+x1+b1+vx+fx', 'b0+x1+b1+y1+vx+fx', 'b0+x1+b1+y1+vx+vy+fx', 'b0+x1+b1+y1+vy+fx', 'b0+x1+b1+vy+fx', 'b0+x1+b1+vx+vy+fx', 'b0+b1+vx+vy+fx', 'b0+b1+y1+vx+vy+fx', 'b0+b1+y1+vy+fx', 'b0+b1+vy+fx'], [], {})],
    "x|9|340|3,3|(('x', 1), ('y', -1))|b0,b1,x1": [(['x', 'y'], {'x': 0, 'y': 0}, {}, 337, 'Y', ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+y1', 'x0+b0+x1+b1+y1', 'x0+b0+b1+vx', 'x0+b0+x1+b1+vx', 'x0+b0+b1+y1+vx', 'x0+b0+x1+b1+y1+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y1+vy', 'x0+b0+x1+b1+y1+vy', 'x0+b0+b1+vx+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y1+vx+vy', 'x0+b0+x1+b1+y1+vx+vy'], ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+x1+b1+y1', 'x0+b0+b1+y1', 'x0+b0+b1+y1+vx', 'x0+b0+b1+vx', 'x0+b0+x1+b1+vx', 'x0+b0+x1+b1+y1+vx', 'x0+b0+x1+b1+y1+vx+vy', 'x0+b0+x1+b1+y1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+vx+vy', 'x0+b0+b1+y1+vx+vy', 'x0+b0+b1+y1+vy', 'x0+b0+b1+vy'], [], {})],
    'y|5|18|2,2|()|': [(['x', 'y'], {}, {}, 15, 'X', ['', 'x0', 'vx', 'x0+vx', 'x0+vy', 'y0+vy', 'x0+y0+vy', 'y0+vx+vy', 'x0+y0+vx+vy'], ['vx', 'x0+vx', 'x0+y0+vx+vy', 'y0+vx+vy', 'y0+vy', 'x0+y0+vy', 'x0+vy', 'x0'], [], {}), (['x', 'y'], {}, {}, 15, 'X', ['', 'x0', 'vx', 'x0+vx', 'vy', 'y0+vy', 'x0+y0+vy', 'y0+vx+vy', 'x0+y0+vx+vy'], ['vy', 'y0+vy', 'x0+y0+vy', 'x0+y0+vx+vy', 'y0+vx+vy', 'vx', 'x0+vx', 'x0'], [], {})],
    "y|7|85|3,3|(('x', 0), ('y', -1))|": [(['x', 'y'], {'x': 0, 'y': 0}, {'x': [0, 1]}, 97, 'X', ['fx', 'x1+fx', 'y1+fx', 'x1+y1+fx', 'vx+fx', 'x1+vx+fx', 'y1+vx+fx', 'x1+y1+vx+fx', 'vy+fx', 'x1+vy+fx', 'y1+vy+fx', 'x1+y1+vy+fx', 'vx+vy+fx', 'x1+vx+vy+fx', 'y1+vx+vy+fx', 'x1+y1+vx+vy+fx'], ['fx', 'x1+fx', 'x1+y1+fx', 'y1+fx', 'y1+vx+fx', 'vx+fx', 'x1+vx+fx', 'x1+y1+vx+fx', 'x1+y1+vx+vy+fx', 'x1+y1+vy+fx', 'x1+vy+fx', 'x1+vx+vy+fx', 'vx+vy+fx', 'y1+vx+vy+fx', 'y1+vy+fx', 'vy+fx'], [], {})],
}

def _set_of(labels, others, lab):
    idx = {lab[w]: i for i, w in enumerate(others)}
    S = 0
    for x in labels.split('+'):
        if x:
            S |= 1 << idx[x]
    return S


def _labels_of(S, others, lab):
    return '+'.join(lab[others[i]] for i in range(len(others)) if S >> i & 1)


def _evaluate(ctx, cfg, vi, st, h, idx_cache):
    """frame W for (cfg, variant); returns (score, W, typ, sup, order, others) or None."""
    n = ctx.n_data
    L = ctx.roles['link']
    pre, nanc, mt = prefix(ctx, cfg)
    N = n + nanc
    core = core_variants(ctx, mt)[vi]
    W0 = pre + core
    V = simulate(st, N, W0)
    r = pivot_D(V, h, L)
    if r is None:
        return None
    typ, D = r
    others = [w for w in range(N) if w != L]
    Dr = {}
    for k, val in D.items():
        Dr[sum(((k >> w) & 1) << i for i, w in enumerate(others))] = val
    (wc, nt), sup, order = sparse_walsh(Dr, N - 1)
    extras, sup2 = basis_opt(sup, N - 1)
    wc2, order2 = walk(list(sup2))
    W = W0 + [('cx', others[a], others[b]) for a, b in extras]
    ops = peephole(W + rotation_ops(L, typ, sup2, order2, others, 0.37) + inverse(W))
    score = (cx_cost(ops), len(sup2))
    return score, W, typ, sup2, order2, others, extras, nanc


def _from_memo(ctx, ends, lab, st, h):
    best = None
    for entry in MEMO.get(signature(ctx, ends, lab), []):
        r = _try_entry(ctx, lab, st, h, entry)
        if r is None:
            continue
        W, typ, sup, order, others, nanc = r
        L = ctx.roles['link']
        c = cx_cost(peephole(W + rotation_ops(L, typ, sup, order, others, 0.37) + inverse(W)))
        if best is None or c < best[0]:
            best = (c, r)
    return None if best is None else best[1]


def _try_entry(ctx, lab, st, h, entry):
    lm, orient, pol, vi, typ_m, sup_l, order_l, extras_l = entry[:8]
    tgt_l = entry[8] if len(entry) > 8 else {}
    inv0 = {v: k for k, v in lab.items()}
    if any(x not in inv0 for x in tgt_l.values()):
        return None
    tgt = {k: inv0[x] for k, x in tgt_l.items()}
    ends = ends_info(ctx)
    if any(t not in [e[0] for e in ends if e[3] == 0.0] for t in tgt):
        return None
    lab = label_map(ctx, ends, flag_wires(ctx, ends, tgt)[0])
    cfg = (tuple(lm), dict(orient), {k: tuple(v) for k, v in pol.items()}, tgt)
    n = ctx.n_data
    L = ctx.roles['link']
    pre, nanc, mt = prefix(ctx, cfg)
    N = n + nanc
    others = [w for w in range(N) if w != L]
    inv = {v: k for k, v in lab.items()}
    if any(x not in inv for s in sup_l for x in s.split('+') if x):
        return None
    W = pre + core_variants(ctx, mt)[vi] + [('cx', inv[a], inv[b]) for a, b in extras_l]
    r = pivot_D(simulate(st, N, W), h, L)
    if r is None or r[0] != typ_m:
        return None
    typ, D = r
    sets = [_set_of(s, others, lab) for s in sup_l]
    order = [_set_of(s, others, lab) for s in order_l]
    xs = []
    b = []
    for k, val in D.items():
        xs.append(sum(((k >> w) & 1) << i for i, w in enumerate(others)))
        b.append(val)
    M = _parity_cols(xs, sets)
    sol = np.linalg.lstsq(M, np.array(b), rcond=None)[0]
    if np.max(np.abs(M @ sol - np.array(b))) > 1e-10:
        return None
    sup = {S: float(v) for S, v in zip(sets, sol)}
    return W, typ, sup, order, others, nanc


def _search(ctx, ends, st, h):
    tags3 = [e[0] for e in ends]
    norot = [e[0] for e in ends if e[3] == 0.0]
    pref = VARIANTS_3 if ends else VARIANTS_2
    best = None
    used = set(w for e in ends for w in (e[1],) + tuple(e[2]))
    L, vx, vy, ox, oy = roles(ctx)
    used |= {L, vx, vy, *ox, *oy}
    btw = [w for w in range(ctx.n_data) if w not in used]
    for pols in itertools.product(((0, 0), (0, 1), (1, 0), (1, 1)), repeat=len(norot)):
        for tg in itertools.product([None] + btw, repeat=len(norot)):
            if len(set(t for t in tg if t is not None)) < len([t for t in tg if t is not None]):
                continue
            cfg = (('x', 'y'), {t: 0 for t in tags3}, dict(zip(norot, pols)), dict(zip(norot, tg)))
            for vi in pref:
                r = _evaluate(ctx, cfg, vi, st, h, None)
                if r is not None and (best is None or r[0] < best[0]):
                    best = r
    if best is None:
        cfg = (('x', 'y'), {t: 0 for t in tags3}, {})
        for vi in range(len(core_variants(ctx, 0))):
            if vi in pref:
                continue
            r = _evaluate(ctx, cfg, vi, st, h, None)
            if r is not None and (best is None or r[0] < best[0]):
                best = r
    if best is None:
        raise RuntimeError('no frame variant gives the link-pivot form')
    score, W, typ, sup, order, others, extras, nanc = best
    return W, typ, sup, order, others, nanc


def plan(ctx):
    key = (ctx.task, ctx.case)
    if key in _CACHE:
        return _CACHE[key]
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h)
    ends = ends_info(ctx)
    lab = label_map(ctx, ends)
    res = _from_memo(ctx, ends, lab, st, h)
    if res is None:
        res = _search(ctx, ends, st, h)
    _CACHE[key] = res
    return res


def build(ctx):
    W, typ, sup, order, others, nanc = plan(ctx)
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
