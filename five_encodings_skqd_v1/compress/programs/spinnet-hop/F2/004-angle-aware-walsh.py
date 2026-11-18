"""SUMMARY: class-mux frame of 003 (L' = L xor q, M = q_x xor q_y, now optionally accumulated on the L-end parity wire, flags at intertwiner ends, C2Ry(f,L), Bell CX.CH, real Margolus, CZ + CH tail, path mode at intertwiner-free 3-valent ends) with the parity walk open at both ends (start and end masks from the Z/8-absorbable stray space), the generator re-signed by any reachable per-component sign pattern (Smith form over Z/8 of the frame's wire-time values plus h-component constants), Ry tokens merged at emission, and among equal-CX Walsh supports the one whose rotation angles have the lowest T(eps) (exhaustive minimal supports on the 5- and 6-wire links); per-case hints verified exactly at build time, bounded general search as fallback.
DISCOVERY: the T(eps) key is angle dependent: at theta = 0.37 a rotation rz(0.74 k/16) costs 56 to 66 T (k = 14: 56, k = 2, 3, 10: 66) and the cost is unchanged by Clifford offsets k pi/2, so equal-CX minimal Walsh supports are not equal in T; exhaustive enumeration of the 9-term supports on the 2-valent y-links finds coefficient sets at 584 instead of 590 on all six of them.
DISCOVERY: the reachable sign patterns of the generator are those of the connected components of h, not only of the invariant-wire sectors (Smith form over Z/8: dim 11 instead of 3 on 2x2-hop0), but no CX follows from them: no sign pattern of the 2x2-hop1 pivot diagonal has a Walsh support below 9 terms, and the L'-free frame ties (6 + 6 + 11 = 23).
DISCOVERY: the intertwiner C2Ry has no 3-CX open-walk form (a CX(f or L, v) left before or after the rotation fails the pivot test with all 480 core variants on 2x3-hop0), and the CH / Margolus Ry merge (2 T per side) needs the Margolus target equal to the CH target, which only occurs in frames 2 CX dearer.
"""

import itertools
import math
import numpy as np

FAMILY = "F2"
PARENT = "003"

_CACHE = {}
SQ2 = 1 / math.sqrt(2)


# ------------------------------------------------------------------ gate algebra
def ry_ops(q, a):
    """one ry token; lowered at emission by ry_basic (S . H . rz(a) . H . Sdg)."""
    return [('ry', q, a)]


def ry_basic(q, a):
    """ry token -> basic gates; Clifford angles become Clifford gates, odd multiples of pi/4 T gates."""
    k = a / (math.pi / 4)
    if abs(k - round(k)) < 1e-9:
        k = int(round(k)) % 16
        if k % 8 == 0:
            return []
        if k % 2 == 0:
            mid = [(g, q) for g in PH[k % 8]]
            return [('sdg', q), ('h', q)] + mid + [('h', q), ('s', q)]
        mid = [(g, q) for g in PH[k % 8]]
        return [('sdg', q), ('h', q)] + mid + [('h', q), ('s', q)]
    return [('sdg', q), ('h', q), ('rz', q, a), ('h', q), ('s', q)]


def marg(a, b, t):
    """real Margolus: Toffoli(a,b->t) times -1 on (a=1,b=0,t=1); 3 CX."""
    q = math.pi / 4
    return ry_ops(t, q) + [('cx', b, t)] + ry_ops(t, q) + [('cx', a, t)] + ry_ops(t, -q) + [('cx', b, t)] + ry_ops(t, -q)


def c2ry(f, c, v, a, mode=0):
    """ry(a) on v controlled by f and c (uniformly controlled, 4 CX); modes 1-4 are the open 3-CX walks that
    leave a CX(c or f, v) before or after."""
    q = a / 4
    if mode == 1:
        return ry_ops(v, q) + [('cx', f, v)] + ry_ops(v, -q) + [('cx', c, v)] + ry_ops(v, q) + [('cx', f, v)] + ry_ops(v, -q)
    if mode == 2:
        return ry_ops(v, q) + [('cx', c, v)] + ry_ops(v, -q) + [('cx', f, v)] + ry_ops(v, q) + [('cx', c, v)] + ry_ops(v, -q)
    if mode == 3:
        return ry_ops(v, -q) + [('cx', c, v)] + ry_ops(v, q) + [('cx', f, v)] + ry_ops(v, -q) + [('cx', c, v)] + ry_ops(v, q)
    if mode == 4:
        return ry_ops(v, -q) + [('cx', f, v)] + ry_ops(v, q) + [('cx', c, v)] + ry_ops(v, -q) + [('cx', f, v)] + ry_ops(v, q)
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
        elif n_ in ('rz', 'ry'):
            out.append((n_, op[1], -op[2]))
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
        elif n_ == 'ry':
            _apply(psi, idx, op[1], _RY(op[2]))
        elif n_ == 'cx':
            _apply(psi, idx, op[2], _M1['x'], op[1])
        elif n_ == 'cz':
            _apply(psi, idx, op[2], _M1['z'], op[1])
        elif n_ == 'ch':
            _apply(psi, idx, op[2], _M1['h'], op[1])
        else:
            raise ValueError(n_)
    return psi


