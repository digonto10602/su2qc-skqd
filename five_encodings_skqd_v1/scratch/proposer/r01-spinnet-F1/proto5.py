"""SUMMARY: prototype 2 vertex-frame with variant search (scratch)
"""
import itertools
import numpy as np

FAMILY = "F1"
PARENT = None

SELF_INV = {'cx', 'h', 'x', 'z', 'cz', 'ch', 'ccx', 'ccz', 'swap'}
CXC = {'cx': 1, 'cz': 1, 'ch': 1, 'ccx': 6, 'ccz': 6, 'swap': 3}
_CACHE = {}
_WALSH = {}
TOPK = 6

# ---------------------------------------------------------------- gate utils
_H = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
_1Q = {
    'h': _H, 'x': np.array([[0, 1], [1, 0]]), 'z': np.diag([1, -1]),
    's': np.diag([1, 1j]), 'sdg': np.diag([1, -1j]),
    't': np.diag([1, np.exp(1j * np.pi / 4)]), 'tdg': np.diag([1, np.exp(-1j * np.pi / 4)]),
}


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


def apply(psi, op, n):
    """psi has shape (2,)*n + (m,), axis q is qubit q."""
    name = op[0]
    if name in _1Q or name == 'rz':
        q = op[-1]
        if name == 'rz':
            m = np.diag([np.exp(-0.5j * op[1]), np.exp(0.5j * op[1])])
        else:
            m = _1Q[name]
        return np.moveaxis(np.tensordot(m, psi, axes=([1], [q])), 0, q)
    if name in ('cx', 'cz', 'ch'):
        c, t = op[1], op[2]
        m = {'cx': _1Q['x'], 'cz': _1Q['z'], 'ch': _H}[name]
        psi = psi.copy()
        idx = [slice(None)] * (n + 1)
        idx[c] = 1
        sub = psi[tuple(idx)]
        tt = t if t < c else t - 1
        psi[tuple(idx)] = np.moveaxis(np.tensordot(m, sub, axes=([1], [tt])), 0, tt)
        return psi
    raise ValueError(name)


def run_ops(ops, n, cols):
    """images of basis states cols: matrix N x len(cols)."""
    N = 2 ** n
    m = len(cols)
    psi = np.zeros((2,) * n + (m,), complex)
    for j, s in enumerate(cols):
        psi[tuple((s >> q) & 1 for q in range(n)) + (j,)] = 1
    for op in ops:
        psi = apply(psi, op, n)
    return np.transpose(psi, list(range(n))[::-1] + [n]).reshape(N, m)


def emit(b, ops):
    for op in ops:
        n_, a = op[0], op[1:]
        if n_ in ('rz', 'p'):
            getattr(b, n_)(a[0], a[1])
        else:
            getattr(b, n_)(*a)


def cx_cost(ops):
    return sum(CXC.get(o[0], 0) for o in ops)


# ---------------------------------------------------------------- building blocks
def ry4(q, sgn):
    return [('sdg', q), ('h', q), ('t' if sgn > 0 else 'tdg', q), ('h', q), ('s', q)]


def margolus(a, b, t):
    """Toffoli up to a real relative phase (-1 on a=1,b=0,t=1); 3 CX, 4 T."""
    return ry4(t, 1) + [('cx', b, t)] + ry4(t, 1) + [('cx', a, t)] + ry4(t, -1) + [('cx', b, t)] + ry4(t, -1)


def _order(terms):
    """Order the parity terms: greedy nearest neighbour from the empty set, then 2-opt (path from and back to {})."""
    cur = frozenset()
    rem = list(terms)
    seq = []
    while rem:
        j = min(range(len(rem)), key=lambda i: (len(rem[i][0] ^ cur), sorted(rem[i][0])))
        seq.append(rem.pop(j))
        cur = seq[-1][0]
    n = len(seq)
    improved = True
    while improved and n > 2:
        improved = False
        for i in range(n):
            a = seq[i - 1][0] if i > 0 else frozenset()
            for j in range(i + 1, n):
                e = seq[j + 1][0] if j + 1 < n else frozenset()
                bb, c = seq[i][0], seq[j][0]
                if len(a ^ c) + len(bb ^ e) < len(a ^ bb) + len(c ^ e):
                    seq[i:j + 1] = seq[i:j + 1][::-1]
                    improved = True
                    break
            if improved:
                break
    return seq


def phase_poly(target, terms, scale):
    """exp(-i scale * sum_S c_S Z_target Z_S) as a CX parity walk on the target; terms: list of (frozenset, c)."""
    ops = []
    cur = frozenset()
    for S, c in _order(terms):
        for w in sorted(S ^ cur):
            ops.append(('cx', w, target))
        cur = S
        ops.append(('rz', 2 * scale * c, target))
    for w in sorted(cur):
        ops.append(('cx', w, target))
    return ops


