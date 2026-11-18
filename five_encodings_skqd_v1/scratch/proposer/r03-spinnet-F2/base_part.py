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