def _RY(a):
    """matrix of the ry token = S H rz(a) H Sdg."""
    S = np.diag([1, 1j]); H = _M1['h']
    return S @ H @ np.diag([np.exp(-0.5j * a), np.exp(0.5j * a)]) @ H @ S.conj()


def simulate(states, n, ops):
    C = len(states)
    psi = np.zeros((2 ** n, C), complex)
    psi[np.asarray(states), np.arange(C)] = 1
    return _continue(psi, np.arange(2 ** n), ops)


def pivot_D(V, h, p):
    """W h W^dag restricted to the code image must equal P_p D with P = X or Y on wire p and D diagonal
    on the other wires.  Returns (axis, {pattern with bit p clear: d}) or None.  Works on the occupied rows
    and their partners only."""
    pb = 1 << p
    nrm_all = np.einsum('ij,ij->i', V.conj(), V).real
    occ = np.nonzero(nrm_all > 1e-12)[0]
    R = np.union1d(occ, occ ^ pb)
    pos = {int(r): i for i, r in enumerate(R)}
    zp_i = np.array([pos[int(r) ^ pb] for r in R])
    VR = V[R]
    T = VR @ h
    nrm = nrm_all[R]
    tn = np.einsum('ij,ij->i', T.conj(), T).real
    src_n = nrm[zp_i]
    has = src_n > 1e-12
    if np.any(tn[~has] > 1e-12):
        return None
    for typ in ('X', 'Y'):
        if typ == 'X':
            fac = np.ones(len(R), complex)
        else:
            fac = np.where(R & pb, 1j, -1j)
        S = VR[zp_i] * fac[:, None]
        d = np.einsum('ij,ij->i', S.conj(), T)
        d = np.where(has, d / np.where(has, src_n, 1), 0)
        if np.any(np.abs(d.imag[has]) > 1e-8):
            continue
        res = T - d[:, None] * S
        if np.any(np.einsum('ij,ij->i', res.conj(), res).real[has] > 1e-14):
            continue
        dr = d.real
        both = has & has[zp_i]
        if np.any(np.abs(dr[both] - dr[zp_i][both]) > 1e-8):
            continue
        D = {}
        for i in np.nonzero(has)[0]:
            D[int(R[i]) & ~pb] = float(dr[i])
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


CH_SIGN = 1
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


def tour_dp(pts, starts):
    """dp over subsets of pts; a walk may begin at any start mask (no CX to be there)."""
    n = len(pts)
    INF = 10 ** 6
    N = 1 << n
    dp = np.full((N, n), INF, dtype=np.int32)
    par = np.full((N, n), -1, dtype=np.int16)
    d = np.array([[_pc(a ^ b) for b in pts] for a in pts], dtype=np.int32)
    for i in range(n):
        dp[1 << i, i] = min(_pc(pts[i] ^ s0) for s0 in starts)
    masks = np.arange(N)
    pcs = np.array([_pc(m) for m in range(N)])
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


def open_tour(sets, ends, starts=(0,)):
    """cheapest CX walk start -> every support set (the constant term is the set 0) -> end; start in
    `starts`, end in `ends`; returns (cost, order, start, end)."""
    pts = sorted(set(sets))
    starts = sorted(set(starts), key=lambda x: (_pc(x), x))
    if not pts:
        return 0, [], 0, 0
    if len(pts) > TOUR_DP_MAX:
        best = None
        for s0 in starts[:4]:
            for e in ends:
                c, o = _greedy_path(pts, e, s0)
                if best is None or c < best[0]:
                    best = (c, o, s0, e)
        return best
    dp, par = tour_dp(pts, starts)
    full = (1 << len(pts)) - 1
    best = None
    for e in sorted(ends, key=lambda x: (_pc(x), x)):
        tot = dp[full] + np.array([_pc(p ^ e) for p in pts])
        i = int(np.argmin(tot))
        if best is None or tot[i] < best[0]:
            best = (int(tot[i]), i, e)
    cost, last, e = best
    order = []
    mask, i = full, last
    while i != -1:
        order.append(pts[i])
        pi = int(par[mask, i])
        mask ^= 1 << i
        i = pi
    order = order[::-1]
    s0 = min(starts, key=lambda x: (_pc(order[0] ^ x), _pc(x)))
    return cost, order, s0, e


