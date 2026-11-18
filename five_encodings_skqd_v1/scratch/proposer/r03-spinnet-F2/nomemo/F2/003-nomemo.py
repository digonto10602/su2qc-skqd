"""SUMMARY: class-mux frame of 002 (L' = L xor q, M = q_x xor q_y, flags at intertwiner ends, C2Ry(f,L), Bell CX.CH, class-controlled real Margolus, CZ + CH tail, R = H_L . Walsh phase polynomial . H_L) plus three phase freedoms solved as Z/8 linear systems over the classical wire-time values of the frame: an open-ended parity tour whose stray CZ(e,L) is cancelled by S/Z gates in W^dagger, a flag-free path mode at intertwiner-free 3-valent ends (L -> L^o_a -> L^o_b -> L^q with T phases that rephase h by (-1)^(L o_a o_b)), and per-sector sign multipliers of h; per-signature hints verified exactly at emission time, bounded general search as fallback.
DISCOVERY: the parity tour need not close: dropping its last CX leaves CZ(e,L) after the rotation, and on the code states (-1)^(L e) is a Z/8 combination of classical wire-time values of the frame (for e = the parity wire q that builds L' = L xor q: S on L before and after CX(q,L), S on q), so S/Z gates in W^dagger cancel it; at least 1 CX saved on each of the 21 links (24 -> 23 per 2-valent link; on 2x3-hop5 the best end has weight 2, q_x xor M).
DISCOVERY: any per-sector sign s(o) of the generator over the invariant wires is a rephasing exp(i pi L m(o)) that only changes D -> D s; it is free whenever 4 L m lies in the Z/8 span of the frame's classical wire-time values plus sector-constant phases. With the three-CX L path at an intertwiner-free 3-valent end, m = o_a o_b is T-implementable and the flag Margolus is dropped: 2x3-hop5 / 2x4-hop8 40 -> 36, 2x4-hop5 62 -> 59, hop4-type 60 -> 55 (each including the open tour).
DISCOVERY: the Z/8 phase solution must be pruned to few gates: an unpruned placement blocks CX cancellations between frame and tour (2x4-hop5 67 vs 63 CX on the same frame); wider searches (linear m of weight 2, tour ends of weight 3, one extra basis-change CX) gave no gain on 2x3-hop3, 2x3-hop4, 2x4-hop5; the x-link Jordan-Wigner sign over the between wires (+2 to +6 tour CX) is the largest remaining overhead.
"""
import itertools
import math
import numpy as np

FAMILY = "F2"
PARENT = "002"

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
    """apply the 2x2 matrix U to bit w of psi (rows = basis patterns, little-endian), optionally controlled
    by bit ctrl; idx is unused (kept for the call signature)."""
    N = psi.shape[0].bit_length() - 1
    v = psi.reshape((2,) * N + (psi.shape[1],))
    i0 = [slice(None)] * N
    if ctrl is not None:
        i0[N - 1 - ctrl] = 1
    i1 = list(i0)
    i0[N - 1 - w] = 0
    i1[N - 1 - w] = 1
    i0 = tuple(i0)
    i1 = tuple(i1)
    if U[0, 1] == 0 and U[1, 0] == 0:
        if U[0, 0] != 1:
            v[i0] *= U[0, 0]
        if U[1, 1] != 1:
            v[i1] *= U[1, 1]
        return
    a = v[i0].copy()
    b = v[i1]
    if U[0, 0] == 0 and U[1, 1] == 0:
        v[i0] = U[0, 1] * b
        v[i1] = U[1, 0] * a
        return
    v[i0] = U[0, 0] * a + U[0, 1] * b
    v[i1] = U[1, 0] * a + U[1, 1] * b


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

def _wires(op):
    return op[1:3] if op[0] in ('cx', 'cz', 'ch') else op[1:2]


DIAG = {'z', 's', 'sdg', 't', 'tdg', 'rz'}


