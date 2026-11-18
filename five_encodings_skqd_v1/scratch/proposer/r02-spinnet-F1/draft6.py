"""SUMMARY: vertex frame W (clean or dirty flag Margolus per 3-valent end, flag-controlled intertwiner Ry, shared-parity P = L xor q and M = q_x xor q_y in place, V = CX.CH, CZ(P,v), real Margolus Toffoli on (L, M) with the side read from L, CH tail) maps every bright pair onto an L-flip; R = H_L . Walsh phase polynomial (OMP/IRLS + support local search, Held-Karp parity walk) . H_L; per-case frame options from an offline search used as verified hints, general fallback.
DISCOVERY: the q-parity of a 3-valent end can be computed in place on one of its links (CX(o2,o1)) and then serve both P = L xor q (one CX into L) and M (CX of the other end's links into the same wire): 1 CX per frame side less than computing P and M separately (2x3-hop3 54 -> 52, 2x3-hop5 42 -> 40).
DISCOVERY: at 2-valent links the P = L xor q_x wire is not needed: a Margolus on (not L, not M) aligns the bright pair on the bright side when q = 0 and on the partner side when q = 1, so the frame is 6 CX (M, CX.CH, Margolus); the walk then needs 12 CX instead of 10, so the 2-valent total stays 24 (26 with a between wire).
DISCOVERY: frames ending in a gate that targets L (or any diagonal gate on non-L wires) commute with X_L (x) D and can be dropped; dropping the last CX of the flag-controlled intertwiner Ry (residual CZ) never gave a valid frame.
"""
import itertools
import numpy as np

FAMILY = "F1"
PARENT = "001"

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
    _, order = hk_walk(nz) if len(nz) <= 11 else greedy_walk(nz)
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
    c, res = _fit(cols, vals, sel)
    terms = [(tomask[m], float(cc)) for m, cc in zip(sel, c) if abs(cc) > 1e-12]
    return _wcost([m for m, _ in terms]), terms


def analyse(ctx):
    r = ctx.roles
    L = r['link']; vx = r['x']['vertex']; vy = r['y']['vertex']
    xo = [w for w in r['x']['links'] if w != L]
    yo = [w for w in r['y']['links'] if w != L]
    used = {L, vx, vy, *xo, *yo}
    btw = [w for w in range(ctx.n_data) if w not in used]
    return L, vx, vy, xo, yo, btw


def intertwiner_vecs(ctx):
    L, vx, vy, xo, yo, btw = analyse(ctx)
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h)
    idx = {s: i for i, s in enumerate(st)}
    out = {}
    for v, oth in ((vx, xo), (vy, yo)):
        if len(oth) < 2:
            continue
        vec = None
        for i, s in enumerate(st):
            if (s >> L) & 1 and all((s >> w) & 1 for w in oth) and not (s >> v) & 1:
                s1 = s | (1 << v)
                if s1 not in idx:
                    continue
                j = idx[s1]
                for k in range(len(st)):
                    a, bb = h[i, k], h[j, k]
                    if abs(a) > 1e-12 or abs(bb) > 1e-12:
                        vec = (a, bb)
                        break
                if vec is not None:
                    break
        out[v] = vec
    return out


def mc_ry(target, controls, phi):
    m = len(controls)
    terms = []
    for r in range(m + 1):
        for S in itertools.combinations(controls, r):
            mm = 0
            for q in S:
                mm |= 1 << q
            terms.append((mm, (-1) ** r / 2 ** m))
    pre = [('sdg', target), ('h', target)]
    return pre + walk_ops(target, terms, phi / 2) + [inv(o) for o in reversed(pre)]