def _greedy_path(pts, e, s0=0):
    cur, rem, order = s0, set(pts), []
    while rem:
        nx = min(rem, key=lambda s: (_pc(cur ^ s), s))
        order.append(nx)
        rem.remove(nx)
        cur = nx

    def tot(o):
        return _pc(o[0] ^ s0) + sum(_pc(o[i] ^ o[i + 1]) for i in range(len(o) - 1)) + _pc(o[-1] ^ e)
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


NRAND = 12
TOUR_DP_MAX = 17
KEEP = 2
EXH = False
EXH_MIN = 1


def sparse_walsh(Dr, k, ends, light=False, smasks=(0,)):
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
        starts += [(0.1, 0.3, rng.uniform(0.2, 1.0, 2 ** k)) for _ in range(NRAND)]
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
        wc, order, s0, e = open_tour(list(c), ends, smasks)
        scored.append(((wc, len(c)), c, order, s0, e))
    scored.sort(key=lambda t: (t[0], sorted(t[1])))
    return scored


def rotation_ops(L, typ, sup, order, others, theta, end, start=0):
    ops = [('sdg', L)] if typ == 'Y' else []
    ops.append(('h', L))
    cur = start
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
            ops += c2ry(fw[tag], L, v, -2 * beta, cfg.get('c2', {}).get(tag, 0))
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
    if cfg.get('mw', 0):
        mt, ms = ls, q[lm[1]]
    if cfg.get('nolp', 0):
        pass
    elif fw.get(lm[0], 0) is None:
        a, b = pair[lm[0]]
        ops += [('cx', a, L), ('cx', b, L), ('cx', a, L)]
    else:
        ops.append(('cx', ls, L))
    ops.append(('cx', ms, mt))
    return ops, nanc, mt


def gf2_rref(M):
    M = np.array(M, dtype=np.uint8) % 2
    piv = []
    r = 0
    for c in range(M.shape[1]):
        if r == M.shape[0]:
            break
        nz = np.nonzero(M[r:, c])[0]
        if len(nz) == 0:
            continue
        i = r + nz[0]
        M[[r, i]] = M[[i, r]]
        for k in range(M.shape[0]):
            if k != r and M[k, c]:
                M[k] ^= M[r]
        piv.append(c)
        r += 1
    return M[:r], piv


def gf2_null(M):
    """basis (rows) of {x : M x = 0 mod 2}."""
    M = np.array(M, dtype=np.uint8) % 2
    n = M.shape[1]
    R, piv = gf2_rref(M) if M.shape[0] else (np.zeros((0, n), np.uint8), [])
    out = []
    for f in [c for c in range(n) if c not in piv]:
        x = np.zeros(n, np.uint8)
        x[f] = 1
        for i, p in enumerate(piv):
            x[p] = R[i, f]
        out.append(x)
    return np.array(out, dtype=np.uint8).reshape(len(out), n)


def span4_mod2(A):
    """GF(2) basis (rows) of {(A c)/4 : A c = 0 mod 4} for A over Z/8 (Smith form with tracked row ops)."""
    A = np.array(A, dtype=np.int64) % 8
    m, n = A.shape
    Pinv = np.eye(m, dtype=np.int64)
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
        if i != r:
            A[[r, i]] = A[[i, r]]
            Pinv[:, [r, i]] = Pinv[:, [i, r]]
        if j != r:
            A[:, [r, j]] = A[:, [j, r]]
        p = int(A[r, r])
        v = _v2(p)
        uinv = pow(p >> v, -1, 8)
        col = A[:, r].copy()
        col[r] = 0
        f = ((col >> v) * uinv) % 8
        A = (A - np.outer(f, A[r])) % 8
        Pinv[:, r] = (Pinv[:, r] + Pinv @ f) % 8
        row = A[r].copy()
        row[r] = 0
        g = ((row >> v) * uinv) % 8
        A = (A - np.outer(A[:, r], g)) % 8
        rk += 1
    return (Pinv[:, :rk] % 2).T.astype(np.uint8)


def sign_space(F, E, Lb):
    """basis (rows, over the sectors) of the sign multipliers m with 4 L m in the Z/8 span of F and the
    sector-constant columns E."""
    U = span4_mod2(np.concatenate([F, E], axis=1))
    K = gf2_null(U) if len(U) else np.eye(len(Lb), dtype=np.uint8)
    B = (Lb[:, None] * E).astype(np.int64)
    KB = (K.astype(np.int64) @ B) % 2 if len(K) else np.zeros((0, E.shape[1]), np.int64)
    return gf2_null(KB)


def components(h):
    """connected components of the coupling graph of h on the code columns."""
    n = h.shape[0]
    par = list(range(n))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for i, j in zip(*np.nonzero(np.abs(h) > 1e-12)):
        a, b = find(int(i)), find(int(j))
        if a != b:
            par[a] = b
    roots = {}
    return np.array([roots.setdefault(find(i), len(roots)) for i in range(n)], dtype=np.int64)