def pp_cx(terms):
    return sum(1 for o in phase_poly(-1, terms, 1.0) if o[0] == 'cx')


def mc_ry(target, controls, phi):
    m = len(controls)
    terms = []
    for r in range(m + 1):
        for S in itertools.combinations(controls, r):
            terms.append((frozenset(S), (-1) ** r / 2 ** m))
    pre = [('sdg', target), ('h', target)]
    return pre + phase_poly(target, terms, phi / 2) + [inv(o) for o in reversed(pre)]


# ---------------------------------------------------------------- sparse Walsh fit (OMP)
def _consistent(fixed, V):
    proj = {}
    for k, v in fixed.items():
        kk = tuple(k[i] for i in V)
        if kk in proj and abs(proj[kk] - v) > 1e-9:
            return None
        proj[kk] = v
    return proj


def _fit(cols, vals, sel):
    A = cols[:, sel]
    c, *_ = np.linalg.lstsq(A, vals, rcond=None)
    return c, np.max(np.abs(vals - A @ c)) if len(vals) else 0.0


def _sparse_on(proj, nv, quick=False):
    keys = list(proj)
    vals = np.array([proj[k] for k in keys], float)
    K = np.array(keys, int).reshape(len(keys), nv)
    M = 2 ** nv
    bitsm = np.array([[(m >> j) & 1 for j in range(nv)] for m in range(M)], int).reshape(M, nv)
    cols = 1.0 - 2.0 * ((K @ bitsm.T) & 1)
    weight = bitsm.sum(1)
    cands = []
    # OMP with weight penalty
    for pen in ((0.0,) if quick else (0.0, 0.03)):
        sel = []
        r = vals.copy()
        while np.max(np.abs(r)) > 1e-10 and len(sel) < M:
            score = np.abs(cols.T @ r) / len(keys) - pen * weight
            score[sel] = -np.inf
            sel.append(int(np.argmax(score)))
            c, res = _fit(cols, vals, sel)
            r = vals - cols[:, sel] @ c
        cands.append(sel)
    # IRLS (approximate L1) on all columns
    w = np.ones(M)
    c = None
    for _ in range(0 if quick else 30):
        D = 1.0 / w
        AD = cols * D
        G = AD @ cols.T
        lam = np.linalg.lstsq(G, vals, rcond=None)[0]
        c = D * (cols.T @ lam)
        w = 1.0 / (np.abs(c) + 1e-6)
    if c is not None:
        order = list(np.argsort(-np.abs(c)))
        sel = []
        for j in order:
            sel.append(int(j))
            cc, res = _fit(cols, vals, sel)
            if res < 1e-10:
                break
        cands.append(sel)
    out = []
    for sel in cands:
        # backward pruning, one pass from smallest coefficient
        c, res = _fit(cols, vals, sel)
        if res > 1e-9:
            continue
        for j in sorted(sel, key=lambda j: abs(c[sel.index(j)])):
            trial = [x for x in sel if x != j]
            if not trial:
                continue
            c2, res2 = _fit(cols, vals, trial)
            if res2 < 1e-10:
                sel = trial
        c, res = _fit(cols, vals, sel)
        out.append([(m, float(cc)) for m, cc in zip(sel, c) if abs(cc) > 1e-12])
    return out


def _omp_cost(fixed, rest):
    """Cheap screening estimate of the CX cost of R: OMP only, on the minimal variable set."""
    if all(abs(v) < 1e-12 for v in fixed.values()):
        return 0
    V = list(range(len(rest)))
    for i in list(V):
        trial = [x for x in V if x != i]
        if _consistent(fixed, trial) is not None:
            V = trial
    proj = _consistent(fixed, V)
    sols = _sparse_on(proj, len(V), quick=True)
    return min(pp_cx([(frozenset(rest[V[j]] for j in range(len(V)) if (m >> j) & 1), c) for m, c in sol]) for sol in sols)


def sparse_walsh(fixed, rest):
    """fixed: dict k(tuple over rest)->value. Sparse Walsh expansion exact on fixed keys."""
    nr = len(rest)
    if all(abs(v) < 1e-12 for v in fixed.values()):
        return []
    # greedy minimal variable set
    V = list(range(nr))
    for i in list(V):
        trial = [x for x in V if x != i]
        if _consistent(fixed, trial) is not None:
            V = trial
    sets = [V]
    best = None
    for V in sets:
        proj = _consistent(fixed, V)
        for sol in _sparse_on(proj, len(V)):
            terms = [(frozenset(rest[V[j]] for j in range(len(V)) if (m >> j) & 1), c) for m, c in sol]
            sc = (pp_cx(terms), len(terms))
            if best is None or sc < best[0]:
                best = (sc, terms)
    return best[1]