def mc_ry_res(target, controls, phi, rr):
    """multi-controlled Ry as a Gray walk in the Y basis; rr = index of the control whose final CX is dropped
    (leaves a CZ(control, target) residual) or None."""
    if rr is None:
        return mc_ry(target, controls, phi)
    m = len(controls)
    c = list(controls)
    last = c.pop(rr)
    c.append(last)
    # gray code over controls with the last toggled control = c[-1]
    seq = [0]
    for i in range(1, 2 ** m):
        g = i ^ (i >> 1)
        seq.append(g)
    # standard reflected gray code ends at 1 << (m-1): last toggled bit is the top control -> c[-1]
    ops = [('sdg', target), ('h', target)]
    cur = 0
    for g in seq:
        d = g ^ cur
        j = 0
        while d:
            if d & 1:
                ops.append(('cx', c[j], target))
            d >>= 1
            j += 1
        cur = g
        r = bin(g).count('1')
        ops.append(('rz', 2 * (phi / 2) * ((-1) ** r / 2 ** m), target))
    # cur == 1 << (m-1): closing CX(c[-1]) dropped
    ops += [('h', target), ('s', target)]
    return ops


def space(ctx):
    L, vx, vy, xo, yo, btw = analyse(ctx)
    vecs = intertwiner_vecs(ctx)
    ends = [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]
    flagopts = []
    for v, oth in ends:
        vec = vecs[v]
        rot = vec is not None and abs(vec[1]) > 1e-12
        o = [('anc',), ('none',)]
        if not rot:
            for n1, n2 in ((0, 1), (1, 0), (1, 1)):
                o.append(('anc', n1, n2))
            for w in [q for q in range(ctx.n_data) if q not in oth and q not in (v,)]:
                for n1, n2 in ((0, 0), (0, 1), (1, 0), (1, 1)):
                    o.append(('xor', w, n1, n2) if (n1 or n2) else ('xor', w))
        flagopts.append(o)
    nrot = sum(1 for v, oth in ends if vecs[v] is not None and abs(vecs[v][1]) > 1e-12)
    dims = dict(
        fl=list(itertools.product(*flagopts)),
        flips=list(itertools.product((0, 1), repeat=nrot)),
        rres=list(itertools.product((None, 0, 1), repeat=nrot)),
        ryp=list(itertools.product((0, 1), repeat=nrot)),
        oq=[0, 1, 2],
        zs=[(), (vx,), (vy,), (vx, vy)],
        pf=[0, 1],
        mt=[('x', q) for q in xo] + [('y', q) for q in yo],
        vo=[0, 1],
        cz=[None, (vx, 0), (vx, 1), (vy, 0), (vy, 1)],
        nL=[0, 1], nM=[0, 1], t=[vx, vy], sw=[0, 1], kc=[0, 1])
    return dims


