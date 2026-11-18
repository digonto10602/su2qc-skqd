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


def phase_poly(target, terms, scale):
    """exp(-i scale * sum_S c_S Z_target Z_S) with greedy Gray order; terms: list of (frozenset, c)."""
    ops = []
    cur = frozenset()
    rem = list(terms)
    while rem:
        j = min(range(len(rem)), key=lambda i: (len(rem[i][0] ^ cur), sorted(rem[i][0])))
        S, c = rem.pop(j)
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


def solve_R_A(ctx, A, ntot, screen=False):
    """A: images of the code states under the frame.  Return (terms, imag) or None."""
    L = ctx.roles['link']
    h = np.asarray(ctx.h)
    N = 2 ** ntot
    weight = np.sum(np.abs(A) ** 2, axis=1)
    rest = [q for q in range(ntot) if q != L]
    HA = A @ h
    lo_a = np.array([s for s in range(N) if not (s >> L) & 1], dtype=np.int64)
    lo_a = lo_a[(weight[lo_a] > 1e-9) | (weight[lo_a | (1 << L)] > 1e-9)]
    hi_a = lo_a | (1 << L)
    e = np.sum(HA[hi_a] * A[lo_a].conj(), axis=1)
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
    bits = ((lo_a[:, None] >> np.array(rest)[None, :]) & 1)
    fixed = {tuple(int(x) for x in bits[i]): float(qv[i]) for i in range(len(lo_a))}
    ph = 1j if imag else 1.0
    GA = np.zeros_like(A)
    GA[hi_a] += (ph * qv)[:, None] * A[lo_a]
    GA[lo_a] += (np.conj(ph) * qv)[:, None] * A[hi_a]
    if np.max(np.abs(GA - HA)) > 1e-9:
        return None
    if screen:
        return _omp_cost(fixed, rest), bool(imag), fixed, rest
    fkey = (tuple(sorted((k, round(v, 11)) for k, v in fixed.items())), tuple(rest))
    if fkey not in _WALSH:
        _WALSH[fkey] = sparse_walsh(fixed, rest)
    return _WALSH[fkey], bool(imag)


def r_ops(L, terms, imag, theta):
    pre = [('sdg', L), ('h', L)] if imag else [('h', L)]
    return pre + phase_poly(L, terms, theta) + [inv(o) for o in reversed(pre)]


def _start(st, ntot):
    psi = np.zeros((2,) * ntot + (len(st),), complex)
    for j, s in enumerate(st):
        psi[tuple((s >> q) & 1 for q in range(ntot)) + (j,)] = 1
    return psi


def _run(psi, ops, ntot):
    for op in ops:
        psi = apply(psi, op, ntot)
    return psi


def _mat(psi, ntot):
    return np.transpose(psi, list(range(ntot))[::-1] + [ntot]).reshape(2 ** ntot, psi.shape[-1])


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
                        res = solve_R_A(ctx, _mat(psi5, ntot), ntot, screen=True)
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