def _commute(a, b):
    """sufficient commutation test for the gates used here."""
    wa, wb = set(_wires(a)), set(_wires(b))
    if not wa & wb:
        return True
    da = a[0] in DIAG or a[0] == 'cz'
    db = b[0] in DIAG or b[0] == 'cz'
    if da and db:
        return True
    for p, q in ((a, b), (b, a)):
        if p[0] in DIAG and q[0] == 'cx' and p[1] != q[2]:
            return True
        if p[0] == 'x' and q[0] == 'cx' and p[1] == q[2]:
            return True
        if p[0] == 'cz' and q[0] == 'cx' and q[2] not in p[1:3]:
            return True
    if a[0] == 'cx' and b[0] == 'cx' and a[1] != b[2] and b[1] != a[2]:
        return True
    return False


def peephole(ops):
    """cancel pairs of identical self-inverse gates (and s/sdg, t/tdg) separated only by gates they commute
    with."""
    inv_of = {'s': 'sdg', 'sdg': 's', 't': 'tdg', 'tdg': 't'}
    out = []
    for op in ops:
        n_ = op[0]
        j = len(out) - 1
        done = False
        while j >= 0:
            prev = out[j]
            if set(_wires(prev)) & set(_wires(op)):
                if (n_ in ('cx', 'cz', 'ch', 'h', 'x', 'z') and prev == op) or \
                        (n_ in inv_of and prev[0] == inv_of[n_] and prev[1] == op[1]):
                    del out[j]
                    done = True
                    break
                if not _commute(prev, op):
                    break
            j -= 1
        if not done:
            out.append(op)
    return out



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


# ------------------------------------------------------------------ the class frame
def flag_wires(ctx, ends, cfg):
    """flag wire per 3-valent end: none in path mode ('P'), a data wire between the hop ends (tgt), or a
    clean ancilla."""
    n = ctx.n_data
    fw = {}
    na = 0
    for tag, v, o, beta, f in ends:
        if beta == 0.0 and cfg['pol'].get(tag) == 'P':
            fw[tag] = None
        elif beta == 0.0 and cfg['tgt'].get(tag) is not None:
            fw[tag] = cfg['tgt'][tag]
        else:
            fw[tag] = n + na
            na += 1
    return fw, na


def prefix(ctx, cfg):
    """theta-free class preparation: flags (real Margolus of a literal AND, or none in path mode),
    intertwiner C2Ry(f, L), in-place end parities q, L' = L xor q[lm0] (one CX, or in path mode the
    three-CX path L -> L^o_a -> L^o_b -> L^q that visits all four L-parities), M = q_x xor q_y."""
    lm = cfg['lm']
    L, vx, vy, ox, oy = roles(ctx)
    ends = ends_info(ctx)
    fw, nanc = flag_wires(ctx, ends, cfg)
    ops = []
    for tag, v, o, beta, f in ends:
        if fw[tag] is None:
            continue
        pol = cfg['pol'].get(tag, (0, 0)) if beta == 0.0 else (0, 0)
        xs = [('x', o[0])] * pol[0] + [('x', o[1])] * pol[1]
        ops += xs + marg(o[0], o[1], fw[tag]) + xs
    for tag, v, o, beta, f in ends:
        if beta != 0.0:
            ops += c2ry(fw[tag], L, v, -2 * beta)
    q = {'x': ox[0] if len(ox) == 1 else None, 'y': oy[0] if len(oy) == 1 else None}
    pair = {}
    for tag, v, o, beta, f in ends:
        a, b = (o[0], o[1]) if cfg['orient'].get(tag, 0) == 0 else (o[1], o[0])
        ops.append(('cx', a, b))
        q[tag] = b
        pair[tag] = (a, b)
    ls = q[lm[0]]
    mt = q[lm[1]]
    ms = q['x'] if lm[1] == 'y' else q['y']
    if fw.get(lm[0], 0) is None:
        a, b = pair[lm[0]]
        ops += [('cx', a, L), ('cx', b, L), ('cx', a, L)]
    else:
        ops.append(('cx', ls, L))
    ops.append(('cx', ms, mt))
    return ops, nanc, mt