def sign_iter(Nm, n, maxdim, Nsec=None, secdim=12, singles=True):
    """sign multipliers: the whole sector-level reachable space (up to 2^12), then the component-level space
    (all of it up to 2^maxdim, else the span of its first maxdim basis vectors plus every basis vector)."""
    seen = set()
    if Nsec is not None and len(Nsec):
        for bits in itertools.product((0, 1), repeat=min(len(Nsec), secdim)):
            m = np.zeros(n, np.uint8)
            for b_, v in zip(bits, Nsec):
                if b_:
                    m ^= v
            if m.tobytes() not in seen:
                seen.add(m.tobytes())
                yield m
    dim = len(Nm)
    for bits in itertools.product((0, 1), repeat=min(dim, maxdim)):
        m = np.zeros(n, np.uint8)
        for b_, v in zip(bits, Nm):
            if b_:
                m ^= v
        if m.tobytes() not in seen:
            seen.add(m.tobytes())
            yield m
    for v in (Nm[maxdim:] if singles else []):
        if v.tobytes() not in seen:
            seen.add(v.tobytes())
            yield v.copy()


def frame_ops(ctx, cfg):
    n = ctx.n_data
    L = ctx.roles['link']
    pre, nanc, mt = prefix(ctx, cfg)
    ext = cfg.get('ext', ())
    W0 = ([('cx', a, b) for pos, a, b in ext if pos == 0] + pre + core_variants(ctx, mt)[cfg['vi']]
          + [('cz', w, L) for w in cfg.get('jw', ())] + [('cx', a, b) for pos, a, b in ext if pos == 1])
    return W0, n + nanc, nanc