# ---------------------------------------------------------------- physics frame
def analyse(ctx):
    r = ctx.roles
    L = r['link']; vx = r['x']['vertex']; vy = r['y']['vertex']
    xo = [w for w in r['x']['links'] if w != L]
    yo = [w for w in r['y']['links'] if w != L]
    return L, vx, vy, xo, yo


def ccz_ops(a, b, t):
    """exact CCZ as a phase polynomial (6 CX, 7 T-type rz)."""
    q = np.pi / 4
    ops = [('rz', -q, a), ('rz', -q, b), ('cx', a, b), ('rz', q, b), ('cx', a, b)]
    terms = [(frozenset(), -1 / 8), (frozenset([a]), 1 / 8), (frozenset([b]), 1 / 8), (frozenset([a, b]), -1 / 8)]
    # exp(i pi [abc]) = prod_S exp(i pi (-1)^|S|/8 Z_S); terms with t: Z_t Z_S coefficient -(-1)^{|S|+1}...
    return ops + phase_poly(t, terms, np.pi)


def vertex_list(ctx):
    L, vx, vy, xo, yo = analyse(ctx)
    return [(v, oth) for v, oth in ((vx, xo), (vy, yo)) if len(oth) >= 2]


def intertwiner_vecs(ctx):
    """bright intertwiner vector (a, b) per 3-valent vertex (b == 0: adapted)."""
    L, vx, vy, xo, yo = analyse(ctx)
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h)
    idx = {s: i for i, s in enumerate(st)}
    out = {}
    for v, oth in vertex_list(ctx):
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


def mc_ry_terms(target, controls, phi):
    m = len(controls)
    terms = []
    for r in range(m + 1):
        for S in itertools.combinations(controls, r):
            terms.append((frozenset(S), (-1) ** r / 2 ** m))
    pre = [('sdg', target), ('h', target)]
    return pre + phase_poly(target, terms, phi / 2) + [inv(o) for o in reversed(pre)]


def frame_stages(ctx, opt, flags):
    """Frame W as five op lists: intertwiners(flags, flips), Z fixes, common P/M/V'/Z_bx part, Toffoli, CH tail."""
    L, vx, vy, xo, yo = analyse(ctx)
    vecs = intertwiner_vecs(ctx)
    s1 = []
    for v, oth in vertex_list(ctx):
        vec = vecs[v]
        flip = v in opt['flips']
        ctl = [L, flags[v]] if v in flags else [L] + list(oth)
        if vec is None or abs(vec[1]) < 1e-12:
            if flip:
                s1 += ([('cz', flags[v], L)] if v in flags else ccz_ops(oth[0], oth[1], L))
            continue
        rat = vec[1] / vec[0]
        ang = np.arctan2(rat.real, 1.0)
        s1 += mc_ry_terms(v, ctl, -2 * ang + (2 * np.pi if flip else 0.0))
    s2 = [('z', q) for q in opt['zs']]
    w = yo[0]
    s3 = [('cx', o, L) for o in xo]                    # L := p_x = P
    s3 += [('cx', o, w) for o in xo + yo[1:]]          # w := M
    s3 += [('cx', vx, vy), ('ch', vy, vx)]             # V'
    s3 += [('z', vx), ('cz', L, vx)]                   # Z_bx on the P = 0 side
    s3 += [('x', L), ('x', w)]
    s4 = margolus(w, L, vy) if opt['ms'] else margolus(L, w, vy)   # X_by on P = 0, M = 0
    s4 += [('x', L), ('x', w)]
    s5 = [('ch', vy, vx)] if opt['kc'] else []
    return [s1, s2, s3, s4, s5]


def _hnz(ctx):
    h = np.asarray(ctx.h)
    I, J = np.nonzero(np.abs(h) > 1e-14)
    order = np.argsort(J, kind='stable')
    I, J = I[order], J[order]
    uj, starts = np.unique(J, return_index=True)
    return I, h[I, J], uj, starts


def solve_R_A(ctx, state, ntot, hnz, screen=False):
    """state: sparse images (idx, col, amp) of the code states under the frame.
    Return the R generator (terms, imag) -- or, when screening, (estimate, imag, fixed, rest) -- or None."""
    L = ctx.roles['link']
    idx, col, amp = state
    m = len(ctx.states)
    rest = [q for q in range(ntot) if q != L]
    rows = np.unique(np.concatenate([idx, idx ^ (1 << L)]))
    A = np.zeros((len(rows), m), complex)
    A[np.searchsorted(rows, idx), col] = amp
    I, V, uj, starts = hnz
    HA = np.zeros_like(A)
    HA[:, uj] = np.add.reduceat(A[:, I] * V, starts, axis=1)
    lo_v = rows[((rows >> L) & 1) == 0]
    lo = np.searchsorted(rows, lo_v)
    hi = np.searchsorted(rows, lo_v | (1 << L))
    e = np.sum(HA[hi] * A[lo].conj(), axis=1)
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
    bits = ((lo_v[:, None] >> np.array(rest)[None, :]) & 1)
    fixed = {tuple(int(x) for x in bits[i]): float(qv[i]) for i in range(len(lo_v))}
    if screen:
        return _omp_cost(fixed, rest), bool(imag), fixed, rest
    return sparse_walsh(fixed, rest), bool(imag)