def gen_ops(ctx, opt):
    L, vx, vy, xo, yo, btw = analyse(ctx)
    n = ctx.n_data
    vecs = intertwiner_vecs(ctx)
    ends = [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]
    nanc = 0
    pre = []
    flags = {}
    for (v, oth), f in zip(ends, opt['fl']):
        if f[0] == 'anc':
            a = n + nanc
            nanc += 1
            lit = f[1:] if len(f) == 3 else (0, 0)
            pre += margolus(oth[0], oth[1], a, lit[0], lit[1])
            if lit == (0, 0):
                flags[v] = a
        elif f[0] == 'xor':
            lit = f[2:] if len(f) == 4 else (0, 0)
            pre += margolus(oth[0], oth[1], f[1], lit[0], lit[1])
    rots = [(v, oth) for v, oth in ends if vecs[v] is not None and abs(vecs[v][1]) > 1e-12]
    s1 = []
    late = []
    for (v, oth), fp, rr, yp in zip(rots, opt['flips'], opt.get('rres', (None,) * len(rots)), opt.get('ryp', (0,) * len(rots))):
        vec = vecs[v]
        ang = np.arctan2((vec[1] / vec[0]).real, 1.0)
        if yp:
            late += mc_ry(v, [L], -2 * ang + (2 * np.pi if fp else 0.0))
            continue
        ctl = [L, flags[v]] if v in flags else [L] + list(oth)
        s1 += mc_ry_res(v, ctl, -2 * ang + (2 * np.pi if fp else 0.0), rr)
    s2 = [('z', q) for q in opt['zs']]
    side, mt = opt['mt']
    so, oo = (xo, yo) if side == 'x' else (yo, xo)
    s3 = [('cx', o, mt) for o in so if o != mt]
    s3 += [('cx', mt, L)] if opt['pf'] else []
    s3 += late
    oq = opt.get('oq', 0)
    if oq and len(oo) == 2:
        qa, qb = (oo[0], oo[1]) if oq == 1 else (oo[1], oo[0])
        s3 += [('cx', qb, qa), ('cx', qa, mt)]
    else:
        s3 += [('cx', o, mt) for o in oo]
    a_, b_ = (vx, vy) if opt['vo'] == 0 else (vy, vx)
    s4 = [('cx', a_, b_), ('ch', b_, a_)]
    cz = opt['cz']
    if cz is not None:
        s4 += ([('x', L)] if cz[1] else []) + [('cz', L, cz[0])] + ([('x', L)] if cz[1] else [])
    nL, nM, t = opt['nL'], opt['nM'], opt['t']
    s5 = margolus(L, mt, t, 1 - nL, 1 - nM) if opt['sw'] == 0 else margolus(mt, L, t, 1 - nM, 1 - nL)
    s6 = [('ch', b_, a_)] if opt['kc'] else []
    return pre + s1 + s2 + s3 + s4 + s5 + s6, nanc


def variants(ctx, fix=None):
    dims = space(ctx)
    if fix:
        for k, v in fix.items():
            dims[k] = [v]
    keys = list(dims)
    for combo in itertools.product(*[dims[k] for k in keys]):
        opt = dict(zip(keys, combo))
        ops, nanc = gen_ops(ctx, opt)
        yield opt, ops, nanc