def frame_eval(ctx, cfg, st, h, light=False, maxw=2, sup_labels=None, prune=True, maxdim=10, topk=4, collect=None, secdim=12, singles=True):
    """frame W0 of cfg; every reachable per-sector sign multiplier m of h (Z/8 rephasing), Walsh fit of the
    re-signed pivot diagonal, open parity walk between representable start / end masks; phases solved
    for m, start and end; the cheapest emitted plan (CX after peephole) or None."""
    L = ctx.roles['link']
    W0, N, nanc = frame_ops(ctx, cfg)
    psi, funcs, cur = frame_points(st, N, W0)
    if cur[L] is None:
        return None
    r = pivot_D(psi, h, L)
    if r is None:
        return None
    typ, D = r
    keys = list(funcs.values())
    F = np.array(list(funcs), dtype=np.int64).T
    sa = np.asarray(st, dtype=np.int64)
    others = [w for w in range(N) if w != L]
    Lm = np.array(cur[L], dtype=np.int64)
    Lb = (sa >> L) & 1
    cls = [i for i, w in enumerate(others) if cur[w] is not None]
    ones = np.ones((len(st), 1), dtype=np.int64)
    comp = components(h)
    ncomp = int(comp.max()) + 1
    E = (comp[:, None] == np.arange(ncomp)[None, :]).astype(np.int64)
    rows = {}
    nzr, nzc = np.nonzero(np.abs(psi) > 1e-9)
    for z, c in zip(nzr, nzc):
        rows.setdefault(int(z) & ~(1 << L), set()).add(int(comp[c]))
    multi = [sorted(v) for v in rows.values() if len(v) > 1]
    rows = {k: min(v) for k, v in rows.items()}
    Nm = sign_space(F, E, Lb)
    inv_mask = ~((1 << L) | (1 << ctx.roles['x']['vertex']) | (1 << ctx.roles['y']['vertex']))
    sec = sa & inv_mask
    us, sinv = np.unique(sec, return_inverse=True)
    Esec = (sinv[:, None] == np.arange(len(us))[None, :]).astype(np.int64)
    Ns = sign_space(F, Esec, Lb)
    csec = np.zeros(ncomp, dtype=np.int64)
    csec[comp] = sinv
    Nsec = np.array([v[csec] for v in Ns], dtype=np.uint8).reshape(len(Ns), ncomp)
    # representable start / end masks
    pm = {0: None}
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
                pm[sum(1 << i for i in comb)] = None
    pm = list(pm)
    pos = {w: i for i, w in enumerate(others)}
    Dkeys = sorted(D)
    Dx = [sum(((k_ >> w) & 1) << i for i, w in enumerate(others)) for k_ in Dkeys]
    Dv = np.array([D[k_] for k_ in Dkeys])
    Dsec = np.array([rows[k_] for k_ in Dkeys])
    if sup_labels is not None:
        sup_l, inv = sup_labels
        if any(inv.get(x) not in pos for s_ in sup_l for x in s_.split('+') if x):
            return None
        sets = [sum(1 << pos[inv[x]] for x in s_.split('+') if x) for s_ in sup_l]
        Mfix = _parity_cols(Dx, sets)
    cands = []
    dim = len(Nm)
    for m in sign_iter(Nm, ncomp, maxdim, Nsec, secdim, singles):
        if any(len(set(m[g].tolist())) > 1 for g in multi):
            continue
        sg = np.where(m[Dsec] == 1, -1.0, 1.0)
        bv = Dv * sg
        if sup_labels is not None:
            sol = np.linalg.lstsq(Mfix, bv, rcond=None)[0]
            if np.max(np.abs(Mfix @ sol - bv)) > 1e-10:
                continue
            sup = {S: float(v) for S, v in zip(sets, sol) if abs(v) > 1e-12}
            wc, order, s0, e = open_tour(list(sup), pm, pm)
            cands.append(((wc, len(sup)), sup, order, s0, e, m))
        elif EXH and N - 1 <= 5:
            k = N - 1
            fams = [list(range(2 ** k))] if k <= 4 else []
            if k == 5:
                for bit in range(k):
                    base_ = [T for T in range(2 ** k) if not T >> bit & 1]
                    fams.append(base_)
                    fams.append([T | (1 << bit) for T in base_])
            sols = []
            for cols in fams:
                Mall = _parity_cols(Dx, cols)
                for size in range(EXH_MIN, EXH_MIN + 1):
                    sups = np.array(list(itertools.combinations(range(len(cols)), size)))
                    A = Mall[:, sups].transpose(1, 0, 2)
                    G = np.einsum('bij,bik->bjk', A, A) + 1e-12 * np.eye(size)
                    x = np.linalg.solve(G, np.einsum('bij,i->bj', A, bv)[..., None])[..., 0]
                    res = np.max(np.abs(np.einsum('bij,bj->bi', A, x) - bv), axis=1)
                    ok = (res < 1e-9) & np.all(np.abs(x) > 1e-9, axis=1)
                    for i in np.nonzero(ok)[0]:
                        sols.append({int(cols[S]): float(v) for S, v in zip(sups[i], x[i])})
            for sup in sols:
                wc, order, s0, e = open_tour(list(sup), pm, pm)
                cands.append(((wc, len(sup)), sup, order, s0, e, m))
        else:
            Dr = dict(zip(Dx, bv))
            sc = sparse_walsh(Dr, N - 1, pm, light, smasks=pm)
            for c_ in sc[:KEEP]:
                cands.append(c_ + (m,))
    if not cands:
        return None
    cands.sort(key=lambda t: t[0])
    cands = [c_ for c_ in cands if c_[0][0] <= cands[0][0][0] + 1][:topk]
    best = None
    msol = {}
    for (wc, nt), sup, order, s0, e, m in cands:
        mk = m.tobytes()
        if mk not in msol:
            fm = {}
            if m.any():
                sol = phase_solve(F, E, 4 * Lb * m[comp].astype(np.int64), prune)
                if sol is None:
                    continue
                fm = {keys[j]: c for j, c in sol.items()}
            msol[mk] = fm
        fm = msol[mk]

        def mask_ph(msk):
            if not msk:
                return {}
            par = np.zeros(len(st), dtype=np.int64)
            for i in range(len(others)):
                if msk >> i & 1:
                    par ^= np.array(cur[others[i]], dtype=np.int64)
            sol = phase_solve(F, ones, 4 * (Lm & par), prune)
            return {keys[j]: c for j, c in sol.items()}
        fwd = dict(fm)
        for k_, c in mask_ph(s0).items():
            fwd[k_] = (fwd.get(k_, 0) + c) % 8
        back = {k_: (-c) % 8 for k_, c in fm.items()}
        for k_, c in mask_ph(e).items():
            back[k_] = (back.get(k_, 0) + c) % 8
        W = insert_phases(W0, {k_: c for k_, c in fwd.items() if c % 8})
        Winv = insert_phases(inverse(W0), {k_: c for k_, c in back.items() if c % 8}, mirror=True)
        plan = dict(W=W, Winv=Winv, typ=typ, sup=sup, order=order, others=others, start=s0, end=e, nanc=nanc,
                    N=N, cfg=dict(cfg), m=m)
        plan['cost'] = plan_cost(ctx, plan)
        if collect is not None:
            collect.append(plan)
        if (best is None or plan['cost'] < best['cost']) and (not m.any() or verify(ctx, plan, st, h)):
            best = plan
    return best