def m_vector(ctx, mspec, st):
    prods, lins = mspec
    ends = {e[0]: e for e in ends_info(ctx)}
    m = np.zeros(len(st), dtype=np.int64)
    sa = np.asarray(st, dtype=np.int64)
    for tag in prods:
        o = ends[tag][2]
        m ^= ((sa >> o[0]) & 1) & ((sa >> o[1]) & 1)
    for w in lins:
        m ^= (sa >> w) & 1
    return m


def frame_eval(ctx, cfg, st, h, light=False, maxw=2, ms=None, sup_labels=None, prune=True):
    """build the frame of cfg (variant cfg['vi']), and for each sign multiplier m in ms (default [cfg['m']])
    solve the rephasing phases, check the pivot form, fit the Walsh support and the open tour; returns the
    cheapest plan dict or None."""
    n = ctx.n_data
    L = ctx.roles['link']
    pre, nanc, mt = prefix(ctx, cfg)
    N = n + nanc
    ext = cfg.get('ext', ())
    W0 = ([('cx', a, b) for pos, a, b in ext if pos == 0] + pre + core_variants(ctx, mt)[cfg['vi']]
          + [('cx', a, b) for pos, a, b in ext if pos == 1])
    psi, funcs, cur = frame_points(st, N, W0)
    if cur[L] is None:
        return None
    keys = list(funcs.values())
    F = np.array(list(funcs), dtype=np.int64).T
    sa = np.asarray(st, dtype=np.int64)
    others = [w for w in range(N) if w != L]
    Lm = np.array(cur[L], dtype=np.int64)
    cls = [i for i, w in enumerate(others) if cur[w] is not None]
    ones = np.ones((len(st), 1), dtype=np.int64)
    ends = None
    best = None
    inv_mask = ~((1 << L) | (1 << ctx.roles['x']['vertex']) | (1 << ctx.roles['y']['vertex']))
    sec = sa & inv_mask
    us = np.unique(sec)
    extra = (sec[:, None] == us[None, :]).astype(np.int64)
    for mspec in (ms if ms is not None else [cfg['m']]):
        m = m_vector(ctx, mspec, st)
        fwd = {}
        if m.any():
            sol = phase_solve(F, extra, 4 * ((sa >> L) & 1) * m, prune)
            if sol is None:
                continue
            fwd = {keys[j]: c for j, c in sol.items()}
            W = insert_phases(W0, fwd)
            V = simulate(st, N, W)
        else:
            W = W0
            V = psi
        r = pivot_D(V, h, L)
        if r is None:
            continue
        typ, D = r
        if ends is None:
            ends = {0: {}}
            combs = [c_ for r_ in range(1, maxw + 1) for c_ in itertools.combinations(cls, r_)]
            tg = []
            for comb in combs:
                par = np.zeros(len(st), dtype=np.int64)
                for i in comb:
                    par ^= np.array(cur[others[i]], dtype=np.int64)
                tg.append(4 * (Lm & par))
            if combs:
                for comb, ok in zip(combs, solvable_many(F, ones, tg)):
                    if ok:
                        ends[sum(1 << i for i in comb)] = None
        Dr = {}
        for k_, val in D.items():
            Dr[sum(((k_ >> w) & 1) << i for i, w in enumerate(others))] = val
        if sup_labels is not None:
            sup_l, inv = sup_labels
            pos = {w: i for i, w in enumerate(others)}
            if any(inv[x] not in pos for s_ in sup_l for x in s_.split('+') if x):
                continue
            sets = [sum(1 << pos[inv[x]] for x in s_.split('+') if x) for s_ in sup_l]
            xs = sorted(Dr)
            bv = np.array([Dr[x] for x in xs])
            M = _parity_cols(xs, sets)
            sol = np.linalg.lstsq(M, bv, rcond=None)[0]
            if np.max(np.abs(M @ sol - bv)) > 1e-10:
                continue
            sup = {S: float(v) for S, v in zip(sets, sol) if abs(v) > 1e-12}
            wc, order, e = open_tour(list(sup), list(ends))
            cands = [((wc, len(sup)), sup, order, e)]
        else:
            cands = sparse_walsh(Dr, N - 1, list(ends), light)
            cands = [c for c in cands if c[0][0] <= cands[0][0][0] + 1][:4]
        for (wc, nt), sup, order, e in cands:
            estr = {}
            if e:
                par = np.zeros(len(st), dtype=np.int64)
                for i in range(len(others)):
                    if e >> i & 1:
                        par ^= np.array(cur[others[i]], dtype=np.int64)
                sol = phase_solve(F, ones, 4 * (Lm & par), prune)
                estr = {keys[j]: c for j, c in sol.items()}
            back = {}
            for k_, c in fwd.items():
                back[k_] = (back.get(k_, 0) - c) % 8
            for k_, c in estr.items():
                back[k_] = (back.get(k_, 0) + c) % 8
            Winv = insert_phases(inverse(W0), {k_: c for k_, c in back.items() if c % 8}, mirror=True)
            plan = dict(W=W, Winv=Winv, typ=typ, sup=sup, order=order, others=others, end=e, nanc=nanc, N=N,
                        cfg=dict(cfg, m=mspec))
            plan['cost'] = plan_cost(ctx, plan)
            if best is None or plan['cost'] < best['cost']:
                best = plan
    return best