# ------------------------------------------------------------------ plan and build
# Search-order hints: per case, frame options found by the offline search.  Every hint is re-derived from ctx
# and verified exactly (pivot_fixed) at build time; an invalid or missing hint falls back to the general search.
HINTS = {
    '2x2-hop0': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 5, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}],
    '2x2-hop1': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 3, 'sw': 0, 'kc': 0}],
    '2x2-hop2': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 5, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}],
    '2x2-hop3': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 3, 'sw': 0, 'kc': 0}],
    '2x3-hop0': [{'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 0, 'cz': (5, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 1, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 1}],
    '2x3-hop1': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 3, 'sw': 0, 'kc': 0}],
    '2x3-hop2': [{'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 1), 'vo': 1, 'cz': (7, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('y', 4), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}],
    '2x3-hop3': [{'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (6, 1), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (7, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}],
    '2x3-hop4': [{'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 1}],
    '2x3-hop5': [{'fl': (('xor', 1),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('xor', 1),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('xor', 1),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (6, 1), 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 1}],
    '2x3-hop6': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 3, 'sw': 0, 'kc': 0}],
    '2x4-hop0': [{'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 0, 'cz': (5, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 1, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 1}],
    '2x4-hop1': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 3, 'sw': 0, 'kc': 0}],
    '2x4-hop2': [{'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 1), 'vo': 1, 'cz': (7, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('y', 4), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}],
    '2x4-hop3': [{'fl': (('anc',), ('anc',)), 'flips': (0, 0), 'rres': (None, None), 'ryp': (0, 0), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (7, 0), 'nL': 0, 'nM': 0, 't': 8, 'sw': 0, 'kc': 1}, {'fl': (('anc',), ('anc',)), 'flips': (0, 0), 'rres': (None, None), 'ryp': (0, 0), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (7, 1), 'nL': 0, 'nM': 0, 't': 8, 'sw': 0, 'kc': 1}, {'fl': (('anc',), ('anc',)), 'flips': (0, 0), 'rres': (None, None), 'ryp': (0, 0), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (8, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}],
    '2x4-hop4': [{'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 1}],
    '2x4-hop5': [{'fl': (('xor', 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (7, 0), 'nL': 0, 'nM': 0, 't': 8, 'sw': 0, 'kc': 1}, {'fl': (('xor', 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (7, 1), 'nL': 0, 'nM': 0, 't': 8, 'sw': 0, 'kc': 1}, {'fl': (('xor', 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (8, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}],
    '2x4-hop6': [{'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (6, 1), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (7, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}],
    '2x4-hop7': [{'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('anc', 0, 1), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 1}],
    '2x4-hop8': [{'fl': (('xor', 1),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('xor', 1),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 1), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, {'fl': (('xor', 1),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': (6, 1), 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 1}],
    '2x4-hop9': [{'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 1, 'kc': 0}, {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 1, 'cz': None, 'nL': 0, 'nM': 0, 't': 3, 'sw': 0, 'kc': 0}],
}

_CACHE = {}
FALLBACK_TRIES = 3000


def _score(ctx, opt, st, hz, L):
    ops, nanc = gen_ops(ctx, opt)
    pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
    if pf is None:
        return None
    fixed, rest, imag = pf
    wc, terms = walsh_improve(fixed, rest, 1)
    return (2 * cx_cost(ops) + wc, len(terms), nanc), ops, nanc, terms, imag


def _fallback_order(ctx):
    """general search, most frequently useful settings first."""
    dims = space(ctx)
    L, vx, vy, xo, yo, btw = analyse(ctx)
    pref = dict(nL=[0, 1], nM=[0, 1], kc=[1, 0], sw=[0, 1], pf=[1, 0])
    for k, v in pref.items():
        dims[k] = v
    dims['rres'] = [tuple([None] * len(dims['rres'][0]))]
    dims['cz'] = [c for c in dims['cz'] if c is not None] + [None]
    keys = list(dims)
    for combo in itertools.product(*[dims[k] for k in keys]):
        yield dict(zip(keys, combo))


def plan(ctx):
    key = ctx.case
    if key in _CACHE:
        return _CACHE[key]
    st = [int(s) for s in ctx.states]
    hz = hnz(np.asarray(ctx.h))
    L = ctx.roles['link']
    best = None
    for opt in HINTS.get(key, []):
        if best is not None:
            break
        try:
            r = _score(ctx, opt, st, hz, L)
        except (KeyError, IndexError, ValueError, TypeError):
            r = None
        if r is not None and (best is None or r[0] < best[0]):
            best = r
    if best is None:
        tries = 0
        for opt in _fallback_order(ctx):
            tries += 1
            ops, nanc = gen_ops(ctx, opt)
            pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
            if pf is not None:
                fixed, rest, imag = pf
                wc, terms = walsh_solve(fixed, rest, 0)
                sc = (2 * cx_cost(ops) + wc, len(terms), nanc)
                if best is None or sc < best[0]:
                    best = (sc, ops, nanc, terms, imag)
            if best is not None and tries > FALLBACK_TRIES:
                break
    assert best is not None, "no valid frame"
    _CACHE[key] = best
    return best


def emit(b, ops):
    for op in ops:
        n_, a = op[0], op[1:]
        if n_ in ('rz', 'p'):
            getattr(b, n_)(a[0], a[1])
        else:
            getattr(b, n_)(*a)


def build(ctx):
    _, ops, nanc, terms, imag = plan(ctx)
    L = ctx.roles['link']
    b = ctx.new_builder()
    anc = b.alloc(nanc) if nanc else []
    assert list(anc) == list(range(ctx.n_data, ctx.n_data + nanc)), anc
    full = ops + r_ops(L, terms, imag, ctx.theta) + [inv(o) for o in reversed(ops)]
    emit(b, full)
    if nanc:
        b.free(anc)
    return b