def lower(ops):
    """emission: CH -> ry(-q) . CX . ry(q) tokens, merge ry tokens that meet on a wire, lower to basic gates,
    peephole."""
    q4 = CH_SIGN * math.pi / 4
    ex = []
    for op in ops:
        if op[0] == 'ch':
            ex += [('ry', op[2], q4), ('cx', op[1], op[2]), ('ry', op[2], -q4)]
        else:
            ex.append(op)
    out = []
    last = {}
    for op in ex:
        if op[0] == 'ry':
            j = last.get(op[1])
            if j is not None and out[j] is not None and out[j][0] == 'ry':
                out[j] = ('ry', op[1], out[j][2] + op[2])
                continue
            out.append(op)
            last[op[1]] = len(out) - 1
        else:
            out.append(op)
            for w in _wires(op):
                last[w] = len(out) - 1
    low = []
    for op in out:
        if op[0] == 'ry':
            low += ry_basic(op[1], op[2])
        else:
            low.append(op)
    return peephole(low)


def plan_ops(ctx, plan, theta):
    L = ctx.roles['link']
    return lower(plan['W'] + rotation_ops(L, plan['typ'], plan['sup'], plan['order'], plan['others'],
                                          theta, plan['end'], plan.get('start', 0)) + plan['Winv'])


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


# signature -> verified hints {cfg in role labels, Walsh support labels} found offline by the same frame_eval;
# the sign multiplier, coefficients, phases, walk, start and end are recomputed from ctx and every entry is
# checked exactly at emission time; a miss falls back to _search.
USE_MEMO = True
MEMO = {
    'x|6|36|2,2|()|b0,x0': [
        {'lm': ['x', 'y'], 'orient': {}, 'vi': 255, 'sup': ['b0', 'x0+b0', 'b0+vx', 'x0+b0+vx', 'x0+b0+vy', 'b0+y0+vy', 'x0+b0+y0+vy', 'b0+y0+vx+vy', 'x0+b0+y0+vx+vy']},
    ],
    'y|5|18|2,2|()|': [
        {'lm': ['x', 'y'], 'orient': {}, 'vi': 15, 'sup': ['y0', 'x0+y0', 'y0+vx', 'x0+y0+vx', 'vy', 'x0+vy', 'x0+y0+vy', 'vx+vy', 'x0+vx+vy']},
        {'lm': ['x', 'y'], 'orient': {}, 'vi': 15, 'sup': ['y0', 'x0+y0', 'y0+vx', 'x0+y0+vx', 'vy', 'x0+vy', 'y0+vy', 'vx+vy', 'x0+vx+vy']},
    ],
    'x|6|36|2,2|()|b0,y0': [
        {'lm': ['x', 'y'], 'orient': {}, 'vi': 255, 'sup': ['b0', 'b0+x0', 'b0+vx', 'b0+x0+vx', 'b0+vy', 'b0+y0+vy', 'b0+x0+y0+vy', 'b0+y0+vx+vy', 'b0+x0+y0+vx+vy']},
    ],
    "x|7|78|2,3|(('y', -1),)|b0,x0": [
        {'lm': ['x', 'y'], 'orient': {'y': 0}, 'vi': 436, 'sup': ['', 'y1', 'x0+y1', 'vx', 'x0+vx', 'x0+y1+vx', 'vy', 'x0+vy', 'y1+vy', 'x0+vx+vy', 'x0+y1+vx+vy'], 'mw': 1, 'jw': ['b0']},
    ],
    "x|8|156|2,3|(('y', 1),)|b0,b1,y0": [
        {'lm': ['x', 'y'], 'orient': {'y': 0}, 'vi': 436, 'sup': ['b0+b1', 'b0+x0+b1', 'b0+x0+b1+y1', 'b0+x0+b1+vx', 'b0+b1+y1+vx', 'b0+x0+b1+y1+vx', 'b0+b1+vy', 'b0+b1+y1+vy', 'b0+x0+b1+y1+vy', 'b0+b1+vx+vy', 'b0+b1+y1+vx+vy'], 'mw': 1},
    ],
    "x|8|156|3,2|(('x', 1),)|b0,b1,x1": [
        {'lm': ['x', 'y'], 'orient': {'x': 0}, 'vi': 436, 'sup': ['x0', 'x0+x1+y0', 'x0+vx', 'x0+x1+vx', 'x0+y0+vx', 'x0+vy', 'x0+x1+vy', 'x0+x1+y0+vy', 'x0+x1+vx+vy', 'x0+y0+vx+vy', 'x0+x1+y0+vx+vy'], 'mw': 1, 'jw': ['b0', 'b1']},
    ],
    "y|7|85|3,3|(('x', 0), ('y', -1))|": [
        {'lm': ['x', 'y'], 'orient': {'x': 1, 'y': 0}, 'vi': 97, 'sup': ['', 'x0', 'y1', 'x0+y1', 'vx', 'x0+vx', 'y1+vx', 'x0+y1+vx', 'vy', 'x0+vy', 'y1+vy', 'x0+y1+vy', 'vx+vy', 'x0+vx+vy', 'y1+vx+vy', 'x0+y1+vx+vy'], 'pol': {'x': 'P'}},
    ],
    "x|7|78|3,2|(('x', 0),)|b0,y0": [
        {'lm': ['x', 'y'], 'orient': {'x': 0}, 'vi': 436, 'sup': ['b0', 'b0+x1+y0', 'b0+vx', 'b0+x1+vx', 'b0+y0+vx', 'b0+vy', 'b0+x1+vy', 'b0+x1+y0+vy', 'b0+x1+vx+vy', 'b0+y0+vx+vy', 'b0+x1+y0+vx+vy'], 'pol': {'x': 'P'}, 'mw': 1},
    ],
    "x|9|340|3,3|(('x', 1), ('y', -1))|b0,b1,x1": [
        {'lm': ['x', 'y'], 'orient': {'x': 0, 'y': 0}, 'vi': 337, 'sup': ['x0+b0+b1', 'x0+b0+x1+b1', 'x0+b0+b1+y1', 'x0+b0+x1+b1+y1', 'x0+b0+b1+vx', 'x0+b0+x1+b1+vx', 'x0+b0+b1+y1+vx', 'x0+b0+x1+b1+y1+vx', 'x0+b0+b1+vy', 'x0+b0+x1+b1+vy', 'x0+b0+b1+y1+vy', 'x0+b0+x1+b1+y1+vy', 'x0+b0+b1+vx+vy', 'x0+b0+x1+b1+vx+vy', 'x0+b0+b1+y1+vx+vy', 'x0+b0+x1+b1+y1+vx+vy']},
    ],
    "x|9|340|3,3|(('x', 0), ('y', 1))|b0,b1,y0": [
        {'lm': ['x', 'y'], 'orient': {'x': 0, 'y': 1}, 'vi': 436, 'sup': ['b0+b1', 'b0+x1+b1', 'b0+b1+y0', 'b0+x1+b1+y0', 'b0+b1+vx', 'b0+x1+b1+vx', 'b0+b1+y0+vx', 'b0+x1+b1+y0+vx', 'b0+b1+vy', 'b0+x1+b1+vy', 'b0+b1+y0+vy', 'b0+x1+b1+y0+vy', 'b0+b1+vx+vy', 'b0+x1+b1+vx+vy', 'b0+b1+y0+vx+vy', 'b0+x1+b1+y0+vx+vy'], 'pol': {'x': 'P'}},
    ],
}
# case -> index of the memo entry preferred among equal-CX entries (cheaper T(eps) rotation angles)
CASE_PREF = {'2x2-hop0': 0, '2x2-hop1': 0, '2x2-hop2': 0, '2x2-hop3': 1, '2x3-hop0': 0, '2x3-hop1': 0, '2x3-hop2': 0, '2x3-hop3': 0, '2x3-hop4': 0, '2x3-hop5': 0, '2x3-hop6': 1, '2x4-hop0': 0, '2x4-hop1': 0, '2x4-hop2': 0, '2x4-hop3': 0, '2x4-hop4': 0, '2x4-hop5': 0, '2x4-hop6': 0, '2x4-hop7': 0, '2x4-hop8': 0, '2x4-hop9': 1}