def plan_ops(ctx, plan, theta):
    L = ctx.roles['link']
    return peephole(plan['W'] + rotation_ops(L, plan['typ'], plan['sup'], plan['order'], plan['others'],
                                             theta, plan['end']) + plan['Winv'])


def plan_cost(ctx, plan):
    ops = plan_ops(ctx, plan, 0.37)
    nt = sum(1 for o in ops if o[0] in ('t', 'tdg'))
    return (cx_cost(ops), len(plan['sup']), nt, len(ops))


def verify(ctx, plan, st, h, theta=0.37):
    """exact check of the emitted ops on the code columns against exp(-i theta h) (one global phase)."""
    ops = plan_ops(ctx, plan, theta)
    N = plan['N']
    V = simulate(st, N, ops)
    vals, vecs = np.linalg.eigh(h)
    U = (vecs * np.exp(-1j * theta * vals)) @ vecs.conj().T
    tgt = np.zeros_like(V)
    tgt[np.asarray(st), :] = U
    k = np.unravel_index(np.argmax(np.abs(tgt)), tgt.shape)
    if abs(V[k]) < 1e-9:
        return False
    ph = V[k] / tgt[k]
    return np.max(np.abs(V - ph * tgt)) < 1e-9


# signature -> verified hints (lm, orient, pol, tgt, variant, sign multiplier m, Walsh support labels) found
# offline by the same frame_eval; coefficients, phases, tour and end are recomputed from ctx and every entry
# is checked exactly at emission time; a miss falls back to _search.
USE_MEMO = False
MEMO = {
    'y|5|18|2,2|()|': [
        (['x', 'y'], {}, {}, {}, 15, ([], []), ['', 'x0', 'vx', 'x0+vx', 'x0+vy', 'y0+vy', 'x0+y0+vy', 'y0+vx+vy', 'x0+y0+vx+vy']),
        (['x', 'y'], {}, {}, {}, 155, ([], []), ['', 'x0', 'x0+vx', 'y0+vx', 'x0+y0+vx', 'vy', 'x0+vy', 'y0+vx+vy', 'x0+y0+vx+vy']),
    ],
    'x|6|36|2,2|()|b0,x0': [
        (['y', 'x'], {}, {}, {}, 395, ([], ['y0']), ['b0', 'b0+y0', 'b0+vx', 'x0+b0+vx', 'x0+b0+y0+vx', 'b0+vy', 'b0+y0+vy', 'x0+b0+vx+vy', 'x0+b0+y0+vx+vy']),
        (['x', 'y'], {}, {}, {}, 255, ([], []), ['b0+y0', 'x0+b0+y0', 'b0+y0+vx', 'x0+b0+y0+vx', 'b0+vy', 'x0+b0+vy', 'x0+b0+y0+vy', 'b0+vx+vy', 'x0+b0+vx+vy']),
    ],
    'x|6|36|2,2|()|b0,y0': [
        (['x', 'y'], {}, {}, {}, 395, ([], []), ['b0', 'b0+x0', 'b0+vx', 'b0+y0+vx', 'b0+x0+y0+vx', 'b0+vy', 'b0+x0+vy', 'b0+y0+vx+vy', 'b0+x0+y0+vx+vy']),
        (['y', 'x'], {}, {}, {}, 255, ([], []), ['b0', 'b0+y0', 'b0+vx', 'b0+y0+vx', 'b0+vy', 'b0+x0+vy', 'b0+x0+y0+vy', 'b0+x0+vx+vy', 'b0+x0+y0+vx+vy']),
    ],
    "x|7|78|2,3|(('y', -1),)|b0,x0": [
        (['x', 'y'], {'y': 0}, {}, {}, 436, ([], []), ['b0', 'x0+b0', 'x0+b0+y1', 'b0+vx', 'x0+b0+vx', 'b0+y1+vx', 'b0+vy', 'b0+y1+vy', 'x0+b0+y1+vy', 'x0+b0+vx+vy', 'b0+y1+vx+vy']),
        (['x', 'y'], {'y': 1}, {}, {}, 337, ([], []), ['b0', 'x0+b0+y0', 'b0+vx', 'b0+y0+vx', 'x0+b0+y0+vx', 'x0+b0+vy', 'b0+y0+vy', 'x0+b0+y0+vy', 'b0+vx+vy', 'x0+b0+vx+vy', 'b0+y0+vx+vy']),
    ],
    "x|8|156|2,3|(('y', 1),)|b0,b1,y0": [
        (['x', 'y'], {'y': 0}, {}, {}, 337, ([], []), ['b0+b1', 'b0+b1+y1', 'b0+x0+b1+y1', 'b0+b1+vx', 'b0+x0+b1+vx', 'b0+x0+b1+y1+vx', 'b0+x0+b1+vy', 'b0+b1+y1+vy', 'b0+x0+b1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+x0+b1+y1+vx+vy']),
        (['x', 'y'], {'y': 0}, {}, {}, 436, ([], []), ['b0+b1', 'b0+x0+b1', 'b0+b1+y1', 'b0+b1+vx', 'b0+x0+b1+vx', 'b0+x0+b1+y1+vx', 'b0+x0+b1+vy', 'b0+b1+y1+vy', 'b0+x0+b1+y1+vy', 'b0+b1+vx+vy', 'b0+x0+b1+y1+vx+vy']),
    ],
    "x|8|156|3,2|(('x', 1),)|b0,b1,x1": [
        (['x', 'y'], {'x': 0}, {}, {}, 436, ([], []), ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+vx', 'x0+b0+b1+y0+vx', 'x0+b0+x1+b1+y0+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y0+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y0+vx+vy', 'x0+b0+x1+b1+y0+vx+vy']),
        (['y', 'x'], {'x': 1}, {}, {}, 337, ([], []), ['b0+x1+b1', 'x0+b0+x1+b1', 'b0+x1+b1+y0', 'b0+x1+b1+vx', 'b0+x1+b1+y0+vx', 'x0+b0+x1+b1+y0+vx', 'x0+b0+x1+b1+vy', 'b0+x1+b1+y0+vy', 'x0+b0+x1+b1+y0+vy', 'b0+x1+b1+vx+vy', 'x0+b0+x1+b1+y0+vx+vy']),
    ],
    "y|7|85|3,3|(('x', 0), ('y', -1))|": [
        (['x', 'y'], {'x': 1, 'y': 0}, {'x': 'P'}, {}, 99, (['x'], ['x0']), ['', 'x0', 'y1', 'x0+y1', 'vx', 'x0+vx', 'y1+vx', 'x0+y1+vx', 'vy', 'x0+vy', 'y1+vy', 'x0+y1+vy', 'vx+vy', 'x0+vx+vy', 'y1+vx+vy', 'x0+y1+vx+vy']),
        (['x', 'y'], {'x': 1, 'y': 1}, {'x': 'P'}, {}, 198, (['x'], ['x1']), ['', 'x0', 'y0', 'x0+y0', 'vx', 'x0+vx', 'y0+vx', 'x0+y0+vx', 'vy', 'x0+vy', 'y0+vy', 'x0+y0+vy', 'vx+vy', 'x0+vx+vy', 'y0+vx+vy', 'x0+y0+vx+vy']),
    ],
    "x|7|78|3,2|(('x', 0),)|b0,y0": [
        (['x', 'y'], {'x': 0}, {'x': 'P'}, {}, 436, (['x'], []), ['b0', 'b0+y0', 'b0+x1+y0', 'b0+vx', 'b0+x1+vx', 'b0+x1+y0+vx', 'b0+x1+vy', 'b0+y0+vy', 'b0+x1+y0+vy', 'b0+vx+vy', 'b0+x1+vx+vy']),
        (['x', 'y'], {'x': 0}, {'x': 'P'}, {}, 337, (['x'], []), ['b0', 'b0+x1', 'b0+y0', 'b0+x1+vx', 'b0+y0+vx', 'b0+x1+y0+vx', 'b0+y0+vy', 'b0+x1+y0+vy', 'b0+vx+vy', 'b0+x1+vx+vy', 'b0+x1+y0+vx+vy']),
    ],
    "x|9|340|3,3|(('x', 0), ('y', 1))|b0,b1,y0": [
        (['x', 'y'], {'x': 0, 'y': 1}, {'x': 'P'}, {}, 436, (['x'], []), ['b0+b1', 'b0+x1+b1', 'b0+b1+y0', 'b0+x1+b1+y0', 'b0+b1+vx', 'b0+x1+b1+vx', 'b0+b1+y0+vx', 'b0+x1+b1+y0+vx', 'b0+b1+vy', 'b0+x1+b1+vy', 'b0+b1+y0+vy', 'b0+x1+b1+y0+vy', 'b0+b1+vx+vy', 'b0+x1+b1+vx+vy', 'b0+b1+y0+vx+vy', 'b0+x1+b1+y0+vx+vy']),
        (['x', 'y'], {'x': 0, 'y': 0}, {'x': 'P'}, {}, 438, (['x'], []), ['b0+b1', 'b0+x1+b1', 'b0+b1+y1', 'b0+x1+b1+y1', 'b0+b1+vx', 'b0+x1+b1+vx', 'b0+b1+y1+vx', 'b0+x1+b1+y1+vx', 'b0+b1+vy', 'b0+x1+b1+vy', 'b0+b1+y1+vy', 'b0+x1+b1+y1+vy', 'b0+b1+vx+vy', 'b0+x1+b1+vx+vy', 'b0+b1+y1+vx+vy', 'b0+x1+b1+y1+vx+vy']),
    ],
    "x|9|340|3,3|(('x', 1), ('y', -1))|b0,b1,x1": [
        (['x', 'y'], {'x': 0, 'y': 0}, {}, {}, 337, ([], []), ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+y1', 'x0+b0+x1+b1+y1', 'x0+b0+b1+vx', 'x0+b0+x1+b1+vx', 'x0+b0+b1+y1+vx', 'x0+b0+x1+b1+y1+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y1+vy', 'x0+b0+x1+b1+y1+vy', 'x0+b0+b1+vx+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y1+vx+vy', 'x0+b0+x1+b1+y1+vx+vy']),
        (['x', 'y'], {'x': 0, 'y': 1}, {}, {}, 436, ([], []), ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+y0', 'x0+b0+x1+b1+y0', 'x0+b0+b1+vx', 'x0+b0+x1+b1+vx', 'x0+b0+b1+y0+vx', 'x0+b0+x1+b1+y0+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y0+vy', 'x0+b0+x1+b1+y0+vy', 'x0+b0+b1+vx+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y0+vx+vy', 'x0+b0+x1+b1+y0+vx+vy']),
    ],
}


# ------------------------------------------------------------------ memo (verified hints) and fallback search
def _lab(ctx, cfg):
    ends = ends_info(ctx)
    fw, nanc = flag_wires(ctx, ends, cfg)
    lab = label_map(ctx, ends, {t: w for t, w in fw.items() if w is not None})
    return lab


def cfg_from_entry(ctx, entry):
    """memo entry (lm, orient, pol, tgt labels, variant, m = (prod tags, lin labels)) -> cfg in wires."""
    lm, orient, pol, tgt_l, vi, (prods, lins_l) = entry[:6]
    ends = ends_info(ctx)
    lab0 = label_map(ctx, ends)
    inv0 = {v: k for k, v in lab0.items() if k < ctx.n_data}
    tags3 = [e[0] for e in ends]
    norot = [e[0] for e in ends if e[3] == 0.0]
    if set(orient) != set(tags3) or any(t not in norot for t in list(pol) + list(tgt_l)):
        return None
    if any(x not in inv0 for x in list(tgt_l.values()) + list(lins_l)) or any(t not in tags3 for t in prods):
        return None
    return dict(lm=tuple(lm), orient=dict(orient), pol={k: (v if v == 'P' else tuple(v)) for k, v in pol.items()},
                tgt={k: inv0[x] for k, x in tgt_l.items()}, vi=vi,
                m=(tuple(prods), tuple(inv0[x] for x in lins_l)))


def _try_memo(ctx, st, h):
    ends = ends_info(ctx)
    sig = signature(ctx, ends, label_map(ctx, ends))
    cands = []
    for entry in MEMO.get(sig, []):
        cfg = cfg_from_entry(ctx, entry)
        if cfg is None:
            continue
        lab = _lab(ctx, cfg)
        inv = {v: k for k, v in lab.items()}
        sup_l = entry[6]
        if any(x not in inv for s in sup_l for x in s.split('+') if x):
            continue
        p = frame_eval(ctx, cfg, st, h, sup_labels=(sup_l, inv))
        if p is not None:
            cands.append(p)
    cands.sort(key=lambda p: p['cost'])
    for p in cands:
        if verify(ctx, p, st, h):
            return p
    return None


def _search(ctx, st, h):
    """general fallback (bounded): path mode at intertwiner-free 3-valent ends (else a clean literal flag),
    L' from the x end first, four core variants, sign multipliers from the end products; light Walsh fits.
    Widens to the other L' choice, the other variants and finally every core variant only if nothing fits."""
    ends = ends_info(ctx)
    tags3 = [e[0] for e in ends]
    norot = [e[0] for e in ends if e[3] == 0.0]
    ms = [((), ())] + [((t,), ()) for t in tags3]
    pols = [('P',) * len(norot), ((0, 0),) * len(norot)] if norot else [()]
    pref = (337, 436, 438, 99) if ends else VARIANTS_2
    rest = tuple(v for v in VARIANTS_3 if v not in pref) if ends else ()
    for lms, vis in (((('x', 'y'),), pref), ((('y', 'x'),), pref), ((('x', 'y'), ('y', 'x')), rest)):
        best = None
        for pol in pols:
            for lm in lms:
                if pol and pol[0] == 'P' and lm[0] not in norot:
                    continue
                for vi in vis:
                    cfg = dict(lm=lm, orient={t: 0 for t in tags3}, pol=dict(zip(norot, pol)), tgt={}, vi=vi,
                               m=((), ()))
                    p = frame_eval(ctx, cfg, st, h, light=True, ms=ms)
                    if p is not None and (best is None or p['cost'] < best['cost']):
                        best = p
            if best is not None and verify(ctx, best, st, h):
                return best
            best = None
    for vi in range(len(core_variants(ctx, 0))):
        cfg = dict(lm=('x', 'y'), orient={t: 0 for t in tags3}, pol={}, tgt={}, vi=vi, m=((), ()))
        p = frame_eval(ctx, cfg, st, h, light=True)
        if p is not None and verify(ctx, p, st, h):
            return p
    raise RuntimeError('no frame variant gives the link-pivot form')


def plan(ctx):
    key = (ctx.task, ctx.case)
    if key in _CACHE:
        return _CACHE[key]
    st = [int(s) for s in ctx.states]
    h = np.asarray(ctx.h)
    p = _try_memo(ctx, st, h) if USE_MEMO else None
    if p is None:
        p = _search(ctx, st, h)
    _CACHE[key] = p
    return p


def build(ctx):
    p = plan(ctx)
    ops = plan_ops(ctx, p, float(ctx.theta))
    b = ctx.new_builder()
    n = ctx.n_data
    nanc = p['nanc']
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
