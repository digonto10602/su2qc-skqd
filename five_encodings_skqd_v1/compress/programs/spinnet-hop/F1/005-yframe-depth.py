"""SUMMARY: the 843-CX plan of 004 (frame W: flag Margolus, flag-controlled intertwiner Ry, shared q-parity, CX.CH, CZ, real Margolus, CH tail; Z/8 symmetric phases; R = H_L . doubly open Walsh parity walk . H_L with start and end in the absorbable stray space E; verified per-case hints, general fallback) emitted through exact CX-neutral rewrites: Clebsch rotations rz(m pi/12), m = +-2, +-4 mod 12, as rz((m-3) pi/12) . T (cheaper pi/12 synthesis class, -3 T each), real Margolus cores in the Y frame (HSH . T CX T CX Tdg CX Tdg . HSdgH), merged diagonal runs and cancelled H/X pairs, depth-minimal Gray order of every closed 4-CX sub-walk, H.Sdg / S.H at clean-ancilla ends.
DISCOVERY: the 23-CX 2-valent circuit is locally CX-minimal even with free angle-dependent one-qubit gates: on 2x2-hop1 (theta = 0.37) every one of its 23 CX, deformed continuously to exp(i a (1-Z_c)(1-X_t)/4) with all 1q gates refitted (Levenberg-Marquardt from the exact point), fails at the first step a = 3.06 (residual 6e-6 to 2e-2; the CH's CX alone bends to a = 1.49 and then fails); single insert / delete / replace moves of any CX, CZ or CH in W give >= 23.
DISCOVERY: the x-link Jordan-Wigner offset cannot be bought back by collecting J: CX-collecting J into one between wire costs 2(|J|-1) and removes exactly 2(|J|-1) walk CX (2x3-hop3: 57 frames at 50, none below; two-level plateau search over insert/delete/replace/collect-two moves of W: none below 50); a gain needs the collected wire inside E, i.e. an L-wire time equal to L xor J xor (invariant) inside W, which no CX-neutral move of W creates.
DISCOVERY: a two-pivot R (X_L rotation for the M=1 SWAP pairs, X_L X_vy rotation for the Lambda pairs, frame CX(vx,vy).CH(vy,vx) only) needs just 2 Walsh terms for the first generator, but the second is a delta on 2 of 16 fully specified patterns (the antisymmetric Lambda-dark states sit on the would-be don't-cares), i.e. 16 terms: the a-dependent Lambda amplitude (1 vs 1/2) is what forces the Margolus and the 9-term support.
"""
import itertools
import numpy as np

FAMILY = "F1"
PARENT = "004"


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
    pc = int.bit_count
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
    pc = int.bit_count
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
    if opt.get('p4', 0):
        oa = [o for o in so if o != mt][0]
        s3 = [('cx', oa, mt), ('cx', oa, L), ('cx', mt, L), ('cx', oa, L)]
    elif opt.get('p3', 0) and len(so) == 2:
        oa = [o for o in so if o != mt][0]
        f1, f2 = (oa, mt) if opt['p3'] == 1 else (mt, oa)
        s3 = [('cx', f1, L), ('cx', f2, L), ('cx', oa, mt)]
    else:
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