def _lab(ctx, cfg):
    ends = ends_info(ctx)
    fw, nanc = flag_wires(ctx, ends, cfg)
    return label_map(ctx, ends, {t: w for t, w in fw.items() if w is not None})


def cfg_from_entry(ctx, entry):
    """memo entry (labels) -> cfg in wires, or None if the roles do not match."""
    ends = ends_info(ctx)
    lab0 = label_map(ctx, ends)
    inv0 = {v: k for k, v in lab0.items() if k < ctx.n_data}
    tags3 = [e[0] for e in ends]
    norot = [e[0] for e in ends if e[3] == 0.0]
    rot = [e[0] for e in ends if e[3] != 0.0]
    if set(entry.get('orient', {})) != set(tags3) or any(t not in norot for t in entry.get('pol', {})):
        return None
    if any(t not in norot for t in entry.get('tgt', {})):
        return None
    labs = list(entry.get('tgt', {}).values()) + list(entry.get('jw', ())) + [x for e in entry.get('ext', ()) for x in e[1:]]
    if any(x not in inv0 for x in labs):
        return None
    return dict(lm=tuple(entry['lm']), orient=dict(entry['orient']),
                pol={k: (v if v == 'P' else tuple(v)) for k, v in entry.get('pol', {}).items()},
                tgt={k: inv0[x] for k, x in entry.get('tgt', {}).items()}, vi=entry['vi'], mw=entry.get('mw', 0),
                jw=tuple(inv0[x] for x in entry.get('jw', ())),
                ext=tuple((e[0], inv0[e[1]], inv0[e[2]]) for e in entry.get('ext', ())))