def r_ops(L, terms, imag, theta):
    pre = [('sdg', L), ('h', L)] if imag else [('h', L)]
    return pre + phase_poly(L, terms, theta) + [inv(o) for o in reversed(pre)]


_PH = {'z': -1.0, 's': 1j, 'sdg': -1j, 't': np.exp(0.25j * np.pi), 'tdg': np.exp(-0.25j * np.pi)}


def _start(st, ntot):
    m = len(st)
    return (np.array(st, dtype=np.int64), np.arange(m, dtype=np.int64), np.ones(m, complex), m)


def _merge(idx, col, amp, m):
    key = idx * m + col
    u, inv = np.unique(key, return_inverse=True)
    a = np.bincount(inv, weights=amp.real, minlength=len(u)) + 1j * np.bincount(inv, weights=amp.imag, minlength=len(u))
    keep = np.abs(a) > 1e-14
    u = u[keep]
    return (u // m, u % m, a[keep], m)


def _sp_apply(state, op):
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


def _run(state, ops, ntot):
    for op in ops:
        state = _sp_apply(state, op)
    return state


def plan(ctx):
    """Search the frame variants; score = CX of (flag + frame) twice + CX of R, then #rotations, wires."""
    key = ctx.case
    if key in _CACHE:
        return _CACHE[key]
    n = ctx.n_data
    L, vx, vy, xo, yo = analyse(ctx)
    vlist = vertex_list(ctx)
    vl = [v for v, _ in vlist]
    st = [int(s) for s in ctx.states]
    hnz = _hnz(ctx)
    subsets = [fs for r in range(len(vl) + 1) for fs in itertools.combinations(vl, r)]
    cands = []
    for fset in subsets:
        flags = {v: n + i for i, v in enumerate(fset)}
        ntot = n + len(fset)
        pre = []
        for v, oth in vlist:
            if v in flags:
                pre += margolus(oth[0], oth[1], flags[v])
        psi0 = _run(_start(st, ntot), pre, ntot)
        for fl in subsets:
            base = dict(zs=(), ms=False, kc=False, flips=fl)
            s1 = frame_stages(ctx, base, flags)[0]
            psi1 = _run(psi0, s1, ntot)
            for zs in ((), (vx,), (vy,), (vx, vy)):
                psi2 = _run(psi1, [('z', q) for q in zs], ntot)
                psi3 = _run(psi2, frame_stages(ctx, base, flags)[2], ntot)
                for ms in (False, True):
                    psi4 = _run(psi3, frame_stages(ctx, dict(base, ms=ms), flags)[3], ntot)
                    for kc in (False, True):
                        opt = dict(zs=zs, ms=ms, kc=kc, flips=fl)
                        stg = frame_stages(ctx, opt, flags)
                        fops = [o for s in stg for o in s]
                        psi5 = _run(psi4, stg[4], ntot)
                        fc = 2 * cx_cost(pre) + 2 * cx_cost(fops)
                        res = solve_R_A(ctx, psi5[:3], ntot, hnz, screen=True)
                        if res is None:
                            continue
                        est, imag, fixed, rest = res
                        cands.append((fc + est, fc, ntot, pre, fops, imag, fixed, rest, len(fset)))
    assert cands, "no valid frame variant"
    cands.sort(key=lambda c: (c[0], c[2]))
    best = None
    for est, fc, ntot, pre, fops, imag, fixed, rest, nanc in cands[:TOPK]:
        terms = sparse_walsh(fixed, rest)
        score = (fc + pp_cx(terms), len(terms), ntot)
        if best is None or score < best[0]:
            best = (score, pre, fops, terms, imag, nanc)
    _CACHE[key] = best
    return best


def build(ctx):
    _, pre, fops, terms, imag, nanc = plan(ctx)
    L = ctx.roles['link']
    b = ctx.new_builder()
    anc = b.alloc(nanc) if nanc else []
    assert list(anc) == list(range(ctx.n_data, ctx.n_data + nanc)), anc
    ops = pre + fops + r_ops(L, terms, imag, ctx.theta) + [inv(o) for o in reversed(fops)] + [inv(o) for o in reversed(pre)]
    emit(b, ops)
    if nanc:
        b.free(anc)
    return b