# ------------------------------------------------------------------ Z/4 module algebra (Howell form over Z/2^k)
class Howell:
    """row echelon (Howell) form over Z/mod (mod a power of 2); rows carry tag columns that record the
    combination of the generators, so a member's coefficients can be read off."""

    def __init__(self, gens, mod):
        self.mod = mod
        K = len(gens)
        n = len(gens[0]) if gens else 0
        self.n, self.K = n, K
        cur = []
        for k, g in enumerate(gens):
            r = np.zeros(n + K, dtype=np.int64)
            r[:n] = np.asarray(g, dtype=np.int64) % mod
            r[n + k] = 1
            cur.append(r)
        self.piv = []
        for c in range(n):
            best, bv = None, 99
            for i, r in enumerate(cur):
                v = int(r[c]) % mod
                if v:
                    vv = (v & -v).bit_length() - 1
                    if vv < bv:
                        bv, best = vv, i
            if best is None:
                continue
            pr = cur.pop(best)
            u = int(pr[c]) >> bv
            pr = (pr * pow(u, -1, mod)) % mod
            nxt = []
            for r in cur:
                if int(r[c]) % mod:
                    r = (r - (int(r[c]) >> bv) * pr) % mod
                if r[:n].any():
                    nxt.append(r)
            if bv > 0:
                ex = (pr * (mod >> bv)) % mod
                if ex[:n].any():
                    nxt.append(ex)
            self.piv.append((c, 1 << bv, pr))
            cur = nxt

    def solve(self, t):
        """coefficients a (len K) with sum a_k gen_k = t (mod), or None."""
        n = self.n
        r = np.zeros(n + self.K, dtype=np.int64)
        r[:n] = np.asarray(t, dtype=np.int64) % self.mod
        for c, pv, pr in self.piv:
            x = int(r[c])
            if x and x % pv == 0:
                r = (r - (x // pv) * pr) % self.mod
        if r[:n].any():
            return None
        return (-r[n:]) % self.mod


# ------------------------------------------------------------------ wire-time phase functions of a frame
def wire_functions(S, ops, nq):
    """Walk W^dag from the frame boundary over the boundary patterns S.  A Z on wire q in the gap before ops[pos]
    of W (equivalently right after inv(ops[pos]) in W^dag) acts on boundary pattern y as (-1)^vec[y] whenever
    every pattern of W_suffix^dag|y> has the same bit q.  Returns [(pos, q, vec)] with distinct vecs."""
    m = len(S)
    st = (np.asarray(S, dtype=np.int64), np.arange(m, dtype=np.int64), np.ones(m, complex), m)
    out, seen = [], set()

    def harvest(st, pos):
        idx, col = st[0], st[1]
        for q in range(nq):
            b = (idx >> q) & 1
            mn = np.full(m, 2, dtype=np.int64)
            mx = np.full(m, -1, dtype=np.int64)
            np.minimum.at(mn, col, b)
            np.maximum.at(mx, col, b)
            if np.all(mn == mx):
                key = mn.tobytes()
                if key not in seen:
                    seen.add(key)
                    out.append((pos, q, mn.copy()))
    harvest(st, len(ops))
    for i in range(len(ops) - 1, -1, -1):
        st = sp_apply(st, inv(ops[i]))
        harvest(st, i)
    return out


PHG = {1: ('t',), 2: ('s',), 3: ('s', 't'), 4: ('z',), 5: ('z', 't'), 6: ('sdg',), 7: ('tdg',)}


def phg(q, k):
    return [(g, q) for g in PHG[k % 8]] if k % 8 else []


def merge_phases(aph):
    """sum the Z/8 exponents of phases at the same (gap, wire)."""
    acc = {}
    for pos, q, k in aph:
        acc[(pos, q)] = (acc.get((pos, q), 0) + k) % 8
    return [(pos, q, k) for (pos, q), k in sorted(acc.items()) if k]


def frame_with_phases(ops, aph):
    """W' = W with diagonal gates S^k inserted before ops[pos]; aph: list of (pos, q, k)."""
    out = []
    for i in range(len(ops) + 1):
        for pos, q, k in aph:
            if pos == i:
                out += phg(q, k)
        if i < len(ops):
            out.append(ops[i])
    return out


def frame_inverse(ops, aph, bph):
    """W'^dag with the extra output-side phases bph (pos, q, k) inserted at their W^dag gaps."""
    out = []
    for i in range(len(ops), -1, -1):
        for pos, q, k in aph:
            if pos == i:
                out += phg(q, -k)
        for pos, q, k in bph:
            if pos == i:
                out += phg(q, k)
        if i > 0:
            out.append(inv(ops[i - 1]))
    return out


def boundary_set(ctx, ops, nanc, st):
    L = ctx.roles['link']
    state = run(start(st), ops)
    idx = state[0]
    return np.unique(np.concatenate([idx, idx ^ (1 << L)]))


def howell_kernel(M, mod):
    """generators (over Z/mod) of {a : a M = 0 mod mod}; M is K x P."""
    K, P = M.shape
    rows = [np.concatenate([M[k] % mod, np.eye(K, dtype=np.int64)[k]]) for k in range(K)]
    cur = rows
    out = []
    n = P + K
    for c in range(n):
        best, bv = None, 99
        for i, r in enumerate(cur):
            v = int(r[c]) % mod
            if v:
                vv = (v & -v).bit_length() - 1
                if vv < bv:
                    bv, best = vv, i
        if best is None:
            continue
        pr = cur.pop(best)
        u = int(pr[c]) >> bv
        pr = (pr * pow(u, -1, mod)) % mod
        nxt = []
        for r in cur:
            if int(r[c]) % mod:
                r = (r - (int(r[c]) >> bv) * pr) % mod
            if r.any():
                nxt.append(r)
        if bv > 0:
            ex = (pr * (mod >> bv)) % mod
            if ex.any():
                nxt.append(ex)
        if c >= P:
            out.append(pr[P:].copy())
        cur = nxt
    return out


def sign_options(ctx, ops, nanc, st, hz, funcs, maxdim=7, use_t=True):
    """symmetric phase sets aph (lists of (pos,q,k), S^(k/2) / T^k gates) giving distinct real sign patterns of
    the pivot diagonal; Clifford (Z/4) options first, then the ones that need T gates.  First option: none."""
    L = ctx.roles['link']
    ntot = ctx.n_data + nanc
    pf = pivot_fixed(run(start(st), ops), L, ntot, hz, len(st))
    if pf is None:
        return []
    fixed, rest, imag = pf
    S = boundary_set(ctx, ops, nanc, st)
    pos = {int(s): i for i, s in enumerate(S)}
    pairs = []
    for key, v in fixed.items():
        if abs(v) < 1e-12:
            continue
        y0 = 0
        for b, w in zip(key, rest):
            if b:
                y0 |= 1 << w
        if y0 in pos and (y0 | (1 << L)) in pos:
            pairs.append((pos[y0], pos[y0 | (1 << L)]))
    if not funcs or not pairs:
        return [[]]
    D = np.array([[int(f[2][i1]) - int(f[2][i0]) for i0, i1 in pairs] for f in funcs], dtype=np.int64)
    K = len(funcs)
    gens = []
    for k in range(K):
        a = np.zeros(K, dtype=np.int64)
        a[k] = 4
        gens.append(a)
    for kv in howell_kernel(D % 2, 2):
        gens.append(2 * np.asarray(kv, dtype=np.int64))
    if use_t:
        for kv in howell_kernel(D % 4, 4):
            gens.append(np.asarray(kv, dtype=np.int64))
    basis = []
    for a in gens:
        e = (a @ D) % 8
        if np.any(e % 4):
            continue
        v = (e // 4) % 2
        aa = a.copy()
        for (bv, ba, p) in basis:
            if v[p]:
                v = v ^ bv
                aa = (aa + ba) % 8
        if v.any():
            basis.append((v, aa, int(np.argmax(v))))
        if len(basis) >= maxdim:
            break
    opts = []
    seen = set()
    for bits in itertools.product((0, 1), repeat=len(basis)):
        a = np.zeros(K, dtype=np.int64)
        for bt, (bv, ba, p) in zip(bits, basis):
            if bt:
                a = (a + ba) % 8
        e = (a @ D) % 8
        if np.any(e % 4):
            continue
        key = ((e // 4) % 2).tobytes()
        if key in seen:
            continue
        seen.add(key)
        opts.append([(funcs[k][0], funcs[k][1], int(a[k])) for k in range(K) if a[k] % 8])
    opts.sort(key=lambda o: (sum(k % 2 for _, _, k in o), len(o)))
    return opts


def gf2_left_kernel(M):
    K, P = M.shape
    A = np.concatenate([M % 2, np.eye(K, dtype=np.int64)], axis=1)
    r = 0
    for c in range(P):
        piv = None
        for i in range(r, K):
            if A[i, c]:
                piv = i
                break
        if piv is None:
            continue
        A[[r, piv]] = A[[piv, r]]
        for i in range(K):
            if i != r and A[i, c]:
                A[i] ^= A[r]
        r += 1
    return [A[i, P:] for i in range(r, K)]


def stray_solver(S, L, funcs):
    gens = [f[2] for f in funcs] + [np.ones(len(S), dtype=np.int64)]
    return (Howell(gens, 4), Howell(gens, 8))


def stray_phases(H, S, L, funcs, e):
    """output-side phases (pos,q,k) realising (-1)^{L (e.y)} up to a constant on S, or None."""
    Lb = (S >> L) & 1
    eb = np.zeros(len(S), dtype=np.int64)
    w = 0
    m = e
    while m:
        if m & 1:
            eb ^= (S >> w) & 1
        m >>= 1
        w += 1
    a = H[0].solve((2 * Lb * eb) % 4)
    if a is not None:
        a = 2 * a
    else:
        a = H[1].solve((4 * Lb * eb) % 8)
    if a is None:
        return None
    return [(funcs[k][0], funcs[k][1], int(a[k])) for k in range(len(funcs)) if a[k] % 8]


def stray_space(H, S, L, rest):
    """all masks e over rest wires whose stray is absorbable (a GF(2) subspace, closed under xor)."""
    Lb = (S >> L) & 1
    basis = []
    good = [0]
    # the set is a subspace: grow it by trying every wire combination of weight <= 3 not already inside
    cand = []
    for r in (1, 2, 3):
        for comb in itertools.combinations(rest, r):
            cand.append(sum(1 << w for w in comb))
    gs = set(good)
    for e in cand:
        if e in gs:
            continue
        eb = np.zeros(len(S), dtype=np.int64)
        for w in rest:
            if (e >> w) & 1:
                eb ^= (S >> w) & 1
        if H[1].solve((4 * Lb * eb) % 8) is not None:
            new = [g ^ e for g in good]
            good = good + new
            gs = set(good)
    return good


# ------------------------------------------------------------------ open parity walks
_pc = int.bit_count


def _near(a, ends):
    best = min(ends, key=lambda e: (_pc(a ^ e), e))
    return _pc(a ^ best), best


def hk_open(masks, ends, starts=(0,)):
    """exact min path (nearest of starts) -> all masks -> (nearest of ends), numpy Held-Karp;
    returns (cost, order, end, start)."""
    masks = list(masks)
    k = len(masks)
    if k == 0:
        return 0, [], 0, 0
    d = np.array([[_pc(a ^ b) for b in masks] for a in masks], dtype=np.int64)
    sv = [_near(a, starts) for a in masks]
    d0 = np.array([c for c, _ in sv], dtype=np.int64)
    dEv = []
    for a in masks:
        best = min(ends, key=lambda e: (_pc(a ^ e), e))
        dEv.append((_pc(a ^ best), best))
    N = 1 << k
    INF = 10 ** 6
    dp = np.full((N, k), INF, dtype=np.int64)
    par = np.full((N, k), -1, dtype=np.int64)
    for i in range(k):
        dp[1 << i, i] = d0[i]
    pcs = np.array([_pc(x) for x in range(N)])
    for s in range(1, k):
        M = np.nonzero(pcs == s)[0]
        cur = dp[M]  # |M| x k
        tot = cur[:, :, None] + d[None, :, :]  # |M| x i x j
        arg = np.argmin(tot, axis=1)
        val = np.take_along_axis(tot, arg[:, None, :], axis=1)[:, 0, :]
        for j in range(k):
            sel = ((M >> j) & 1) == 0
            if not sel.any():
                continue
            tgt = M[sel] | (1 << j)
            v = val[sel, j]
            better = v < dp[tgt, j]
            dp[tgt[better], j] = v[better]
            par[tgt[better], j] = arg[sel, j][better]
    full = N - 1
    tails = [dp[full, j] + dEv[j][0] for j in range(k)]
    j = int(np.argmin(tails))
    cost = int(tails[j])
    end = dEv[j][1]
    order = []
    sm = full
    while j >= 0:
        order.append(j)
        pj = int(par[sm, j])
        sm ^= 1 << j
        j = pj
    ordm = [masks[i] for i in reversed(order)]
    return cost, ordm, end, _near(ordm[0], starts)[1]


def greedy_open(masks, ends, seed=0, starts=(0,)):
    masks = list(masks)
    if not masks:
        return 0, [], 0, 0

    def dE(a):
        return min((_pc(a ^ e), e) for e in ends)

    def dS(a):
        return min((_pc(a ^ e), e) for e in starts)

    def cost(seq):
        c = dS(seq[0])[0]
        for x, y in zip(seq, seq[1:]):
            c += _pc(x ^ y)
        return c + dE(seq[-1])[0]
    best = None
    rng = np.random.RandomState(seed)
    s0list = [None] + [int(i) for i in rng.permutation(len(masks))[:3]]
    for s0 in s0list:
        rem = list(masks)
        cur = 0
        seq = []
        if s0 is not None:
            seq.append(rem.pop(s0))
            cur = seq[-1]
        while rem:
            j = min(range(len(rem)), key=lambda i: (_pc(rem[i] ^ cur), rem[i]))
            seq.append(rem.pop(j))
            cur = seq[-1]
        c = cost(seq)
        improved = True
        while improved:
            improved = False
            n = len(seq)
            for i in range(n):
                for j in range(i + 1, n + 1):
                    t = seq[:i] + seq[i:j][::-1] + seq[j:]
                    ct = cost(t)
                    if ct < c:
                        seq, c, improved = t, ct, True
                        break
                if improved:
                    break
        if best is None or c < best[0]:
            best = (c, seq)
    return best[0], best[1], dE(best[1][-1])[1], dS(best[1][0])[1]


def open_walk(masks, ends, starts=(0,)):
    """starts == (0,): the constant term is applied at the start (mask 0 not a node); otherwise mask 0 is a
    node of the walk like every other term."""
    if tuple(starts) == (0,):
        nz = [m for m in masks if m]
    else:
        nz = list(masks)
    if len(nz) <= 15:
        return hk_open(nz, ends, starts)
    return greedy_open(nz, ends, starts=starts)


def walk_ops_open(L, terms, scale, order, end, start=0):
    """parity walk over the support in the given order from mask start, ending at mask end."""
    cmap = {m: c for m, c in terms}
    ops = []
    if 0 in cmap and 0 not in order:
        assert start == 0
        ops.append(('rz', 2 * scale * cmap[0], L))
    cur = start
    for m in list(order) + [None]:
        tgt = end if m is None else m
        d = tgt ^ cur
        w = 0
        while d:
            if d & 1:
                ops.append(('cx', w, L))
            d >>= 1
            w += 1
        cur = tgt
        if m is not None:
            ops.append(('rz', 2 * scale * cmap[m], L))
    return ops


def r_ops_open(L, terms, imag, theta, order, end, start=0):
    pre = [('sdg', L), ('h', L)] if imag else [('h', L)]
    return pre + walk_ops_open(L, terms, theta, order, end, start) + [inv(o) for o in reversed(pre)]


# ------------------------------------------------------------------ Walsh support search scored by the open walk
def walsh_open(fixed, rest, ends, effort=1, iters=3, seed=0, near=None):
    """near: if set, a replacement of support mask j only tries masks within Hamming distance near of j."""
    if all(abs(v) < 1e-12 for v in fixed.values()):
        return 0, [], [], 0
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

    memo = {}

    def score(sel):
        key = tuple(sel)
        if key not in memo:
            ms = [tomask[m] for m in sel if tomask[m]]
            c, seq = greedy_walk(ms) if ms else (0, [])
            if seq:
                c = c + min(_pc(seq[-1] ^ e) for e in ends) - _pc(seq[-1]) + \
                    min(_pc(seq[0] ^ e) for e in ends) - _pc(seq[0])
            memo[key] = (c, len(sel))
        return memo[key]

    cands = []
    nearby = [x for x in range(1, M) if near is not None and _pc(x) <= near]
    rng = np.random.RandomState(seed)
    for sel0 in sols:
        sel = sorted(set(sel0))
        if not feas(sel):
            continue
        cur = score(sel)
        for it in range(iters):
            improved = False
            for j in list(sel):
                tr = [x for x in sel if x != j]
                if feas(tr):
                    sc = score(tr)
                    if sc <= cur:
                        sel, cur, improved = tr, sc, True
            order = list(sel)
            rng.shuffle(order)
            for j in order:
                if j not in sel:
                    continue
                for m in (range(M) if near is None else [j ^ x for x in nearby]):
                    if m in sel:
                        continue
                    tr = sorted([x for x in sel if x != j] + [m])
                    sc = score(tr)
                    if sc < cur and feas(tr):
                        sel, cur, improved = tr, sc, True
                        break
            if not improved:
                break
        cands.append((cur, tuple(sel)))
    cands = sorted(set(cands))[:4]
    best = None
    for _, sel in cands:
        c, res = _fit(cols, vals, list(sel))
        terms = [(tomask[m], float(cc)) for m, cc in zip(sel, c) if abs(cc) > 1e-12]
        cost, order, end, st0 = open_walk([m for m, _ in terms], ends, ends)
        if best is None or (cost, len(terms)) < best[0]:
            best = ((cost, len(terms)), terms, order, end, st0)
    return best[0][0], best[1], best[2], best[3], best[4]


def fit_support(fixed, rest, masks):
    """least-squares coefficients of a given support (masks over wires); None if not exact."""
    keys = list(fixed)
    if not keys:
        return []
    A = np.zeros((len(keys), len(masks)))
    for i, k in enumerate(keys):
        y = 0
        for b, w in zip(k, rest):
            if b:
                y |= 1 << w
        for j, m in enumerate(masks):
            A[i, j] = 1.0 - 2.0 * (_pc(y & m) & 1)
    vals = np.array([fixed[k] for k in keys])
    c, *_ = np.linalg.lstsq(A, vals, rcond=None)
    if np.max(np.abs(A @ c - vals)) > 1e-10:
        return None
    return [(m, float(cc)) for m, cc in zip(masks, c) if abs(cc) > 1e-12]


# ------------------------------------------------------------------ exactness check at emission time
def exact_ok(ctx, all_ops_fn, nanc, st):
    h = np.asarray(ctx.h)
    ev, U = np.linalg.eigh(h)
    for th in (0.37, -1.3):
        V = (U * np.exp(-1j * th * ev)) @ U.conj().T
        ops = all_ops_fn(th)
        idx, col, amp, m = run(start(st), ops)
        pos = {s: i for i, s in enumerate(st)}
        A = np.zeros((len(st), len(st)), complex)
        for i, c, a in zip(idx, col, amp):
            i = int(i)
            if i not in pos:
                if abs(a) > 1e-11:
                    return False
                continue
            A[pos[i], int(c)] += a
        ph = np.vdot(V.ravel(), A.ravel())
        if abs(ph) < 1e-9:
            return False
        ph /= abs(ph)
        if np.max(np.abs(A - ph * V)) > 1e-9:
            return False
    return True


# Search-order hints: per case, the frame option, the symmetric phase set, the Walsh support and the walk start /
# end found by the offline search.  Each is re-derived from ctx and verified exactly at build time; otherwise the
# general search runs.
HINTS4 = {
    '2x2-hop0': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [4, 12, 22, 28, 30, 36, 44, 54, 62], 'start': 2, 'end': 0}],
    '2x2-hop1': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [0, 4, 9, 12, 13, 16, 20, 25, 29], 'start': 1, 'end': 0}],
    '2x2-hop2': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (4,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 5, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [1, 9, 17, 19, 27, 33, 41, 51, 59], 'start': 8, 'end': 0}],
    '2x2-hop3': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [0, 2, 8, 9, 11, 16, 18, 25, 27], 'start': 2, 'end': 0}],
    '2x3-hop0': [{'opt': {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, 'aph': [], 'sup': [4, 14, 38, 44, 46, 68, 70, 78, 102, 108, 110], 'start': 10, 'end': 0}],
    '2x3-hop1': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [0, 4, 9, 12, 13, 16, 20, 25, 29], 'start': 1, 'end': 0}],
    '2x3-hop2': [{'opt': {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, 'aph': [], 'sup': [9, 11, 27, 73, 89, 91, 139, 153, 155, 201, 217], 'start': 18, 'end': 0}],
    '2x3-hop3': [{'opt': {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, 'aph': [], 'sup': [26, 59, 90, 122, 123, 155, 186, 187, 218, 219, 250], 'start': 33, 'end': 0}],
    '2x3-hop4': [{'opt': {'fl': (('none',), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1, 'p4': 1}, 'aph': [(69, 3, 3), (38, 3, 5), (37, 3, 3), (36, 3, 3)], 'sup': [0, 1, 2, 3, 32, 33, 34, 35, 64, 65, 66, 67, 96, 97, 98, 99], 'start': 1, 'end': 0}],
    '2x3-hop5': [{'opt': {'fl': (('none',),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1, 'p4': 1}, 'aph': [(34, 3, 3), (4, 3, 5), (3, 3, 5), (2, 3, 1)], 'sup': [2, 19, 34, 35, 51, 66, 67, 82, 99, 114, 115], 'start': 17, 'end': 0}],
    '2x3-hop6': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [0, 2, 8, 9, 11, 16, 18, 25, 27], 'start': 2, 'end': 0}],
    '2x4-hop0': [{'opt': {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('y', 3), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1}, 'aph': [], 'sup': [4, 14, 38, 44, 46, 68, 70, 78, 102, 108, 110], 'start': 10, 'end': 0}],
    '2x4-hop1': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [0, 4, 9, 12, 13, 16, 20, 25, 29], 'start': 1, 'end': 0}],
    '2x4-hop2': [{'opt': {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 1), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, 'aph': [], 'sup': [9, 11, 27, 73, 89, 91, 139, 153, 155, 201, 217], 'start': 18, 'end': 0}],
    '2x4-hop3': [{'opt': {'fl': (('anc',), ('anc',)), 'flips': (0, 0), 'rres': (None, None), 'ryp': (0, 0), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (7, 0), 'nL': 0, 'nM': 0, 't': 8, 'sw': 0, 'kc': 1}, 'aph': [], 'sup': [26, 27, 58, 59, 154, 155, 186, 187, 282, 283, 314, 315, 410, 411, 442, 443], 'start': 1, 'end': 0}],
    '2x4-hop4': [{'opt': {'fl': (('none',), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1, 'p4': 1}, 'aph': [(69, 3, 3), (38, 3, 5), (37, 3, 3), (36, 3, 3)], 'sup': [0, 1, 2, 3, 32, 33, 34, 35, 64, 65, 66, 67, 96, 97, 98, 99], 'start': 1, 'end': 0}],
    '2x4-hop5': [{'opt': {'fl': (('none',), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (7,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (7, 0), 'nL': 0, 'nM': 0, 't': 8, 'sw': 0, 'kc': 1, 'p4': 1}, 'aph': [(70, 3, 3), (39, 3, 5), (38, 3, 5), (37, 3, 1)], 'sup': [18, 19, 50, 51, 146, 147, 178, 179, 274, 275, 306, 307, 402, 403, 434, 435], 'start': 1, 'end': 0}],
    '2x4-hop6': [{'opt': {'fl': (('anc',),), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (6,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (6, 0), 'nL': 0, 'nM': 0, 't': 7, 'sw': 0, 'kc': 1}, 'aph': [], 'sup': [26, 59, 90, 122, 123, 155, 186, 187, 218, 219, 250], 'start': 33, 'end': 0}],
    '2x4-hop7': [{'opt': {'fl': (('none',), ('anc',)), 'flips': (0,), 'rres': (None,), 'ryp': (0,), 'oq': 1, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1, 'p4': 1}, 'aph': [(69, 3, 3), (38, 3, 5), (37, 3, 3), (36, 3, 3)], 'sup': [0, 1, 2, 3, 32, 33, 34, 35, 64, 65, 66, 67, 96, 97, 98, 99], 'start': 1, 'end': 0}],
    '2x4-hop8': [{'opt': {'fl': (('none',),), 'flips': (), 'rres': (), 'ryp': (), 'oq': 1, 'zs': (5,), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': (5, 0), 'nL': 0, 'nM': 0, 't': 6, 'sw': 0, 'kc': 1, 'p4': 1}, 'aph': [(34, 3, 3), (4, 3, 5), (3, 3, 5), (2, 3, 1)], 'sup': [2, 19, 34, 35, 51, 66, 67, 82, 99, 114, 115], 'start': 17, 'end': 0}],
    '2x4-hop9': [{'opt': {'fl': (), 'flips': (), 'rres': (), 'ryp': (), 'oq': 0, 'zs': (), 'pf': 1, 'mt': ('x', 0), 'vo': 0, 'cz': None, 'nL': 0, 'nM': 0, 't': 4, 'sw': 0, 'kc': 0}, 'aph': [], 'sup': [0, 2, 8, 9, 11, 16, 18, 25, 27], 'start': 2, 'end': 0}],
}

# ------------------------------------------------------------------ plan and build
def frame_eval(ctx, opt, st, hz, effort=1, iters=3, maxdim=7, near=None):
    """all (cost, data) candidates of one frame option over its free sign options (open walks)."""
    L = ctx.roles['link']
    ops, nanc = gen_ops(ctx, opt)
    ntot = ctx.n_data + nanc
    if pivot_fixed(run(start(st), ops), L, ntot, hz, len(st)) is None:
        return []
    S = boundary_set(ctx, ops, nanc, st)
    funcs = wire_functions(S, ops, ntot)
    H = stray_solver(S, L, funcs)
    rest = [q for q in range(ntot) if q != L]
    ends = stray_space(H, S, L, rest)
    sgs = sign_options(ctx, ops, nanc, st, hz, funcs, maxdim=maxdim)
    out = []
    fcx = 2 * cx_cost(ops)
    for aph in sgs:
        ops2 = frame_with_phases(ops, aph)
        pf = pivot_fixed(run(start(st), ops2), L, ntot, hz, len(st))
        if pf is None:
            continue
        fixed, rest_, imag = pf
        wc, terms, order, end, st0 = walsh_open(fixed, rest_, ends, effort, iters, near=near)
        out.append(((fcx + wc, len(terms), nanc, sum(k % 2 for _, _, k in aph)),
                    dict(ops=ops, nanc=nanc, aph=aph, terms=terms, order=order, end=end, start=st0, imag=imag,
                         S=S, funcs=funcs, H=H, opt=opt)))
    out.sort(key=lambda r: r[0])
    return out


def assemble(ctx, d, theta):
    L = ctx.roles['link']
    bph = stray_phases(d['H'], d['S'], L, d['funcs'], d['end'])
    s0 = d.get('start', 0)
    cph = stray_phases(d['H'], d['S'], L, d['funcs'], s0) if s0 else []
    if bph is None or cph is None:
        return None
    w = frame_with_phases(d['ops'], merge_phases(list(d['aph']) + list(cph)))
    wi = frame_inverse(d['ops'], d['aph'], bph)
    return w + r_ops_open(L, d['terms'], d['imag'], theta, d['order'], d['end'], s0) + wi


def checked(ctx, d, st):
    try:
        if assemble(ctx, d, 0.37) is None:
            return False
        return exact_ok(ctx, lambda th: assemble(ctx, d, th), d['nanc'], st)
    except (KeyError, IndexError, ValueError, TypeError, AssertionError):
        return False


def verify_hint(ctx, hint, st, hz):
    """re-derive a hinted frame from ctx, re-fit its Walsh support, re-solve the stray phases, check exactly."""
    L = ctx.roles['link']
    try:
        ops, nanc = gen_ops(ctx, hint['opt'])
        ntot = ctx.n_data + nanc
        ops2 = frame_with_phases(ops, hint['aph'])
        pf = pivot_fixed(run(start(st), ops2), L, ntot, hz, len(st))
        if pf is None:
            return None
        fixed, rest, imag = pf
        terms = fit_support(fixed, rest, hint['sup'])
        if terms is None:
            return None
        S = boundary_set(ctx, ops, nanc, st)
        funcs = wire_functions(S, ops, ntot)
        H = stray_solver(S, L, funcs)
        _, order, end, st0 = open_walk([m for m, _ in terms], [hint['end']], [hint.get('start', 0)])
        d = dict(ops=ops, nanc=nanc, aph=hint['aph'], terms=terms, order=order, end=end, start=st0, imag=imag,
                 S=S, funcs=funcs, H=H)
    except (KeyError, IndexError, ValueError, TypeError, AssertionError):
        return None
    return d if checked(ctx, d, st) else None


def p4_variants(ctx, opt):
    """frames where an intertwiner-free 3-valent end drops its flag and the L-parity path visits all four
    parities of (L, o1, o2) (the recoupling sign then becomes T phases found by sign_options)."""
    L, vx, vy, xo, yo, btw = analyse(ctx)
    vecs = intertwiner_vecs(ctx)
    ends = [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]
    out = []
    for i, (v, oth) in enumerate(ends):
        if vecs[v] is not None and abs(vecs[v][1]) > 1e-12:
            continue
        if len(oth) != 2:
            continue
        side = 'x' if v == vx else 'y'
        for mt in oth:
            o = dict(opt)
            fl = list(o['fl'])
            fl[i] = ('none',)
            o['fl'] = tuple(fl)
            o['p4'] = 1
            o['pf'] = 1
            o['mt'] = (side, mt)
            out.append(o)
    return out


def _fallback_order(ctx):
    """general search order: the structural options (flag, flips, Ry placement) vary slowest, the cheap frame
    choices (parity order, M wire, CZ, phases, CH tail) fastest, so valid frames appear within a few hundred."""
    dims = space(ctx)
    pref = dict(nL=[0, 1], nM=[0, 1], kc=[1, 0], sw=[0, 1], pf=[1, 0], oq=[1, 2, 0])
    # Margolus target: the y-end vertex wire first (the pivot pair sits on (L, M) with the y vertex moving)
    dims['t'] = sorted(dims['t'], key=lambda q: 0 if q == ctx.roles['y']['vertex'] else 1)
    for k, v in pref.items():
        dims[k] = v
    dims['rres'] = [tuple([None] * len(dims['rres'][0]))]
    dims['cz'] = [c for c in dims['cz'] if c is not None] + [None]
    keys = ['fl', 'flips', 'rres', 'ryp', 'pf', 'nL', 'nM', 'sw', 'vo', 't', 'oq', 'mt', 'cz', 'zs', 'kc']
    for combo in itertools.product(*[dims[k] for k in keys]):
        yield dict(zip(keys, combo))


FALLBACK_TRIES = 300
FALLBACK_TRIES_BIG = 100
FALLBACK_KEEP = 3
FALLBACK_ITERS = 1
FALLBACK_MD = 4
FALLBACK_MD_P4 = 5
FALLBACK_NEAR = 1


def general(ctx, st, hz, seeds):
    """general search: hinted frame options (if any) and the frame space in a fixed order, cheap closed-walk
    ranking, then free signs + open walk on the best few, each verified exactly."""
    L = ctx.roles['link']
    pool = []
    seen = set()

    def consider(opt):
        k = repr(sorted(opt.items()))
        if k in seen:
            return
        seen.add(k)
        try:
            ops, nanc = gen_ops(ctx, opt)
        except (KeyError, IndexError, ValueError, TypeError):
            return
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        if pf is None:
            return
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, 0)
        pool.append(((2 * cx_cost(ops) + wc, len(terms), nanc), opt))

    for o in seeds:
        consider(o)
        for o2 in p4_variants(ctx, o):
            consider(o2)
    tries = 0
    for opt in _fallback_order(ctx):
        tries += 1
        if tries > (FALLBACK_TRIES if len(st) <= 160 else FALLBACK_TRIES_BIG) and pool:
            break
        consider(opt)
        for o2 in p4_variants(ctx, opt):
            consider(o2)
    pool.sort(key=lambda r: r[0])
    # free signs + open walks on the best few (p4 frames are ranked by frame cost: their closed fit is dense)
    p4s = sorted([r for r in pool if r[1].get('p4')], key=lambda r: r[0])[:1]
    short = pool[:FALLBACK_KEEP] + [r for r in p4s if r not in pool[:FALLBACK_KEEP]]
    cands = []
    for sc, opt in short:
        md = FALLBACK_MD_P4 if opt.get('p4') else FALLBACK_MD
        for r in frame_eval(ctx, opt, st, hz, effort=0, iters=FALLBACK_ITERS, maxdim=md, near=FALLBACK_NEAR)[:3]:
            cands.append(r)
    cands.sort(key=lambda r: r[0])
    for sc, d in cands:
        if checked(ctx, d, st):
            return d
    # last resort: closed walk, no free phases (the round-2 construction)
    for sc, opt in pool:
        ops, nanc = gen_ops(ctx, opt)
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, 0)
        S = boundary_set(ctx, ops, nanc, st)
        funcs = wire_functions(S, ops, ctx.n_data + nanc)
        nz = [m for m, _ in terms if m]
        _, order = hk_walk(nz) if len(nz) <= 11 else greedy_walk(nz)
        d = dict(ops=ops, nanc=nanc, aph=[], terms=terms, order=order, end=0, imag=imag, S=S, funcs=funcs,
                 H=stray_solver(S, L, funcs))
        if checked(ctx, d, st):
            return d
    raise AssertionError("no valid frame")


_CACHE = {}
USE_HINTS = True


def plan(ctx):
    key = ctx.case
    if key in _CACHE:
        return _CACHE[key]
    st = [int(s) for s in ctx.states]
    hz = hnz(np.asarray(ctx.h))
    d = None
    hints = HINTS4.get(key, []) if USE_HINTS else []
    for hint in hints:
        d = verify_hint(ctx, hint, st, hz)
        if d is not None:
            break
    if d is None:
        d = general(ctx, st, hz, [h['opt'] for h in hints])
    _CACHE[key] = d
    return d


# ------------------------------------------------------------------ emission-time rewrites (exact, CX-neutral)
_DK = {'z': 4, 's': 2, 'sdg': 6, 't': 1, 'tdg': 7}
_KG = {0: [], 1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}


def _wires(o):
    if o[0] == 'ph':
        return o[1:2]
    return o[2:] if o[0] in ('rz', 'p') else o[1:]


def merge_diag(ops):
    """runs of Clifford+T diagonal gates on one wire (nothing else on that wire in between) -> ('ph', q, k)."""
    out = []
    open_ = {}
    for o in ops:
        if o[0] in _DK or o[0] == 'ph':
            q = o[1]
            k = _DK[o[0]] if o[0] != 'ph' else o[2]
            j = open_.get(q)
            if j is not None:
                out[j] = ('ph', q, (out[j][2] + k) % 8)
            else:
                open_[q] = len(out)
                out.append(('ph', q, k % 8))
            continue
        for q in _wires(o):
            open_.pop(q, None)
        out.append(o)
    return [o for o in out if not (o[0] == 'ph' and o[2] == 0)]


def cancel_h(ops):
    """cancel H.H and X.X on a wire with nothing on that wire in between; repeat with diagonal merging."""
    while True:
        last = {}
        dead = set()
        for i, o in enumerate(ops):
            w = _wires(o)
            if o[0] in ('h', 'x') and len(w) == 1:
                j = last.get(w[0])
                if j is not None and ops[j][0] == o[0]:
                    dead.add(j); dead.add(i); last.pop(w[0]); continue
                last[w[0]] = i
            else:
                for q in w:
                    last.pop(q, None)
        if not dead:
            return ops
        ops = merge_diag([o for i, o in enumerate(ops) if i not in dead])


def _ry4tok(seg, t, first=False, last=False):
    """token run [ph(6), h, ph(+-1), h, ph(2)] on t (first/last ph may carry extra phase) -> (sign, extra)"""
    if len(seg) != 5 or any(len(o) < 2 or o[1] != t for o in seg):
        return None
    if seg[1][0] != 'h' or seg[3][0] != 'h' or seg[0][0] != 'ph' or seg[2][0] != 'ph' or seg[4][0] != 'ph':
        return None
    if seg[2][2] not in (1, 7):
        return None
    e0 = (seg[0][2] - 6) % 8
    e4 = (seg[4][2] - 2) % 8
    if (e0 and not first) or (e4 and not last):
        return None
    return (1 if seg[2][2] == 1 else -1), e0, e4


def yframe(ops):
    """Margolus cores Ry(+)CX(b)Ry(+)CX(a)Ry(-)CX(b)Ry(-) on a target t (as the run of tokens touching t; other
    wires may interleave) -> (HSH) T CX T CX Tdg CX Tdg (HSdgH): Ry(a) = C Rz(a) C^dag with C = HSH commuting
    with a CX on its target (Y-frame chains, r03-F4).  Only one-qubit gates on t change."""
    ops = list(ops)
    touch = {}
    for i, o in enumerate(ops):
        for q in _wires(o):
            touch.setdefault(q, []).append(i)
    repl = {}
    dead = set()
    for t, idx in touch.items():
        k = 0
        while k + 23 <= len(idx):
            js = idx[k:k + 23]
            seg = [ops[j] for j in js]
            r1 = _ry4tok(seg[0:5], t, first=True)
            r2 = _ry4tok(seg[6:11], t)
            r3 = _ry4tok(seg[12:17], t)
            r4 = _ry4tok(seg[18:23], t, last=True)
            c1, c2, c3 = seg[5], seg[11], seg[17]
            if r1 and r2 and r3 and r4 and (r1[0], r2[0], r3[0], r4[0]) == (1, 1, -1, -1) \
                    and all(c[0] == 'cx' and c[2] == t for c in (c1, c2, c3)) and c1 == c3 \
                    and not any(j in dead or j in repl for j in js):
                g = [js[0], js[6], js[12], js[18]]
                repl[js[0]] = [('ph', t, r1[1]), ('h', t), ('ph', t, 2), ('h', t), ('ph', t, 1)]
                repl[js[6]] = [('ph', t, 1)]
                repl[js[12]] = [('ph', t, 7)]
                repl[js[18]] = [('ph', t, 7), ('h', t), ('ph', t, 6), ('h', t), ('ph', t, r4[2])]
                for j in js:
                    if j not in g and ops[j][0] != 'cx':
                        dead.add(j)
                k += 23
                continue
            k += 1
    out = []
    for i, o in enumerate(ops):
        if i in dead:
            continue
        out += repl.get(i, [o])
    return [o for o in out if not (o[0] == 'ph' and o[2] == 0)]


_DIAG1 = ('rz', 'ph')


def _mods(o, q):
    """does op o change the computational value of wire q (or fail to commute with a Z-control on q)?"""
    w = _wires(o)
    if q not in w:
        return False
    if o[0] in _DIAG1:
        return False
    if o[0] == 'cx':
        return o[2] == q
    if o[0] == 'cz':
        return False
    return True


def _segments(ops):
    """closed 4-CX sub-walks on a target v: cx(c1,v) D cx(c2,v) D cx(c1,v) D cx(c2,v), D diagonal on v, the
    controls unchanged in between; returns [(v, [p1..p4], [X1, X2, X3] index lists, c1, c2)]."""
    touch = {}
    for i, o in enumerate(ops):
        for q in _wires(o):
            touch.setdefault(q, []).append(i)
    segs = []
    used = set()
    for v, idx in touch.items():
        cxi = [k for k, j in enumerate(idx) if ops[j][0] == 'cx' and ops[j][2] == v]
        for a in range(len(cxi) - 3):
            ks = cxi[a:a + 4]
            ps = [idx[k] for k in ks]
            if any(p in used for p in ps):
                continue
            c = [ops[p][1] for p in ps]
            if not (c[0] == c[2] and c[1] == c[3] and c[0] != c[1]):
                continue
            X = []
            ok = True
            for u in range(3):
                grp = [idx[k] for k in range(ks[u] + 1, ks[u + 1])]
                if any(ops[j][0] not in _DIAG1 for j in grp):
                    ok = False
                X.append(grp)
            if not ok:
                continue
            for j in range(ps[0] + 1, ps[3]):
                if _mods(ops[j], c[0]) or _mods(ops[j], c[1]):
                    ok = False
                    break
            if not ok:
                continue
            segs.append((v, ps, X, c[0], c[1]))
            used.update(ps)
    return segs


def _apply_swaps(ops, segs, mask):
    at = {}
    skip = set()
    for b, (v, ps, X, c1, c2) in enumerate(segs):
        if not (mask >> b) & 1:
            continue
        at[ps[0]] = [('cx', c2, v)] + [ops[j] for j in X[2]]
        at[ps[1]] = [('cx', c1, v)] + [ops[j] for j in X[1]]
        at[ps[2]] = [('cx', c2, v)] + [ops[j] for j in X[0]]
        at[ps[3]] = [('cx', c1, v)]
        for g in X:
            skip.update(g)
    out = []
    for i, o in enumerate(ops):
        if i in skip:
            continue
        out += at.get(i, [o])
    return out


def _depth(ops):
    t = {}
    for o in ops:
        w = _wires(o)
        d = max(t.get(q, 0) for q in w) + 1
        for q in w:
            t[q] = d
    return max(t.values()) if t else 0


def reorder_mux(ops):
    """choose, per closed 4-CX sub-walk, the Gray order (c1 first or c2 first) that minimises the scheduled depth."""
    segs = _segments(ops)
    if not segs:
        return ops
    nb = len(segs)
    if nb > 10:
        segs = segs[:10]; nb = 10
    best = None
    for mask in range(1 << nb):
        cand = _apply_swaps(ops, segs, mask)
        d = _depth(cand)
        if best is None or d < best[0]:
            best = (d, cand)
    return best[1]


def shift12(ops):
    """a fixed rotation rz(m pi/12) with m even and not a multiple of 3 (the pi/6 class of the Clebsch Givens)
    is rz((m-3) pi/12) . T: same unitary up to a global phase, synthesised in the cheaper odd-m pi/12 class."""
    out = []
    for o in ops:
        if o[0] == 'rz':
            m = float(o[1]) / (np.pi / 12)
            mi = int(round(m))
            if abs(m - mi) < 1e-9 and mi % 2 == 0 and mi % 3 != 0:
                out += [('rz', float(o[1]) - np.pi / 4, o[2]), ('t', o[2])]
                continue
        out.append(o)
    return out


def anc_ends(ops, n_data):
    """a clean ancilla starting with H.S.H acts on |0>: H.Sdg gives the same state; one ending with H.Sdg.H that
    returns it to |0> is then in that state: S.H suffices (one layer less at each end)."""
    touch = {}
    for i, o in enumerate(ops):
        for q in _wires(o):
            touch.setdefault(q, []).append(i)
    rep = {}
    dead = set()
    for q, idx in touch.items():
        if q < n_data or len(idx) < 6:
            continue
        a = [ops[j] for j in idx[:3]]
        if [o[0] for o in a] == ['h', 'ph', 'h'] and a[1][2] == 2:
            rep[idx[0]] = [('h', q)]; rep[idx[1]] = [('ph', q, 6)]; dead.add(idx[2])
        b = [ops[j] for j in idx[-3:]]
        if [o[0] for o in b] == ['h', 'ph', 'h'] and b[1][2] == 6:
            dead.add(idx[-3]); rep[idx[-2]] = [('ph', q, 2)]; rep[idx[-1]] = [('h', q)]
    out = []
    for i, o in enumerate(ops):
        if i in dead:
            continue
        out += rep.get(i, [o])
    return out


def finish(ops, n_data=10 ** 6):
    """emission pipeline: merge diagonal runs, Y-frame Margolus cores, cancel H/X pairs, expand phases."""
    tok = anc_ends(reorder_mux(cancel_h(merge_diag(yframe(merge_diag(shift12(ops)))))), n_data)
    out = []
    for o in tok:
        if o[0] == 'ph':
            out += [(g, o[1]) for g in _KG[o[2] % 8]]
        else:
            out.append(o)
    return out

def emit(b, ops):
    for op in ops:
        n_, a = op[0], op[1:]
        if n_ in ('rz', 'p'):
            getattr(b, n_)(a[0], a[1])
        else:
            getattr(b, n_)(*a)


def build(ctx):
    d = plan(ctx)
    b = ctx.new_builder()
    nanc = d['nanc']
    anc = b.alloc(nanc) if nanc else []
    assert list(anc) == list(range(ctx.n_data, ctx.n_data + nanc)), anc
    emit(b, finish(assemble(ctx, d, ctx.theta), ctx.n_data))
    if nanc:
        b.free(anc)
    return b