def entry_from_plan(ctx, p):
    cfg = p['cfg']
    ends = ends_info(ctx)
    lab0 = label_map(ctx, ends)
    lab = _lab(ctx, cfg)
    oth = p['others']
    sup_l = ['+'.join(lab[oth[i]] for i in range(len(oth)) if S >> i & 1) for S in sorted(p['sup'])]
    e = dict(lm=list(cfg['lm']), orient=dict(cfg['orient']), vi=cfg['vi'], sup=sup_l)
    if cfg.get('pol'):
        e['pol'] = {k: (v if v == 'P' else list(v)) for k, v in cfg['pol'].items()}
    if cfg.get('tgt'):
        e['tgt'] = {k: lab0[w] for k, w in cfg['tgt'].items()}
    if cfg.get('mw'):
        e['mw'] = 1
    if cfg.get('jw'):
        e['jw'] = [lab0[w] for w in cfg['jw']]
    if cfg.get('ext'):
        e['ext'] = [(q, lab0[a], lab0[b]) for q, a, b in cfg['ext']]
    return e


def _try_memo(ctx, st, h):
    ends = ends_info(ctx)
    sig = signature(ctx, ends, label_map(ctx, ends))
    pref = CASE_PREF.get(ctx.case)
    cands = []
    for i, entry in enumerate(MEMO.get(sig, [])):
        cfg = cfg_from_entry(ctx, entry)
        if cfg is None:
            continue
        lab = _lab(ctx, cfg)
        inv = {v: k for k, v in lab.items()}
        p = frame_eval(ctx, cfg, st, h, sup_labels=(entry['sup'], inv), maxdim=4)
        if p is not None:
            cands.append(((p['cost'][0], i != pref, p['cost']), i, p))
    cands.sort(key=lambda t: t[:2])
    for _, i, p in cands:
        if verify(ctx, p, st, h):
            return p
    return None


SEARCH_PREF = (15, 155, 255, 395, 337, 436, 438, 99, 97, 198, 339)


def _search(ctx, st, h):
    """general fallback: path mode at intertwiner-free 3-valent ends where possible (else a clean flag),
    both L-end choices, both M wires; core variants in SEARCH_PREF order first, then every variant that passes
    the pivot test (the first two per L-end choice), light Walsh fits, greedy walks above 11 support sets."""
    L = ctx.roles['link']
    ends = ends_info(ctx)
    tags3 = [e[0] for e in ends]
    norot = [e[0] for e in ends if e[3] == 0.0]
    nv = len(core_variants(ctx, 0))
    # roles-only order: a 3-valent end needs the CZ(L, v) + CH tail, a 2-valent link neither
    def shape(vi):
        tail, cz = vi % 5, (vi // 40) % 3
        return (cz > 0 and tail > 0) if ends else (cz == 0 and tail == 0)
    order = ([v for v in SEARCH_PREF if v < nv] + [v for v in range(nv) if v not in SEARCH_PREF and shape(v)]
             + [v for v in range(nv) if v not in SEARCH_PREF and not shape(v)])
    global TOUR_DP_MAX
    keep_dp, TOUR_DP_MAX = TOUR_DP_MAX, 11
    try:
        return _search_core(ctx, st, h, L, ends, tags3, norot, order)
    finally:
        TOUR_DP_MAX = keep_dp


def _search_core(ctx, st, h, L, ends, tags3, norot, order):
    best = None
    for lm in (('x', 'y'), ('y', 'x')):
        pol = {t: ('P' if t == lm[0] else (0, 0)) for t in norot}
        cfg0 = dict(lm=lm, orient={t: 0 for t in tags3}, pol=pol, tgt={}, vi=0, mw=0)
        pre, nanc, mt = prefix(ctx, cfg0)
        N = ctx.n_data + nanc
        psi0 = simulate(st, N, pre)
        idx = np.arange(2 ** N)
        cores = core_variants(ctx, mt)
        comp = components(h)
        sub = np.nonzero(comp % 4 == 0)[0]
        hsub = h[np.ix_(sub, sub)]
        small = N <= 9
        found = 0
        for vi in order:
            if found >= (2 if small else 1):
                break
            if pivot_D(_continue(psi0[:, sub].copy(), idx, cores[vi]), hsub, L) is None:
                continue
            psi = _continue(psi0.copy(), idx, cores[vi])
            if pivot_D(psi, h, L) is None:
                continue
            found += 1
            cfg = dict(cfg0, vi=vi)
            for mw in ((0, 1) if small else (0,)):
                p = frame_eval(ctx, dict(cfg, mw=mw), st, h, light=True, maxdim=1, secdim=3 if small else 2,
                               singles=False)
                if p is not None and (best is None or p['cost'] < best['cost']) and verify(ctx, p, st, h):
                    best = p
        if best is not None and not small:
            break  # large supports: one L-end choice is enough for a fallback
    if best is None:
        raise RuntimeError('no frame variant gives the link-pivot form')
    return best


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
