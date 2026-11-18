"""SUMMARY: walsh-mux of 004 (same class frames, Z/8 frame phases, Walsh supports, rotation angles, 843 CX) with angle-independent T and depth layers: each Clebsch rz(+-pi/6) is emitted as rz(-+pi/12) . T^(+-1) (pi/12 class, 59 instead of 62 T, -288 T, idea relayed from r05-F3), the real Margolus as S_t . rccx(a,b,t) . Sdg_t with its X-conjugated controls folded into T/Tdg signs, CH lowered as sdg h tdg . CX . t h s, diagonal phases slid and merged over Z-type control ends, the common Jordan-Wigner parity of the Walsh tour moved off the pivot by a CX basis change of equal CX count, the equal-CX tour with the shortest schedule (per-class hints, verified exactly) and a commutation-aware list schedule (cz oriented per placement): expected (843, 21344, 92, 11), max depth 2x4-hop3; roles-only fallback and a final ctx.baseline() fallback.
DISCOVERY: the real Margolus (Ry(pi/4) CX Ry(pi/4) CX Ry(-pi/4) CX Ry(-pi/4), -1 on a=1,b=0,t=1) is exactly S_t . rccx(a,b,t) . Sdg_t (rccx differs from it by the phase (pi/2)(t_in - t_out) on a=b=1), and an X-conjugated control is a T/Tdg swap on the H-frame parities that contain it (plus one Z on t for the middle control): 9 instead of 13 + 2 layers per Margolus at equal CX and T, which shortens every class-frame core (2-valent links 51 -> 43, 2x4-hop3 111 -> 88 together with the next line, 92 after the pi/12 T shift).
DISCOVERY: at fixed CX the depth of the walsh-mux is W (up to the last pivot-control use) + open tour (one CX and one rz per Walsh term on the pivot, 34 layers on 2x4-hop3) + W^dag; moving the common Jordan-Wigner parity of the tour (b0 b1, or xo0 b0 b1) onto one wire by CX(s->s0) costs exactly the prefix + suffix CX it replaces and lets them run beside the frame, and equal-CX tours differ by up to 6 layers after commutation-aware scheduling.
DISCOVERY: CX floor arguments (no CX gain found): a between (JW) wire needs >= 2 two-qubit gates (one controlled gate from b would need V = A^dag exp(2i theta h) A, theta-dependent); a relative-phase AND of two pure controls into a clean ancilla needs 3 CX; the 2x4-hop3 residual is [vx = vy] h(xo1, yo1, vx), dense in 4 bits (16 Walsh terms for 6 nonzero patterns), so its tour is 15 + 6 JW = 21 CX; no CX basis change of 1-2 CX before the tour lowers 2|K| + tour on any of the 21 links.
"""

import itertools
import math

import numpy as np

FAMILY = "F4"
PARENT = "004"

TOL = 1e-9


# ---------------------------------------------------------------- sparse simulator
class _Sp:
    def __init__(self, rows, cols, vals, m):
        self.r = rows
        self.c = cols
        self.v = vals
        self.m = m


def _apply1(psi, U, q, ctrl=()):
    r, c, v = psi.r, psi.c, psi.v
    bit = 1 << q
    sel = np.ones(len(r), bool)
    for cq, cv in ctrl:
        sel &= ((r >> cq) & 1) == cv
    b = (r >> q) & 1
    if U[0, 1] == 0 and U[1, 0] == 0:
        d = np.where(b == 1, U[1, 1], U[0, 0])
        psi.v = np.where(sel, v * d, v)
        return
    if U[0, 0] == 0 and U[1, 1] == 0:
        d = np.where(b == 1, U[0, 1], U[1, 0])
        psi.v = np.where(sel, v * d, v)
        psi.r = np.where(sel, r ^ bit, r)
        return
    rs, cs, vs, bs = r[sel], c[sel], v[sel], b[sel]
    stay = np.where(bs == 1, U[1, 1], U[0, 0]) * vs
    move = np.where(bs == 1, U[0, 1], U[1, 0]) * vs
    R = np.concatenate([r[~sel], rs, rs ^ bit])
    C = np.concatenate([c[~sel], cs, cs])
    V = np.concatenate([v[~sel], stay, move])
    key = R.astype(np.int64) * psi.m + C
    uk, inv = np.unique(key, return_inverse=True)
    vr = np.bincount(inv, weights=V.real, minlength=len(uk))
    vi = np.bincount(inv, weights=V.imag, minlength=len(uk))
    VV = vr + 1j * vi
    keep = np.abs(VV) > 1e-13
    uk = uk[keep]
    psi.r = uk // psi.m
    psi.c = uk % psi.m
    psi.v = VV[keep]


_X = np.array([[0, 1], [1, 0]], complex)
_H = np.array([[1, 1], [1, -1]], complex) / math.sqrt(2)
_Z = np.diag([1, -1]).astype(complex)
_S = np.diag([1, 1j])
_SDG = np.diag([1, -1j])
_T = np.diag([1, np.exp(1j * math.pi / 4)])
_TDG = np.diag([1, np.exp(-1j * math.pi / 4)])


def _ry(a):
    c, s = math.cos(a / 2), math.sin(a / 2)
    return np.array([[c, -s], [s, c]], complex)


def _rz(a):
    return np.diag([np.exp(-0.5j * a), np.exp(0.5j * a)])


_ONEQ = {'x': _X, 'z': _Z, 'h': _H, 's': _S, 'sdg': _SDG, 't': _T, 'tdg': _TDG}


def _sim(psi, op):
    nm = op[0]
    if nm == 'cx':
        _apply1(psi, _X, op[2], ((op[1], 1),))
    elif nm == 'cz':
        _apply1(psi, _Z, op[2], ((op[1], 1),))
    elif nm == 'ch':
        _apply1(psi, _H, op[2], ((op[1], 1),))
    elif nm == 'ccx':
        _apply1(psi, _X, op[3], ((op[1], 1), (op[2], 1)))
    elif nm in _ONEQ:
        _apply1(psi, _ONEQ[nm], op[1])
    elif nm == 'ph':
        _apply1(psi, np.diag([1, np.exp(1j * math.pi / 4 * op[1])]), op[2])
    elif nm == 'ry':
        _apply1(psi, _ry(op[1]), op[2])
    elif nm == 'rz':
        _apply1(psi, _rz(op[1]), op[2])
    elif nm in ('marg', 'margi', 'margn', 'margni', 'rccx'):
        for o in _expand(op):
            _sim(psi, o)
    else:
        raise ValueError(nm)


def _expand(op):
    """lower Margolus variants / rccx into basic ops (forward order)"""
    nm, a, b, t = op
    q = math.pi / 4
    if nm in ('marg', 'margi'):
        sg = 1
    elif nm in ('margn', 'margni'):
        sg = -1
    else:  # rccx in the qiskit definition
        return [('h', t), ('t', t), ('cx', b, t), ('tdg', t), ('cx', a, t), ('t', t),
                ('cx', b, t), ('tdg', t), ('h', t)]
    seq = [('ry', sg * q, t), ('cx', b, t), ('ry', sg * q, t), ('cx', a, t),
           ('ry', -sg * q, t), ('cx', b, t), ('ry', -sg * q, t)]
    if nm.endswith('i'):
        seq = [_inv(o) for o in reversed(seq)]
    return seq


_INVN = {'s': 'sdg', 'sdg': 's', 't': 'tdg', 'tdg': 't', 'marg': 'margi', 'margi': 'marg',
         'margn': 'margni', 'margni': 'margn'}


def _inv(o):
    nm = o[0]
    if nm in ('ry', 'rz'):
        return (nm, -o[1], o[2])
    if nm == 'ph':
        return ('ph', (-o[1]) % 8, o[2])
    if nm in _INVN:
        return (_INVN[nm],) + tuple(o[1:])
    return o   # x z h cx cz ch ccx rccx are self-inverse


def _invert(ops):
    return [_inv(o) for o in reversed(ops)]


def _cx_cost(ops):
    c = 0
    for o in ops:
        c += {'cx': 1, 'cz': 1, 'ch': 1, 'ccx': 6, 'rccx': 3, 'marg': 3, 'margi': 3,
              'margn': 3, 'margni': 3}.get(o[0], 0)
    return c


# ---------------------------------------------------------------- Walsh fit and parity walks
def _chi(S, pts):
    if not S:
        return np.ones(len(pts))
    return np.prod(1 - 2 * pts[:, list(S)], axis=1)


_GC = {}


def _gray_cost(terms):
    key = frozenset(terms) if len(set(terms)) == len(terms) else None
    if key is not None and key in _GC:
        return _GC[key]
    r = _gray_cost0(terms)
    if key is not None:
        _GC[key] = r
    return r


def _gray_cost0(terms):
    ts = list(terms)
    if not ts:
        return 0, []
    if len(ts) <= 7:
        best = None
        for perm in itertools.permutations(range(len(ts))):
            cur = frozenset()
            c = 0
            for p in perm:
                c += len(cur ^ ts[p])
                cur = ts[p]
            c += len(cur)
            if best is None or c < best[0]:
                best = (c, [ts[p] for p in perm])
        return best
    return _tour(ts)


def _tour_heur(ts, nstart=None):
    nodes = [frozenset()] + list(ts)
    n = len(nodes)
    D = [[len(nodes[i] ^ nodes[j]) for j in range(n)] for i in range(n)]
    best = None
    starts = sorted(range(1, n), key=lambda k: (D[0][k], k))
    if nstart is not None:
        starts = starts[:nstart]
    for st in starts:
        order = [0, st]
        rem = set(range(1, n)) - {st}
        while rem:
            last = order[-1]
            j = min(rem, key=lambda k: (D[last][k], k))
            order.append(j)
            rem.remove(j)
        improved = True
        while improved:
            improved = False
            for i in range(1, n - 1):
                for k in range(i + 1, n):
                    a, b2 = order[i - 1], order[i]
                    c, d = order[k], order[(k + 1) % n]
                    if D[a][c] + D[b2][d] < D[a][b2] + D[c][d]:
                        order[i:k + 1] = order[i:k + 1][::-1]
                        improved = True
        c = sum(D[order[i]][order[(i + 1) % n]] for i in range(n))
        if best is None or c < best[0]:
            best = (c, [nodes[q] for q in order[1:]])
    return best


def _tour(ts, nstart=None, maxnodes=60000):
    """closed parity walk from the empty set through all terms: heuristic bound, then depth-first
    branch and bound (exact unless the node budget runs out)"""
    hb = _tour_heur(ts, nstart)
    nodes = [frozenset()] + [t for t in ts if t]
    n = len(nodes)
    if n <= 2:
        return hb
    D = [[len(nodes[i] ^ nodes[j]) for j in range(n)] for i in range(n)]
    nn = [sorted(range(n), key=lambda k: (D[i][k], k)) for i in range(n)]
    mind = [min(D[i][j] for j in range(n) if j != i) for i in range(n)]
    best = [hb[0], None]
    cnt = [0]
    vis = [False] * n
    vis[0] = True
    order = [0]

    def rec(cur, cost, rem_lb, left):
        cnt[0] += 1
        if cnt[0] > maxnodes:
            return
        if left == 0:
            c = cost + D[cur][0]
            if c < best[0]:
                best[0] = c
                best[1] = list(order)
            return
        for k in nn[cur]:
            if vis[k]:
                continue
            c = cost + D[cur][k]
            if c + (rem_lb - mind[k]) + mind[0] >= best[0]:
                continue
            vis[k] = True
            order.append(k)
            rec(k, c, rem_lb - mind[k], left - 1)
            order.pop()
            vis[k] = False
    rec(0, 0, sum(mind[1:]), n - 1)
    if best[1] is None:
        return hb
    out = [nodes[i] for i in best[1][1:]]
    if len(out) != len(ts):   # the empty term is visited at the start
        out = [frozenset()] + out if any(not t for t in ts) else out
    return best[0], out


def _tourcost(terms):
    ts = [frozenset(t) for t in terms]
    return _gray_cost(ts)[0] if len(ts) <= 7 else _tour(ts)[0]


def _omp_prune(rp, rv, allS, budget, gcost, swap_budget):
    cols = np.stack([_chi(S, rp) for S in allS], 1)

    def fits(sup):
        A = cols[:, sup]
        x, *_ = np.linalg.lstsq(A, rv, rcond=None)
        return np.max(np.abs(A @ x - rv)) < 1e-9, x
    sup = []
    r = rv.copy()
    while np.max(np.abs(r)) > 1e-9 and len(sup) < len(allS):
        sc = np.abs(cols.T @ r) - 1e-9 * np.array([len(S) for S in allS])
        sc[sup] = -1
        sup.append(int(np.argmax(sc)))
        ok, x = fits(sup)
        r = rv - cols[:, sup] @ x
    if np.max(np.abs(r)) > 1e-9:
        return None
    changed = True
    while changed:
        changed = False
        ok, x = fits(sup)
        for jj in np.argsort(np.abs(x)):
            j = sup[jj]
            t = [q for q in sup if q != j]
            if t and fits(t)[0]:
                sup = t
                changed = True
                break
    best = [sup]
    for size in range(1, len(sup)):
        nc = math.comb(len(allS), size)
        if nc > budget:
            break
        budget -= nc
        found = [list(sp) for sp in itertools.combinations(range(len(allS)), size) if fits(list(sp))[0]]
        if found:
            best = found
            break
    out = []
    for sp in best:
        sp = _swap_improve(sp, fits, allS, gcost, swap_budget)
        ok, x = fits(sp)
        out.append([(allS[j], xx) for j, xx in zip(sp, x) if abs(xx) > 1e-12])
    return out


def _swap_improve(sup, fits, allS, gcost, budget):
    cur = gcost(sup)
    improved = True
    while improved and budget > 0:
        improved = False
        for i in range(len(sup)):
            for j in range(len(allS)):
                if j in sup:
                    continue
                t = sup[:i] + [j] + sup[i + 1:]
                budget -= 1
                if budget <= 0:
                    return sup
                c = gcost(t)
                if c >= cur:
                    continue
                if fits(t)[0]:
                    sup, cur, improved = t, c, True
                    break
            if improved:
                break
    return sup


_WF = {}
_SWAP = [1500]   # swap budget of the support local search (lowered in the fallback search)


def walsh_fit(points, wires):
    key = (tuple(sorted((p, round(v, 12)) for p, v in points.items())), tuple(wires), _SWAP[0])
    if key not in _WF:
        _WF[key] = _walsh_fit(points, wires)
    return _WF[key]


def _walsh_fit(points, wires):
    pats = list(points)
    vals = np.array([points[p] for p in pats], float)
    if np.max(np.abs(vals)) < TOL:
        return []
    P = np.array(pats, int).reshape(len(pats), len(wires))
    keep = list(range(len(wires)))

    def consistent(cols):
        d = {}
        for row, v in zip(P[:, cols], vals):
            k = tuple(row)
            if k in d and abs(d[k] - v) > 1e-9:
                return False
            d[k] = v
        return True
    changed = True
    while changed:
        changed = False
        for c in sorted(keep, key=lambda c: -c):
            trial = [k for k in keep if k != c]
            if consistent(trial):
                keep = trial
                changed = True
                break
    K = keep
    d = {}
    for row, v in zip(P[:, K], vals):
        d[tuple(row)] = v
    rp = np.array(list(d), int).reshape(len(d), len(K))
    rv = np.array([d[q] for q in d])
    k = len(K)
    maxw = k if k <= 8 else 4
    allS = [S for r in range(maxw + 1) for S in itertools.combinations(range(k), r)]

    def gcost(sp):
        ts = [frozenset(K[i] for i in allS[j]) for j in sp]
        return _gray_cost(ts)[0] if len(ts) <= 7 else _tour_heur(ts, 2)[0]
    res = _omp_prune(rp, rv, allS, 3000 if k <= 4 else 300, gcost, _SWAP[0])
    if res is None:
        raise RuntimeError("walsh fit failed")
    cands = [[(frozenset(wires[K[i]] for i in S), xx) for S, xx in t] for t in res]
    return min(cands, key=lambda t: (_tourcost([S for S, _ in t]), len(t)))


def fit_signs(pts, rest, cand, maxs=2):
    """best Walsh support of the values pts, allowing a common sign factor Z_S0 (S0 among cand)."""
    best = None
    cw = [rest.index(c) for c in cand if c in rest]
    for k in range(0, maxs + 1):
        for S0 in itertools.combinations(cw, k):
            p2 = {z: (v * (-1) ** sum(z[i] for i in S0)) for z, v in pts.items()}
            terms = walsh_fit(p2, rest)
            S0w = frozenset(rest[i] for i in S0)
            tt = [(frozenset(S) ^ S0w, c) for S, c in terms]
            c = _tourcost([S for S, _ in tt])
            if best is None or (c, len(tt)) < (best[0], len(best[1])):
                best = (c, tt)
    return best


def mux_ops(target, axis, terms, scale):
    """exp(-i scale P_target sum_S c_S Z_S) by a CX parity walk (axis z -> rz, y -> ry)"""
    if not terms:
        return []
    tl = [t for t, _ in terms]
    coef = {t: c for t, c in terms}
    _, order = _gray_cost(tl)
    ops = []
    cur = frozenset()
    for S in order:
        for w in sorted(cur ^ S):
            ops.append(('cx', w, target))
        cur = S
        ops.append(('rz' if axis == 'z' else 'ry', 2 * scale * coef[S], target))
    for w in sorted(cur):
        ops.append(('cx', w, target))
    return ops


# ---------------------------------------------------------------- alignment of a frame
def _image(states, h, ops):
    m = len(states)
    psi = _Sp(np.array(states, np.int64), np.arange(m), np.ones(m, complex), m)
    for o in ops:
        _sim(psi, o)
    keep = np.abs(psi.v) > 1e-12
    rows, cols, vals = psi.r[keep], psi.c[keep], psi.v[keep]
    occ = np.unique(rows)
    Po = np.zeros((len(occ), m), complex)
    np.add.at(Po, (np.searchsorted(occ, rows), cols), vals)
    return occ, Po


def fit_fixed(pts, rest, support):
    """least-squares coefficients on a given Walsh support; None unless the fit is exact"""
    if not support:
        return None
    pp = np.array(list(pts), int).reshape(len(pts), len(rest))
    vals = np.array([pts[z] for z in pts])
    pos = {w: i for i, w in enumerate(rest)}
    if any(w not in pos for S in support for w in S):
        return None
    A = np.stack([_chi([pos[w] for w in S], pp) for S in support], 1)
    x, *_ = np.linalg.lstsq(A, vals, rcond=None)
    if np.max(np.abs(A @ x - vals)) > 1e-9:
        return None
    tt = [(frozenset(S), float(c)) for S, c in zip(support, x) if abs(c) > 1e-12]
    return _tourcost([S for S, _ in tt]), tt


def align(states, h, ops, nq, P, cand, maxs=2, support=None, strict=False):
    """if the frame ops make the generator X_P (x) D (uniform phase) on the image: (walk cost, terms, phase)"""
    occ, Po = _image(states, h, ops)
    m = len(states)
    PoH = Po @ h
    occset = {int(o): i for i, o in enumerate(occ)}
    bit = 1 << P
    w = {}
    for q, i in occset.items():
        row = Po[i]
        nzk = np.nonzero(np.abs(row) > 1e-12)[0]
        partner = q ^ bit
        pv = PoH[occset[partner]] if partner in occset else np.zeros(m, complex)
        ratios = pv[nzk] / row[nzk]
        v = ratios[0]
        if np.max(np.abs(ratios - v)) > 1e-9:
            return None
        zk = np.abs(row) <= 1e-12
        if np.any(np.abs(pv[zk]) > 1e-9):
            return None
        z = q & ~bit
        gg = v if not (q >> P) & 1 else np.conj(v)
        if z in w and abs(w[z] - gg) > 1e-9:
            return None
        w[z] = gg
    for q, i in occset.items():
        if (q ^ bit) not in occset and np.max(np.abs(PoH[i])) > 1e-9:
            return None
    vv = np.array([x for x in w.values() if abs(x) > 1e-9])
    if len(vv) == 0:
        return None
    ph = vv[np.argmax(np.abs(vv))]
    ph = ph / abs(ph)
    rr = {z: (x / ph) for z, x in w.items()}
    if max(abs(x.imag) for x in rr.values()) > 1e-9:
        return None
    rest = [q for q in range(nq) if q != P]
    pts = {tuple((z >> q) & 1 for q in rest): float(x.real) for z, x in rr.items()}
    if support is not None:
        r = fit_fixed(pts, rest, support)
        if r is not None:
            return r[0], r[1], ph
        if strict:
            return None
    c, tt = fit_signs(pts, rest, cand, maxs)
    return c, tt, ph


# ---------------------------------------------------------------- the class frame recipe
ONES = ('czLx', 'czLy', 'chyx', 'chxy')


def _clebsch(states, h, L, v, o):
    """angle a with Ry(a) mapping the L=1 bright vector of a k=2 end onto v=0 (None if no rotation)"""
    angs = []
    g = {}
    for i, s in enumerate(states):
        if not ((s >> L) & 1 and all((s >> w) & 1 for w in o)):
            continue
        for j, t in enumerate(states):
            if abs(h[i, j]) > 1e-9:
                key = (s & ~(1 << v), t)
                g.setdefault(key, [0j, 0j])[(s >> v) & 1] = h[i, j]
    for a0, a1 in g.values():
        ph = a0 if abs(a0) > 1e-9 else a1
        ph = ph / abs(ph)
        x0, x1 = (a0 / ph).real, (a1 / ph).real
        angs.append(-2 * math.atan2(x1, x0))
    if not angs:
        return None
    a0 = angs[0]
    for a in angs:
        if abs(math.remainder(a - a0, 2 * math.pi)) > 1e-7:
            raise RuntimeError("inconsistent Clebsch angle")
    return a0 if abs(math.remainder(a0, 4 * math.pi)) > 1e-12 else None


class Case:
    def __init__(self, n, roles, states, h):
        self.n = n
        self.states = [int(s) for s in states]
        self.h = np.asarray(h)
        r = roles
        self.L = r['link']
        self.vx = r['x']['vertex']
        self.vy = r['y']['vertex']
        self.xo = [w for w in r['x']['links'] if w != self.L]
        self.yo = [w for w in r['y']['links'] if w != self.L]
        self.btw = sorted(set(w for grp in r['between'] for w in grp))
        used = set([self.L, self.vx, self.vy] + self.xo + self.yo)
        self.pure = [w for w in self.btw if w not in used]
        self.ends = {}
        for E, o, v in (('x', self.xo, self.vx), ('y', self.yo, self.vy)):
            e = dict(o=o, v=v, ang=None)
            if len(o) == 2:
                e['ang'] = _clebsch(self.states, self.h, self.L, v, o)
            self.ends[E] = e

    def signature(self):
        return tuple((len(self.ends[E]['o']), self.ends[E]['ang'] is not None) for E in 'xy') + (len(self.pure),)

    def mode_options(self, pe):
        per = {}
        for E in 'xy':
            e = self.ends[E]
            if len(e['o']) < 2:
                per[E] = ['-']
            elif e['ang'] is not None:
                per[E] = ['anc']
            else:
                m = ['anc'] + ['xor:%d' % k for k in range(len(self.pure))]
                oth = 'y' if E == 'x' else 'x'
                if len(self.ends[oth]['o']) == 2:
                    m.append('xor:flag')
                if E == pe:
                    m.append('pp')
                per[E] = m
        out = []
        for mx in per['x']:
            for my in per['y']:
                if mx == 'xor:flag' and my != 'anc':
                    continue
                if my == 'xor:flag' and mx != 'anc':
                    continue
                out.append((mx, my))
        return out

    def frame(self, desc):
        """desc = (pe, (mx, my), cshift, gz, bell, t, p1, p2, mk, o, sub, perm) -> (ops, nq, cand) or None"""
        pe, fm, cshift, gz, bell, t, p1, p2, mk, orient, sub, perm = desc[:12]
        fs = desc[12] if len(desc) > 12 else 0
        fm = dict(zip('xy', fm))
        L = self.L
        ops = []
        nq = self.n
        flags = {}
        for E in 'xy':
            if fm[E] == 'anc':
                flags[E] = nq
                nq += 1
                ops.append(('rccx', self.ends[E]['o'][0], self.ends[E]['o'][1], flags[E]))
        for E in 'xy':
            e = self.ends[E]
            if e['ang'] is not None:
                if E not in flags:
                    return None
                ang = e['ang'] + 2 * math.pi * cshift
                g = flags[E]
                terms = [(frozenset(), ang / 4), (frozenset([L]), -ang / 4), (frozenset([g]), -ang / 4),
                         (frozenset([L, g]), ang / 4)]
                ops += mux_ops(e['v'], 'y', terms, 0.5)
        for E in 'xy':
            mm = fm[E]
            if mm.startswith('xor:'):
                if mm == 'xor:flag':
                    oth = 'y' if E == 'x' else 'x'
                    if oth not in flags:
                        return None
                    wt = flags[oth]
                else:
                    k = int(mm[4:])
                    if k >= len(self.pure):
                        return None
                    wt = self.pure[k]
                ops.append(('rccx', self.ends[E]['o'][0], self.ends[E]['o'][1], wt))
        q = {}
        for E in 'xy':
            o = self.ends[E]['o']
            if len(o) == 2:
                ops.append(('cx', o[0], o[1]))
                q[E] = o[1]
            else:
                q[E] = o[0]
        oth = 'y' if pe == 'x' else 'x'
        if fm[pe] == 'pp':
            # (-1)^(L o1 o2) as pi/4 phases on the parities L, L^o1, L^o2, L^o1^o2 visited by the
            # parity path; a free extra sign (-1)^(L f), f in {o1, o2, o1^o2}, adds pi/2 on L, L^f
            o1, o2 = self.ends[pe]['o']
            m = [1, -1, -1, 1]
            if fs:
                if fs > 3:
                    return None
                m[0] += 2
                m[fs] -= 2
            ops += [('ph', m[0] % 8, L), ('cx', o1, L), ('ph', m[1] % 8, L), ('cx', o2, L),
                    ('ph', m[2] % 8, L), ('cx', o1, L), ('ph', m[3] % 8, L)]
            ops = [o for o in ops if not (o[0] == 'ph' and o[1] == 0)]
        else:
            if fs > 1:
                return None
            if fs:
                ops.append(('s', L))
            ops.append(('cx', q[pe], L))
            if fs:
                ops.append(('sdg', L))
        ops.append(('cx', q[pe], q[oth]))
        M = q[oth]
        vx, vy = self.vx, self.vy
        if gz & 1:
            ops.append(('z', vx))
        if gz & 2:
            ops.append(('z', vy))
        p, qq = (vx, vy) if bell == 0 else (vy, vx)
        ops += [('cx', p, qq), ('ch', qq, p)]
        tw = vx if t == 'x' else vy
        X = [('x', c) for c, pol in ((L, p1), (M, p2)) if not pol]
        G = [(mk, L, M, tw)] if orient == 0 else [(mk, M, L, tw)]
        Mg = X + G + X
        onesd = {'czLx': [('cz', L, vx)], 'czLy': [('cz', L, vy)], 'chyx': [('ch', vy, vx)], 'chxy': [('ch', vx, vy)]}
        items = [onesd[ONES[i]] for i in sub] + [Mg]
        for i in perm:
            ops += items[i]
        cand = sorted(set(self.btw + list(flags.values()) + self.xo + self.yo))
        return ops, nq, cand

    def labels(self, nq):
        lab = {self.L: 'L', self.vx: 'vx', self.vy: 'vy'}
        for i, w in enumerate(self.xo):
            lab.setdefault(w, 'xo%d' % i)
        for i, w in enumerate(self.yo):
            lab.setdefault(w, 'yo%d' % i)
        for i, w in enumerate(self.pure):
            lab.setdefault(w, 'b%d' % i)
        for k, w in enumerate(range(self.n, nq)):
            lab[w] = 'a%d' % k
        return lab

    def evaluate(self, desc, maxs=2, support_labels=None, strict=False):
        fr = self.frame(desc)
        if fr is None:
            return None
        ops, nq, cand = fr
        support = None
        if support_labels is not None:
            inv = {v: k for k, v in self.labels(nq).items()}
            try:
                support = [frozenset(inv[x] for x in S) for S in support_labels]
            except KeyError:
                if strict:
                    return None
                support = None
        a = align(self.states, self.h, ops, nq, self.L, cand, maxs, support, strict)
        if a is None:
            return None
        walk, terms, ph = a
        return (2 * _cx_cost(ops) + walk, len(terms)), ops, nq, terms, ph

    def descs(self, maxk=2):
        for pe in 'xy':
            for fm in self.mode_options(pe):
                csh = (0, 1, -1) if any(self.ends[E]['ang'] is not None for E in 'xy') else (0,)
                for cshift in csh:
                    for gz in range(4):
                        for bell in range(2):
                            for t in 'xy':
                                for p1 in (0, 1):
                                    for p2 in (0, 1):
                                        for mk in ('marg', 'margn'):
                                            for orient in (0, 1):
                                                for k in range(0, maxk + 1):
                                                    for sub in itertools.permutations(range(len(ONES)), k):
                                                        for perm in itertools.permutations(range(k + 1)):
                                                            yield (pe, fm, cshift, gz, bell, t, p1, p2, mk, orient,
                                                                   sub, perm)


# ---------------------------------------------------------------- emission
def _rz_emit(b, a, q):
    k = a / (math.pi / 4)
    if abs(k - round(k)) < 1e-12:
        k = int(round(k)) % 8
        seq = {0: [], 1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}[k]
        for g in seq:
            getattr(b, g)(q)
    else:
        b.rz(a, q)


def _ph_emit(b, k, q):
    for g in {0: [], 1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}[k % 8]:
        getattr(b, g)(q)


def _lower(ops):
    out = []
    for o in ops:
        if o[0] in ('marg', 'margi', 'margn', 'margni'):
            out += _expand(o)
        else:
            out.append(o)
    return out


def _emit(b, ops):
    for o in _lower(ops):
        nm = o[0]
        if nm == 'ry':
            q = o[2]
            b.sdg(q)
            b.h(q)
            _rz_emit(b, o[1], q)
            b.h(q)
            b.s(q)
        elif nm == 'rz':
            _rz_emit(b, o[1], o[2])
        elif nm == 'ph':
            _ph_emit(b, o[1], o[2])
        elif nm in ('cx', 'ch', 'cz'):
            getattr(b, nm)(o[1], o[2])
        elif nm in ('ccx', 'rccx'):
            getattr(b, nm)(o[1], o[2], o[3])
        else:
            getattr(b, nm)(o[1])


def rotation_ops(L, terms, ph, theta):
    f = math.atan2(ph.imag, ph.real)
    body = [('rz', -f, L)] if abs(f) > 1e-12 else []
    body += [('h', L)]
    body += mux_ops(L, 'z', terms, theta)
    body += [('h', L)]
    body += [('rz', f, L)] if abs(f) > 1e-12 else []
    return body


def full_ops(F, R):
    return F + R + _invert(F)


def check_exact(case, ops, nq, theta):
    """max deviation from exp(-i theta h) on the code states, up to one global phase (and clean ancillas)"""
    st = case.states
    m = len(st)
    psi = _Sp(np.array(st, np.int64), np.arange(m), np.ones(m, complex), m)
    for o in _lower(ops):
        _sim(psi, o)
    keep = np.abs(psi.v) > 1e-14
    rows, cols, vals = psi.r[keep], psi.c[keep], psi.v[keep]
    idx = {s: i for i, s in enumerate(st)}
    U = np.zeros((m, m), complex)
    leak = 0.0
    for r_, c_, v_ in zip(rows, cols, vals):
        if int(r_) in idx:
            U[idx[int(r_)], c_] += v_
        else:
            leak = max(leak, abs(v_))
    w, V = np.linalg.eigh(case.h)
    T = (V * np.exp(-1j * theta * w)) @ V.conj().T
    k = np.argmax(np.abs(T))
    ph = U.flat[k] / T.flat[k]
    ph = ph / abs(ph)
    return max(np.max(np.abs(U - ph * T)), leak)


_CL = {'h': np.array([[1, 1], [1, -1]], complex) / math.sqrt(2), 's': np.diag([1, 1j]), 'sdg': np.diag([1, -1j]),
       'z': np.diag([1, -1]).astype(complex), 'x': np.array([[0, 1], [1, 0]], complex)}


def _key(U):
    k = np.argmax(np.abs(U.ravel()) > 1e-9)
    ph = U.ravel()[k] / abs(U.ravel()[k])
    V = U / ph
    return tuple(np.round(V.ravel().real, 6)) + tuple(np.round(V.ravel().imag, 6))

def _table():
    tab = {_key(np.eye(2, dtype=complex)): ()}
    frontier = [((), np.eye(2, dtype=complex))]
    while frontier:
        nf = []
        for w, U in frontier:
            for g in ('h', 's', 'sdg', 'z', 'x'):
                V = _CL[g] @ U
                k = _key(V)
                if k not in tab:
                    tab[k] = w + (g,)
                    nf.append((w + (g,), V))
        frontier = nf
    return tab

_TAB = _table()

def basic(ops):
    """my op list -> basic gate list; Ry chains in the Y frame V'^dag Ry V' = Rz with V' = H Sdg H"""
    out = []
    frame = set()
    def close(w):
        if w in frame:
            out.extend([('h', w), ('sdg', w), ('h', w)])
            frame.discard(w)
    for o in _lower(ops):
        nm = o[0]
        if nm == 'ry':
            t = o[2]
            if t not in frame:
                out.extend([('h', t), ('s', t), ('h', t)])
                frame.add(t)
            a = o[1]
            if _SHIFT[0] and abs(abs(a) - math.pi / 6) < 1e-12:
                # Clebsch rz(+-pi/6) = rz(-+pi/12) . T^(+-1): the pi/12 class is cheaper at eps (angle-independent)
                sg = 1 if a > 0 else -1
                out.append(('rz', a - sg * math.pi / 4, t))
                out.append(('t' if sg > 0 else 'tdg', t))
            else:
                out.append(('rz', a, t))
            continue
        if nm == 'cx':
            close(o[1])
            out.append(o)       # target may stay in the frame (V'^dag X V' = X)
            continue
        ws = [x for x in o[1:] if isinstance(x, (int, np.integer))] if nm not in ('rz', 'ph') else [o[2]]
        for w in ws:
            close(w)
        out.append(o)
    for w in sorted(frame):
        close(w)
    # normalise single-qubit diagonals: rz with pi/4 multiples, ph
    res = []
    for o in out:
        if o[0] == 'rz':
            k = o[1] / (math.pi / 4)
            if abs(k - round(k)) < 1e-12:
                res += [(g, o[2]) for g in _PH[int(round(k)) % 8]]
            else:
                res.append(o)
        elif o[0] == 'ph':
            res += [(g, o[2]) for g in _PH[o[1] % 8]]
        else:
            res.append(o)
    return peep(res)

_PH = {0: [], 1: ['t'], 2: ['s'], 3: ['s', 't'], 4: ['z'], 5: ['z', 't'], 6: ['sdg'], 7: ['tdg']}

def peep(ops):
    out = []
    pend = {}
    def flush(w):
        seq = pend.pop(w, [])
        if not seq:
            return
        U = np.eye(2, dtype=complex)
        for g in seq:
            U = _CL[g] @ U
        word = _TAB[_key(U)]
        out.extend([(g, w) for g in word])
    for o in ops:
        if o[0] in _CL:
            pend.setdefault(o[1], []).append(o[0])
            continue
        ws = [o[2]] if o[0] == 'rz' else [x for x in o[1:]]
        for w in ws:
            flush(w)
        out.append(o)
    for w in list(pend):
        flush(w)
    return out




# ---------------------------------------------------------------- Z/2^k modules
INV8 = {1: 1, 3: 3, 5: 5, 7: 7}


def v2(a):
    a %= 8
    if a == 0:
        return 3
    k = 0
    while a % 2 == 0:
        a //= 2
        k += 1
    return k


def v2k(a, k):
    M = 1 << k
    a %= M
    if a == 0:
        return k
    j = 0
    while a % 2 == 0:
        a //= 2
        j += 1
    return j


def inv_odd(u, M):
    return pow(int(u), -1, M)


class Mod8:
    """span over Z/2^k of generator vectors (rows of G); tracks coefficients"""

    def __init__(self, G, k=3, track=True):
        self.k = k
        self.M = 1 << k
        G = np.asarray(G, np.int64) % self.M
        self.K, self.m = G.shape
        self.basis = {}   # pivot -> (vec, coef)
        queue = [(G[k].copy(), np.eye(self.K, dtype=np.int64)[k]) for k in range(self.K)]
        while queue:
            v, c = queue.pop()
            self._insert(v, c, queue)

    def _insert(self, v, c, queue):
        while True:
            nz = np.nonzero(v)[0]
            if len(nz) == 0:
                return
            i = int(nz[0])
            M, k = self.M, self.k
            a = v2k(int(v[i]), k)
            u = (int(v[i]) >> a) % M
            ui = inv_odd(u, M)
            v = (v * ui) % M
            c = (c * ui) % M
            if i not in self.basis:
                self.basis[i] = (v, c)
                if a > 0:
                    queue.append(((v << (k - a)) % M, (c << (k - a)) % M))
                return
            b, bc = self.basis[i]
            bb = v2k(int(b[i]), k)
            if a >= bb:
                f = 1 << (a - bb)
                v = (v - f * b) % M
                c = (c - f * bc) % M
            else:
                self.basis[i] = (v, c)
                if a > 0:
                    queue.append(((v << (k - a)) % M, (c << (k - a)) % M))
                v, c = b, bc

    def solve(self, t):
        """coefficients x (Z/8^K) with x G = t, or None"""
        M, k = self.M, self.k
        t = np.asarray(t, np.int64) % M
        x = np.zeros(self.K, np.int64)
        for i in sorted(self.basis):
            if t[i] == 0:
                continue
            b, bc = self.basis[i]
            bb = v2k(int(b[i]), k)
            a = v2k(int(t[i]), k)
            if a < bb:
                return None
            f = (int(t[i]) >> bb) % M
            t = (t - f * b) % M
            x = (x + f * bc) % M
        if np.any(t):
            return None
        return x


def f2_solve(G, t):
    """GF(2): x with x G = t (G rows 0/1), minimal-ish weight via elimination; None if not in span"""
    G = np.asarray(G, np.uint8) % 2
    t = np.asarray(t, np.uint8) % 2
    K, m = G.shape
    rows = [(G[k].copy(), np.eye(K, dtype=np.uint8)[k]) for k in range(K)]
    piv = {}
    for v, c in rows:
        for i, (b, bc) in sorted(piv.items()):
            if v[i]:
                v ^= b
                c ^= bc
        nz = np.nonzero(v)[0]
        if len(nz) == 0:
            continue
        i = int(nz[0])
        for j, (b, bc) in list(piv.items()):
            if b[i]:
                piv[j] = (b ^ v, bc ^ c)
        piv[i] = (v, c)
    x = np.zeros(K, np.uint8)
    for i, (b, bc) in sorted(piv.items()):
        if t[i]:
            t = t ^ b
            x ^= bc
    if np.any(t):
        return None
    return x


# ------------------------------------------------------------ open path
def open_path(ts, E0, maxnodes=200000):
    """walk from {} through all terms ts (list of frozensets), ending next to some r in E0;
    returns (cost, order(list of indices), r)"""
    n = len(ts)
    if n == 0:
        return 0, [], frozenset()
    nodes = [frozenset()] + list(ts)
    N = n + 1
    Dm = [[len(nodes[i] ^ nodes[j]) for j in range(N)] for i in range(N)]
    endc = [min(len(nodes[i] ^ r) for r in E0) for i in range(N)]
    nn = [sorted(range(1, N), key=lambda k: (Dm[i][k], k)) for i in range(N)]
    minin = [min(Dm[j][k] for j in range(N) if j != k) for k in range(N)]
    minend = min(endc[1:])
    # greedy upper bound
    best = [None, None]
    for st in range(1, N):
        order = [st]
        rem = set(range(1, N)) - {st}
        c = Dm[0][st]
        while rem:
            j = min(rem, key=lambda k: (Dm[order[-1]][k], k))
            c += Dm[order[-1]][j]
            order.append(j)
            rem.remove(j)
        c += endc[order[-1]]
        if best[0] is None or c < best[0]:
            best = [c, order]
    cnt = [0]
    vis = [False] * N
    order = []

    def rec(cur, cost, lb_rem, left):
        cnt[0] += 1
        if cnt[0] > maxnodes:
            return
        if left == 0:
            c = cost + endc[cur]
            if c < best[0]:
                best[0] = c
                best[1] = list(order)
            return
        for k in nn[cur]:
            if vis[k]:
                continue
            c = cost + Dm[cur][k]
            if c + (lb_rem - minin[k]) + (minend if left > 1 else endc[k]) >= best[0]:
                continue
            vis[k] = True
            order.append(k)
            rec(k, c, lb_rem - minin[k], left - 1)
            order.pop()
            vis[k] = False
    rec(0, 0, sum(minin[1:]), n)
    od = best[1]
    last = nodes[od[-1]]
    r = min(E0, key=lambda r: (len(last ^ r), len(r)))
    return best[0], [i - 1 for i in od], r


_OPC = {}


def open_cost(ts, E0):
    key = (frozenset(ts), E0)
    if len(set(ts)) != len(ts):
        return open_path(ts, E0)[0]
    if key not in _OPC:
        _OPC[key] = open_path(ts, E0, _NODES[0])[0]
    return _OPC[key]


_NODES = [0]


# ------------------------------------------------------------ Walsh fit with open-path objective
_WF2 = {}


def walsh_fit2(points, wires, E0, swap=1500, budget_small=3000, budget_big=300):
    key = (tuple(sorted((p, round(v, 12)) for p, v in points.items())), tuple(wires), E0, swap)
    if key in _WF2:
        return _WF2[key]
    pats = list(points)
    vals = np.array([points[p] for p in pats], float)
    if np.max(np.abs(vals)) < TOL:
        _WF2[key] = []
        return []
    P = np.array(pats, int).reshape(len(pats), len(wires))
    keep = list(range(len(wires)))

    def consistent(cols):
        d = {}
        for row, v in zip(P[:, cols], vals):
            k = tuple(row)
            if k in d and abs(d[k] - v) > 1e-9:
                return False
            d[k] = v
        return True
    changed = True
    while changed:
        changed = False
        for c in sorted(keep, key=lambda c: -c):
            trial = [k for k in keep if k != c]
            if consistent(trial):
                keep = trial
                changed = True
                break
    K = keep
    d = {}
    for row, v in zip(P[:, K], vals):
        d[tuple(row)] = v
    rp = np.array(list(d), int).reshape(len(d), len(K))
    rv = np.array([d[q] for q in d])
    k = len(K)
    maxw = k if k <= 8 else 4
    allS = [S for r in range(maxw + 1) for S in itertools.combinations(range(k), r)]

    def gcost(sp):
        ts = [frozenset(wires[K[i]] for i in allS[j]) for j in sp]
        return open_cost(ts, E0)
    res = _omp_prune(rp, rv, allS, budget_small if k <= 4 else budget_big, gcost, swap)
    if res is None:
        raise RuntimeError("walsh fit failed")
    cands = [[(frozenset(wires[K[i]] for i in S), xx) for S, xx in t] for t in res]
    out = min(cands, key=lambda t: (open_path([S for S, _ in t], E0)[0], len(t), _tscore(t)))
    _WF2[key] = out
    return out


def fit_signs2(pts, rest, cand, E0, maxs=1, **kw):
    best = None
    cw = [rest.index(c) for c in cand if c in rest]
    for k in range(0, maxs + 1):
        for S0 in itertools.combinations(cw, k):
            p2 = {z: (v * (-1) ** sum(z[i] for i in S0)) for z, v in pts.items()}
            terms = walsh_fit2(p2, rest, E0, **kw)
            S0w = frozenset(rest[i] for i in S0)
            tt = [(frozenset(S) ^ S0w, c) for S, c in terms]
            c = open_path([S for S, _ in tt], E0)[0]
            if best is None or (c, len(tt), _tscore(tt)) < (best[0], len(best[1]), _tscore(best[1])):
                best = (c, tt)
    return best


_TS = [None]


def _tscore(tt):
    """optional tie-break among equal-cost supports (None in the program: no preference)"""
    return 0 if _TS[0] is None else _TS[0](tt)


def fit_fixed2(pts, rest, support):
    if not support:
        return None
    pp = np.array(list(pts), int).reshape(len(pts), len(rest))
    vals = np.array([pts[z] for z in pts])
    pos = {w: i for i, w in enumerate(rest)}
    if any(w not in pos for S in support for w in S):
        return None
    A = np.stack([_chi([pos[w] for w in S], pp) for S in support], 1)
    x, *_ = np.linalg.lstsq(A, vals, rcond=None)
    if np.max(np.abs(A @ x - vals)) > 1e-9:
        return None
    return [(frozenset(S), float(c)) for S, c in zip(support, x) if abs(c) > 1e-12]


# ------------------------------------------------------------ frame analysis
def strip_phases(ops, L):
    return [o for o in ops if o[0] not in ('ph',) and not (o[0] in ('s', 'sdg') and o[1] == L)]


class FrameInfo:
    def __init__(self, case, F, nq):
        self.case = case
        self.F = F
        self.nq = nq
        st = case.states
        m = len(st)
        self.m = m
        low = _lower(F)
        self.low = low
        psi = _Sp(np.array(st, np.int64), np.arange(m), np.ones(m, complex), m)
        vecs = {}

        def snap(pos):
            keep = np.abs(psi.v) > 1e-12
            r, c = psi.r[keep], psi.c[keep]
            for w in range(nq):
                b = (r >> w) & 1
                mn = np.full(m, 2)
                mx = np.full(m, -1)
                np.minimum.at(mn, c, b)
                np.maximum.at(mx, c, b)
                if np.all(mn == mx) and np.any(mn):
                    vecs.setdefault(tuple(int(z) for z in mn), []).append((pos, w))
        snap(0)
        for i, o in enumerate(low):
            _sim(psi, o)
            snap(i + 1)
        keep = np.abs(psi.v) > 1e-12
        self.rows, self.cols, self.vals = psi.r[keep], psi.c[keep], psi.v[keep]
        self.vecs = list(vecs)
        self.pos = [vecs[v] for v in self.vecs]
        G = np.array([list(v) for v in self.vecs] + [[1] * m], np.int64)
        self.G = G
        self.md = Mod8(G)
        occ = np.unique(self.rows)
        Po = np.zeros((len(occ), m), complex)
        np.add.at(Po, (np.searchsorted(occ, self.rows), self.cols), self.vals)
        self.occ, self.Po = occ, Po

    def gvec(self, rmask):
        L = self.case.L
        rows, cols = self.rows, self.cols
        par = np.zeros(len(rows), np.int64)
        x = rows & rmask
        while np.any(x):
            par ^= x & 1
            x >>= 1
        val = ((rows >> L) & 1) & par
        m = self.m
        mn = np.full(m, 2)
        mx = np.full(m, -1)
        np.minimum.at(mn, cols, val)
        np.maximum.at(mx, cols, val)
        if np.any(mn != mx):
            return None
        return mn

    def endset(self, maxw=None):
        """absorbable end masks r (frozensets of wires) with solution vectors y (yG = 4 g_r)"""
        L = self.case.L
        rest = [q for q in range(self.nq) if q != L]
        out = {frozenset(): np.zeros(self.G.shape[0], np.int64)}
        # E is a group: find a basis by scanning single wires and pairs is not enough; scan all masks
        for bits in range(1, 1 << len(rest)):
            ws = [rest[i] for i in range(len(rest)) if bits >> i & 1]
            if maxw is not None and len(ws) > maxw:
                continue
            rm = sum(1 << w for w in ws)
            g = self.gvec(rm)
            if g is None:
                continue
            y = self.md.solve(4 * g)
            if y is not None:
                out[frozenset(ws)] = y
        return out

    def sign_group(self):
        """F2 basis of generator sign patterns over the edges of h with Z/8 coefficient vectors x (xG = lambda)"""
        h = self.case.h
        I, J = np.nonzero(np.abs(np.triu(h, 1)) > 1e-12)
        self.I, self.J = I, J
        G = self.G
        K = G.shape[0]
        PG = (G[:, I] - G[:, J]) % 8
        ne = PG.shape[1]
        aug = np.concatenate([PG % 4, np.eye(K, dtype=np.int64)], 1)
        m4 = Mod8(aug, 2)
        gens = []
        for i, (b, bc) in m4.basis.items():
            if i >= ne:
                x = b[ne:] % 8
                s = ((x @ PG) % 8) // 4
                gens.append((s % 2, x))
        for j in range(K):
            x = np.zeros(K, np.int64)
            x[j] = 4
            gens.append((PG[j] % 2, x))
        # F2 echelon on s
        basis = []
        for s, x in gens:
            s = s.astype(np.uint8).copy()
            x = x.copy()
            for bs, bx, p in basis:
                if s[p]:
                    s ^= bs
                    x = (x + bx) % 8
            nz = np.nonzero(s)[0]
            if len(nz) == 0:
                continue
            basis.append((s, x, int(nz[0])))
        # kernel (lambda with zero pair differences) for later T minimisation
        aug8 = np.concatenate([PG, np.eye(K, dtype=np.int64)], 1)
        m8 = Mod8(aug8, 3)
        self.kerP = [b[ne:] % 8 for i, (b, bc) in m8.basis.items() if i >= ne]
        return basis

    def kerG(self):
        G = self.G
        K, m = G.shape
        aug = np.concatenate([G % 8, np.eye(K, dtype=np.int64)], 1)
        md = Mod8(aug, 3)
        return [b[m:] % 8 for i, (b, bc) in md.basis.items() if i >= m]

    def aligned(self, sgn, cand):
        """generator h with edge signs sgn: pivot form? -> (pts, rest, ph) or None"""
        case = self.case
        h = case.h.copy()
        I, J = self.I, self.J
        f = np.where(sgn > 0, -1.0, 1.0)
        h[I, J] *= f
        h[J, I] *= f
        Po, occ = self.Po, self.occ
        m = self.m
        P = case.L
        PoH = Po @ h
        occset = {int(o): i for i, o in enumerate(occ)}
        bit = 1 << P
        w = {}
        for q, i in occset.items():
            row = Po[i]
            nzk = np.nonzero(np.abs(row) > 1e-12)[0]
            partner = q ^ bit
            pv = PoH[occset[partner]] if partner in occset else np.zeros(m, complex)
            ratios = pv[nzk] / row[nzk]
            v = ratios[0]
            if np.max(np.abs(ratios - v)) > 1e-9:
                return None
            zk = np.abs(row) <= 1e-12
            if np.any(np.abs(pv[zk]) > 1e-9):
                return None
            z = q & ~bit
            gg = v if not (q >> P) & 1 else np.conj(v)
            if z in w and abs(w[z] - gg) > 1e-9:
                return None
            w[z] = gg
        for q, i in occset.items():
            if (q ^ bit) not in occset and np.max(np.abs(PoH[i])) > 1e-9:
                return None
        vv = np.array([x for x in w.values() if abs(x) > 1e-9])
        if len(vv) == 0:
            return None
        ph = vv[np.argmax(np.abs(vv))]
        ph = ph / abs(ph)
        rr = {z: (x / ph) for z, x in w.items()}
        if max(abs(x.imag) for x in rr.values()) > 1e-9:
            return None
        rest = [q for q in range(self.nq) if q != P]
        pts = {tuple((z >> q) & 1 for q in rest): float(x.real) for z, x in rr.items()}
        return pts, rest, ph, h


def min_odd(xin, xout_base, kerP, kerG, limit=14):
    """choose n1 in kerP, n2 in kerG (Z/8) to minimise odd(xin+n1)+odd(xin+n1+xout_base-xin+n2)"""
    a = xin % 2
    b = xout_base % 2
    gens = [(k % 2, None) for k in kerP] + [(None, k % 2) for k in kerG]
    best = (int(a.sum() + b.sum()), [])
    if len(gens) > limit:
        gens = gens[:limit]
    for mask in range(1, 1 << len(gens)):
        aa = a.copy()
        bb = b.copy()
        for i in range(len(gens)):
            if mask >> i & 1:
                g1, g2 = gens[i]
                if g1 is not None:
                    aa ^= g1
                    bb ^= g1
                else:
                    bb ^= g2
        c = int(aa.sum() + bb.sum())
        if c < best[0]:
            best = (c, [i for i in range(len(gens)) if mask >> i & 1])
    return best


# desc = (pe, (mx, my), cshift, bell, t, p1, p2, mk, orient, sub, perm, mo, qo)


def frame2(self, desc):
    pe, fm, cshift, bell, t, p1, p2, mk, orient, sub, perm, mo, qo = desc[:13]
    cm = desc[13] if len(desc) > 13 else 0
    gz = desc[14] if len(desc) > 14 else 0
    fm = dict(zip('xy', fm))
    L = self.L
    ops = []
    nq = self.n
    flags = {}
    for E in 'xy':
        if fm[E] == 'anc':
            flags[E] = nq
            nq += 1
            ops.append(('rccx', self.ends[E]['o'][0], self.ends[E]['o'][1], flags[E]))
    for E in 'xy':
        e = self.ends[E]
        if e['ang'] is not None:
            if E not in flags:
                return None
            ang = e['ang'] + 2 * math.pi * cshift
            g = flags[E]
            v = e['v']
            c0, cL, cg, cLg = ang / 4, -ang / 4, -ang / 4, ang / 4
            if cm == 0:
                terms = [(frozenset(), c0), (frozenset([L]), cL), (frozenset([g]), cg), (frozenset([L, g]), cLg)]
                ops += mux_ops(v, 'y', terms, 0.5)
            elif cm == 1:   # open at the end: residual v ^= g
                ops += [('ry', c0, v), ('cx', L, v), ('ry', cL, v), ('cx', g, v), ('ry', cLg, v), ('cx', L, v),
                        ('ry', cg, v)]
            elif cm == 2:   # open at the end: residual v ^= L
                ops += [('ry', c0, v), ('cx', g, v), ('ry', cg, v), ('cx', L, v), ('ry', cLg, v), ('cx', g, v),
                        ('ry', cL, v)]
            elif cm == 3:   # open at the start (v ^= g before)
                ops += [('ry', cg, v), ('cx', L, v), ('ry', cLg, v), ('cx', g, v), ('ry', cL, v), ('cx', L, v),
                        ('ry', c0, v)]
            elif cm == 4:   # open at the start (v ^= L before)
                ops += [('ry', cL, v), ('cx', g, v), ('ry', cLg, v), ('cx', L, v), ('ry', cg, v), ('cx', g, v),
                        ('ry', c0, v)]
            else:
                return None
    for E in 'xy':
        mm = fm[E]
        if mm.startswith('xor:'):
            if mm == 'xor:flag':
                oth = 'y' if E == 'x' else 'x'
                if oth not in flags:
                    return None
                wt = flags[oth]
            else:
                k = int(mm[4:])
                if k >= len(self.pure):
                    return None
                wt = self.pure[k]
            ops.append(('rccx', self.ends[E]['o'][0], self.ends[E]['o'][1], wt))
    q = {}
    for i, E in enumerate('xy'):
        o = self.ends[E]['o']
        if len(o) == 2:
            a, b = (o[0], o[1]) if not (qo >> i) & 1 else (o[1], o[0])
            ops.append(('cx', a, b))
            q[E] = b
        else:
            q[E] = o[0]
    oth = 'y' if pe == 'x' else 'x'
    if fm[pe] == 'pp':
        o = self.ends[pe]['o']
        a = o[0] if q[pe] == o[1] else o[1]     # the untouched link
        ops += [('cx', a, L), ('cx', q[pe], L), ('cx', a, L)]
    else:
        ops.append(('cx', q[pe], L))
    if mo == 0:
        ops.append(('cx', q[pe], q[oth]))
        M = q[oth]
    else:
        ops.append(('cx', q[oth], q[pe]))
        M = q[pe]
    vx, vy = self.vx, self.vy
    # Z gauges on vertex wires that the Clebsch rotation left in superposition (not a frame phase)
    if gz & 1:
        ops.append(('z', vx))
    if gz & 2:
        ops.append(('z', vy))
    p, qq = (vx, vy) if bell == 0 else (vy, vx)
    ops += [('cx', p, qq), ('ch', qq, p)]
    tw = vx if t == 'x' else vy
    X = [('x', c) for c, pol in ((L, p1), (M, p2)) if not pol]
    G = [(mk, L, M, tw)] if orient == 0 else [(mk, M, L, tw)]
    Mg = X + G + X
    onesd = {'czLx': [('cz', L, vx)], 'czLy': [('cz', L, vy)], 'chyx': [('ch', vy, vx)], 'chxy': [('ch', vx, vy)]}
    items = [onesd[ONES[i]] for i in sub] + [Mg]
    for i in perm:
        ops += items[i]
    cand = sorted(set(self.btw + list(flags.values()) + self.xo + self.yo))
    return ops, nq, cand


def end_modes(case, E, pe):
    e = case.ends[E]
    if len(e['o']) < 2:
        return ['-']
    if e['ang'] is not None:
        return ['anc']
    if E == pe:
        return ['pp', 'anc'] + ['xor:%d' % k for k in range(len(case.pure))]
    return ['anc'] + ['xor:%d' % k for k in range(len(case.pure))]


def rule_descs(case, wide=False):
    three = [E for E in 'xy' if len(case.ends[E]['o']) == 2]
    # pivot: a flag-free 3-valent end, else a 2-valent end facing a 3-valent end, else x
    pes = sorted('xy', key=lambda E: (not (E in three and case.ends[E]['ang'] is None),
                                      not (E not in three and len(three) == 1), E))
    tails = [((0, 2), (0, 2, 1)), ((0, 2), (2, 0, 1)), ((1, 3), (0, 2, 1)), ((0, 3), (0, 2, 1)),
             ((1, 2), (0, 2, 1))] if three else [((), (0,))]
    csh = (0, 1) if any(case.ends[E]['ang'] is not None for E in 'xy') else (0,)
    gzs = [g for g in range(4) if all(case.ends[E]['ang'] is not None for E, b in (('x', 1), ('y', 2)) if g & b)]
    qos = [q for q in range(4) if not (q & 1 and 'x' not in three) and not (q & 2 and 'y' not in three)]
    for cshift in csh:
        for pe in pes:
            for mx in end_modes(case, 'x', pe):
                for my in end_modes(case, 'y', pe):
                    for sub, perm in tails:
                        for qo in qos:
                            for mo in ((1, 0) if pe == 'x' else (0, 1)):   # M on the x-end wire first
                                for gz in gzs:
                                    yield (pe, (mx, my), cshift, 0, 'y', 0, 0, 'marg', 0, sub, perm, mo, qo, 0, gz)


# ---------------------------------------------------------------- plan: frame + sign + support + open end
def _depth(gl):
    lev = {}
    d = 0
    for o in gl:
        nm = o[0]
        if nm == 'rz':
            ws = [o[2]]
            seq = [ws]
        elif nm == 'cz':
            seq = [[o[2]], [o[1], o[2]], [o[2]]]
        elif nm == 'ch':
            seq = [[o[2]]] * 3 + [[o[1], o[2]]] + [[o[2]]] * 3
        elif nm == 'rccx':
            a, b2, t = o[1], o[2], o[3]
            seq = [[t], [t], [b2, t], [t], [a, t], [t], [b2, t], [t], [t]]
        else:
            seq = [list(o[1:])]
        for ws in seq:
            lv = max(lev.get(w, 0) for w in ws) + 1
            for w in ws:
                lev[w] = lv
            d = max(d, lv)
    return d


class Plan:
    pass


def _sigma(basis, mask, ne, K):
    s = np.zeros(ne, np.uint8)
    x = np.zeros(K, np.int64)
    for i in range(len(basis)):
        if mask >> i & 1:
            s ^= basis[i][0]
            x = (x + basis[i][1]) % 8
    return s, x


def plan_frame(case, desc, support_labels=None, swap=300, maxs=1, mask_pref=None, fast=0):
    """evaluate a frame desc: returns the best Plan (cost key (cx, nterms)) or None"""
    r = frame2(case, desc)
    if r is None:
        return None
    F, nq, cand = r
    fi = FrameInfo(case, F, nq)
    basis = fi.sign_group()
    dim = len(basis)
    ne = len(fi.I)
    K = fi.G.shape[0]
    support = None
    if support_labels is not None:
        inv = {v: k for k, v in case.labels(nq).items()}
        try:
            support = [frozenset(inv[x] for x in S) for S in support_labels]
        except KeyError:
            return None
    al = []
    seen = set()
    masks = list(range(1 << dim))
    if mask_pref is not None and mask_pref < (1 << dim):
        masks = [mask_pref] + [q for q in masks if q != mask_pref]
    for mask in masks:
        s, x = _sigma(basis, mask, ne, K)
        a = fi.aligned(s, cand)
        if a is None:
            continue
        pts = a[0]
        if support is not None:
            tt = fit_fixed2(pts, a[1], support)
            if tt is None:
                continue
            al.append((mask, a, tt))
            break
        key = tuple(sorted((p, round(abs(v), 9), v > 0) for p, v in pts.items()))
        key2 = tuple(sorted((p, round(abs(v), 9), v < 0) for p, v in pts.items()))
        if key in seen or key2 in seen:
            continue
        seen.add(key)
        al.append((mask, a, None))
    if not al:
        return None
    E = fi.endset()
    E0 = tuple(sorted(E, key=lambda s: (len(s), sorted(s))))
    best = None
    fcx = 2 * _cx_cost(F)
    if fast and len(al) > fast:
        # rank the sign patterns by a quick greedy support (no exhaustive search, no swaps)
        def proxy(item):
            pts, rest = item[1][0], item[1][1]
            q = walsh_fit2(pts, rest, E0, swap=0, budget_small=0, budget_big=0)
            return (open_cost([S for S, _ in q], E0), len(q))
        al = sorted(al, key=proxy)[:fast]
    for mask, (pts, rest, ph, h2), tt in al:
        if tt is None:
            wc, tt = fit_signs2(pts, rest, cand, E0, maxs, swap=swap)
        wc, order, rend = open_path([S for S, _ in tt], E0)
        cst = (fcx + wc, len(tt))
        if best is None or cst + (_tscore(tt),) < best[0] + (_tscore(best[2]),):
            best = (cst, mask, tt, order, rend, ph)
    p = Plan()
    p.cost, p.mask, p.terms, p.order, p.rend, p.ph = best
    p.desc, p.F, p.nq, p.fi, p.basis, p.E = desc, F, nq, fi, basis, E
    _pick_end(p, E0)
    return p


def _pick_end(p, E0):
    """among equally cheap walk ends take the one with the fewest T phases"""
    last = p.terms[p.order[-1]][0] if p.order else frozenset()
    ends = [r for r in E0 if len(last ^ r) == len(last ^ p.rend)]
    if len(ends) > 1:
        p.rend = min(ends, key=lambda r: _phase_coeffs(p, r)[:2] + (len(r),))


def _phase_coeffs(p, rend=None):
    """Z/8 coefficients of the input-side and output-side frame phases, odd entries (T gates) minimised"""
    fi = p.fi
    K = fi.G.shape[0]
    ne = len(fi.I)
    _, x = _sigma(p.basis, p.mask, ne, K)
    y = p.E[p.rend if rend is None else rend]
    kerP = [k for k in fi.kerP]
    kerG = fi.kerG()
    a = x % 8
    b = (x + y) % 8
    a[-1] = 0
    b[-1] = 0
    gens = [(k, None) for k in kerP] + [(None, k) for k in kerG]
    gens = [(g1, g2) for g1, g2 in gens if (g1 if g1 is not None else g2)[:-1].any()]

    def score(aa, bb):
        return (int((aa[:-1] % 2).sum() + (bb[:-1] % 2).sum()), int(np.count_nonzero(aa[:-1]) + np.count_nonzero(bb[:-1])))
    best = score(a, b) + (a, b)
    lim = min(len(gens), 12)
    for mask in range(1, 1 << lim):
        aa = a.copy()
        bb = b.copy()
        for i in range(lim):
            if mask >> i & 1:
                g1, g2 = gens[i]
                if g1 is not None:
                    aa = (aa + g1) % 8
                    bb = (bb + g1) % 8
                else:
                    bb = (bb + g2) % 8
        c = score(aa, bb)
        if c < best[:2]:
            best = c + (aa, bb)
    return best


def _insert(low, inserts):
    """inserts: list of (pos, wire, k) -> lowered op list with ('ph', k, w) before op index pos"""
    by = {}
    for pos, w, k in inserts:
        if k % 8:
            by.setdefault(pos, []).append(('ph', k % 8, w))
    out = []
    for i in range(len(low) + 1):
        out += by.get(i, [])
        if i < len(low):
            out.append(low[i])
    return out


def open_rotation(L, p, theta):
    f = math.atan2(p.ph.imag, p.ph.real)
    body = [('rz', -f, L)] if abs(f) > 1e-12 else []
    body += [('h', L)]
    cur = frozenset()
    for i in p.order:
        S, c = p.terms[i]
        for w in sorted(cur ^ S):
            body.append(('cx', w, L))
        cur = S
        body.append(('rz', 2 * theta * c, L))
    for w in sorted(cur ^ p.rend):
        body.append(('cx', w, L))
    body += [('h', L)]
    body += [('rz', f, L)] if abs(f) > 1e-12 else []
    return body


def emit_ops(case, p, theta):
    _, _, xin, xout = _phase_coeffs(p)
    fi = p.fi
    R = open_rotation(case.L, p, theta)
    # choose phase positions greedily by depth of the emitted circuit
    choice = {}
    nz = [j for j in range(len(fi.vecs)) if xin[j] % 8 or xout[j] % 8]

    def make(ch):
        ins_in = [(ch[j][0], ch[j][1], xin[j]) for j in nz]
        ins_out = [(ch[j][0], ch[j][1], xout[j]) for j in nz]
        Fin = _insert(fi.low, ins_in)
        Fout = _insert(fi.low, ins_out)
        return basic(Fin + R + _invert(Fout))
    for j in nz:
        choice[j] = fi.pos[j][0]
    if _POSOPT[0]:
        for j in nz:
            bestd = None
            for cand in fi.pos[j][:24]:
                choice[j] = cand
                gl = make(choice)
                d = (_depth(gl), len(gl))
                if bestd is None or d < bestd[0]:
                    bestd = (d, cand)
            choice[j] = bestd[1]
    return make(choice)




# ---------------------------------------------------------------- depth layer (round 5): same gates, shorter schedule
# (1) the walk may run in a linear basis prod_{s in K} CX(s -> s0) of non-pivot wires (applied before the rotation and
#     undone after it; a mask T becomes T xor K when s0 in T); kept only if 2|K| + walk' equals the walk cost, so CX,
#     rotation angles and frame phases are unchanged; it takes a common parity (Jordan-Wigner wires) off the pivot.
# (2) among the equal-cost Walsh tours the one with the shortest scheduled circuit is taken.
# (3) the final gate list is list-scheduled with exact commutation rules (per-wire Z-type / X-type actions), cz is
#     oriented per placement; the schedule is found once at the reference angle and applied as a permutation.
_ZT = {'s', 'sdg', 't', 'tdg', 'z'}


def _wt(o):
    nm = o[0]
    if nm == 'rz':
        return {o[2]: 'Z'}
    if nm in _ZT:
        return {o[1]: 'Z'}
    if nm == 'x':
        return {o[1]: 'X'}
    if nm == 'h':
        return {o[1]: 'G'}
    if nm == 'cx':
        return {o[1]: 'Z', o[2]: 'X'}
    if nm == 'cz':
        return {o[1]: 'Z', o[2]: 'Z'}
    if nm == 'ch':
        return {o[1]: 'Z', o[2]: 'G'}
    if nm == 'rccx':
        return {o[1]: 'Z', o[2]: 'Z', o[3]: 'G'}
    if nm == 'nop':
        return {}
    return {w: 'G' for w in o[1:] if isinstance(w, (int, np.integer))}


def _commute(ta, tb):
    for w, a in ta.items():
        b = tb.get(w)
        if b is not None and (a != b or a == 'G'):
            return False
    return True


def _seqof(o):
    nm = o[0]
    if nm == 'rz':
        return [[o[2]]]
    if nm == 'cz':
        return [[o[2]], [o[1], o[2]], [o[2]]]
    if nm == 'ch':
        return [[o[2]]] * 3 + [[o[1], o[2]]] + [[o[2]]] * 3
    if nm == 'rccx':
        a, b2, t = o[1], o[2], o[3]
        return [[t], [t], [b2, t], [t], [a, t], [t], [b2, t], [t], [t]]
    return [list(o[1:])]


def _place1(lev, o):
    new = {}
    first = None
    for ws in _seqof(o):
        lv = max(new.get(w, lev.get(w, 0)) for w in ws) + 1
        for w in ws:
            new[w] = lv
        if first is None:
            first = lv
    return first, max(new.values()), new


def _place(lev, o):
    a = _place1(lev, o)
    if o[0] != 'cz':
        return a + (0,)
    b = _place1(lev, ('cz', o[2], o[1]))
    return a + (0,) if (a[1], a[0]) <= (b[1], b[0]) else b + (1,)


def _schedule(gl, mode=0, seed=None):
    """returns a list of (index, flip) -- a commutation-respecting order of gl"""
    n = len(gl)
    T = [_wt(o) for o in gl]
    succ = [[] for _ in range(n)]
    npred = [0] * n
    onw = {}
    for j in range(n):
        cand = set()
        for w in T[j]:
            cand.update(onw.get(w, ()))
        for i in cand:
            if not _commute(T[i], T[j]):
                succ[i].append(j)
                npred[j] += 1
        for w in T[j]:
            onw.setdefault(w, []).append(j)
    ln = [len(_seqof(o)) for o in gl]
    tail = [0] * n
    for i in range(n - 1, -1, -1):
        tail[i] = ln[i] + max((tail[j] for j in succ[i]), default=0)
    jit = np.random.default_rng(seed).random(n) if seed is not None else np.zeros(n)
    ready = [i for i in range(n) if npred[i] == 0]
    lev = {}
    out = []
    while ready:
        best = None
        for i in ready:
            s, e, _, fl = _place(lev, gl[i])
            if mode == 0:
                key = (s, -tail[i], jit[i], i)
            elif mode == 1:
                key = (s - tail[i], s, jit[i], i)
            else:
                key = (e, -tail[i], jit[i], i)
            if best is None or key < best[0]:
                best = (key, i)
        i = best[1]
        _, _, new, fl = _place(lev, gl[i])
        lev.update(new)
        out.append((i, fl))
        ready.remove(i)
        for j in succ[i]:
            npred[j] -= 1
            if npred[j] == 0:
                ready.append(j)
    return out


def _apply_perm(gl, perm):
    out = []
    for i, fl in perm:
        o = gl[i]
        out.append(('cz', o[2], o[1]) if fl else o)
    return out


def _rev_perm(gl, mode, sd):
    """schedule the reversed list (as late as possible) and map the order back"""
    n = len(gl)
    pm = _schedule(gl[::-1], mode, sd)
    return [(n - 1 - i, fl) for i, fl in pm][::-1]


def _best_perm(gl, seeds=4):
    best = (_depth(gl), [(i, 0) for i in range(len(gl))])
    for rev in (0, 1):
        for mode in (0, 1, 2):
            for sd in [None] + list(range(seeds)):
                pm = _rev_perm(gl, mode, sd) if rev else _schedule(gl, mode, sd)
                d = _depth(_apply_perm(gl, pm))
                if d < best[0]:
                    best = (d, pm)
    return best


def _trm(T, s0, K):
    return (T ^ K) if s0 in T else T


def open_rotation_v(L, p, theta, var):
    s0, K, order, rend_t, ts_t = var
    f = math.atan2(p.ph.imag, p.ph.real)
    pre = [('cx', s, s0) for s in sorted(K)]
    body = list(pre)
    body += [('rz', -f, L)] if abs(f) > 1e-12 else []
    body += [('h', L)]
    cur = frozenset()
    for i in order:
        S = ts_t[i]
        for w in sorted(cur ^ S):
            body.append(('cx', w, L))
        cur = S
        body.append(('rz', 2 * theta * p.terms[i][1], L))
    for w in sorted(cur ^ rend_t):
        body.append(('cx', w, L))
    body += [('h', L)]
    body += [('rz', f, L)] if abs(f) > 1e-12 else []
    body += list(pre)
    return body


def _rccx_ops(a, b, t, neg):
    """S_t . rccx(a, b, t) . Sdg_t (= the real Margolus) lowered, with the controls in `neg` negated: the T phases on
    the H-frame parities y, y^b, y^a^b, y^a flip sign for parities containing a negated control, and a negated a
    leaves one Z on t (merged into the closing Sdg)"""
    base = [1, -1, 1, -1]
    has = [(), (b,), (a, b), (a,)]
    q = []
    for k in range(4):
        sg = base[k]
        for c in has[k]:
            if c in neg:
                sg = -sg
        q.append('t' if sg > 0 else 'tdg')
    return [('s', t), ('h', t), (q[0], t), ('cx', b, t), (q[1], t), ('cx', a, t), (q[2], t), ('cx', b, t),
            (q[3], t), ('h', t), ('s' if a in neg else 'sdg', t)]


def _marg_low(F, low):
    """the real Margolus is S_t . rccx(a, b, t) . Sdg_t exactly (its phase (pi/2)(t_in - t_out) on a = b = 1):
    11 layers instead of 13, and X-conjugated controls become sign flips of its T phases (no X layers); returns
    the lowered frame as slots (lists) so that the frame phase positions stay valid, and the windows in which a
    phase on a negated control must change sign"""
    slots = [[o] for o in low]
    neg_win = []
    pos = []
    p = 0
    for o in F:
        pos.append(p)
        p += len(_lower([o]))
    if not _MARG_RCCX[0]:
        return slots, neg_win
    for k, o in enumerate(F):
        if o[0] not in ('marg', 'margi'):
            continue
        a, b, t = o[1], o[2], o[3]
        pre = set()
        k0 = k
        while k0 - 1 >= 0 and F[k0 - 1][0] == 'x' and F[k0 - 1][1] in (a, b) and F[k0 - 1][1] not in pre:
            k0 -= 1
            pre.add(F[k0][1])
        post = set()
        k1 = k
        while k1 + 1 < len(F) and F[k1 + 1][0] == 'x' and F[k1 + 1][1] in (a, b) and F[k1 + 1][1] not in post:
            k1 += 1
            post.add(F[k1][1])
        neg = pre & post if _NEGX[0] else set()
        for kk in list(range(k0, k)) + list(range(k + 1, k1 + 1)):
            if F[kk][1] in neg:
                slots[pos[kk]] = []
        for c in neg:
            lo = max(pos[kk] for kk in range(k0, k) if F[kk][1] == c)
            hi = min(pos[kk] for kk in range(k + 1, k1 + 1) if F[kk][1] == c)
            neg_win.append((lo, hi, c))
        n = len(_lower([o]))
        slots[pos[k]] = _rccx_ops(a, b, t, neg)
        for x in range(1, n):
            slots[pos[k] + x] = []
    return slots, neg_win


def _insert_slots(slots, inserts, neg_win):
    by = {}
    for p, w, k in inserts:
        for lo, hi, c in neg_win:
            if c == w and lo < p <= hi:
                k = -k
        if k % 8:
            by.setdefault(p, []).append(('ph', k % 8, w))
    out = []
    for i in range(len(slots) + 1):
        out += by.get(i, [])
        if i < len(slots):
            out += slots[i]
    return out


_NEGX = [True]
_MARG_RCCX = [True]
_SHIFT = [True]
_POSN = [24]
_CH_LOW = [True]


def _wlen(seq):
    U = np.eye(2, dtype=complex)
    for g in seq:
        U = _CL[g] @ U
    return len(_TAB[_key(U)])


def _diag_slide(gl):
    """merge the diagonal Clifford+T phases of a wire across ops on which the wire is Z-type (controls, cz, rz)
    and place the merged phase where it joins the shortest neighbouring Clifford word"""
    PK = {'s': 2, 'sdg': 6, 'z': 4, 't': 1, 'tdg': 7}
    nq = 1 + max(max(x for x in o[1:] if isinstance(x, (int, np.integer))) for o in gl if len(o) > 1)
    for w in range(nq):
        on = [i for i, o in enumerate(gl) if (o[2] == w if o[0] == 'rz' else w in o[1:])]
        segs = []
        cur = []
        for n_, i in enumerate(on):
            t = _wt(gl[i]).get(w)
            if t == 'Z':
                cur.append(i)
            else:
                segs.append((cur, n_))
                cur = []
        segs.append((cur, None))
        rm = set()
        ins = {}
        prev_n = None
        for seg, bn in segs:
            ph = [i for i in seg if gl[i][0] in PK and len(gl[i]) == 2]
            if ph:
                k = sum(PK[gl[i][0]] for i in ph) % 8
                cl = [g for g in _PH[k] if g in _CL]
                nt = len(_PH[k]) - len(cl)
                opts = []
                if len(ph) == 1:
                    opts.append((1, 0, 'keep'))
                else:
                    opts.append((len(_PH[k]), 1, 'first'))
                if prev_n is not None and gl[on[prev_n]][0] in _CL:
                    a = prev_n
                    while a - 1 >= 0 and gl[on[a - 1]][0] in _CL:
                        a -= 1
                    run = [gl[on[x]][0] for x in range(a, prev_n + 1)]
                    opts.append((_wlen(run + cl) - len(run) + nt, 2, 'prev'))
                if bn is not None and gl[on[bn]][0] in _CL:
                    b = bn
                    while b + 1 < len(on) and gl[on[b + 1]][0] in _CL:
                        b += 1
                    run = [gl[on[x]][0] for x in range(bn, b + 1)]
                    opts.append((_wlen(cl + run) - len(run) + nt, 3, 'next'))
                _, _, how = min(opts)
                if how != 'keep':
                    rm.update(ph)
                    if how == 'prev':
                        at = on[prev_n] + 0.5
                    elif how == 'next':
                        at = on[bn]
                    else:
                        at = ph[0]
                    ins.setdefault(at, []).extend([(g, w) for g in _PH[k]])
            prev_n = bn
        if not rm:
            continue
        out = []
        for i, o in enumerate(gl):
            out += ins.get(i, [])
            if i not in rm:
                out.append(o)
            out += ins.get(i + 0.5, [])
        gl = out
    return gl


def _post(gl):
    out = []
    for o in gl:
        if o[0] == 'nop':
            continue
        if o[0] == 'ch' and _CH_LOW[0]:
            c, t = o[1], o[2]
            out += [('sdg', t), ('h', t), ('tdg', t), ('cx', c, t), ('t', t), ('h', t), ('s', t)]
        else:
            out.append(o)
    out = peep(out)
    out = _diag_slide(out)
    return peep(out)


def emit_ops_v(case, p, theta, var, posopt=True, choice0=None):
    _, _, xin, xout = _phase_coeffs(p)
    fi = p.fi
    R = open_rotation_v(case.L, p, theta, var)
    nz = [j for j in range(len(fi.vecs)) if xin[j] % 8 or xout[j] % 8]
    slots, negw = _marg_low(p.F, fi.low)

    def make(ch):
        ins_in = [(ch[j][0], ch[j][1], xin[j]) for j in nz]
        ins_out = [(ch[j][0], ch[j][1], xout[j]) for j in nz]
        Fin = _insert_slots(slots, ins_in, negw)
        Fout = _insert_slots(slots, ins_out, negw)
        return _post(basic(Fin + R + _invert(Fout)))
    if choice0 is not None:
        return make(choice0), choice0
    choice = {j: fi.pos[j][0] for j in nz}
    if posopt:
        for j in nz:
            bestd = None
            for cand in fi.pos[j][:_POSN[0]]:
                choice[j] = cand
                gl = make(choice)
                d = (_depth(gl), len(gl))
                if bestd is None or d < bestd[0]:
                    bestd = (d, cand)
            choice[j] = bestd[1]
    return make(choice), dict(choice)


def _walk_cost(ts, order, rend):
    cur = frozenset()
    c = 0
    for i in order:
        c += len(cur ^ ts[i])
        cur = ts[i]
    return c + len(cur ^ rend)


def _equal_orders(ts, order0, rend, want, seed, steps=4000):
    """cost-preserving segment reversals and moves of the tour (start {} and end rend fixed)"""
    rng = np.random.default_rng(seed)
    c0 = _walk_cost(ts, order0, rend)
    n = len(order0)
    seen = {tuple(order0)}
    out = [list(order0)]
    od = list(order0)
    if n < 3:
        return out
    for _ in range(steps):
        i, j = sorted(int(x) for x in rng.choice(n, 2, replace=False))
        if rng.random() < 0.5:
            cand = od[:i] + od[i:j + 1][::-1] + od[j + 1:]
        else:
            x = od[i]
            rest = od[:i] + od[i + 1:]
            cand = rest[:j] + [x] + rest[j:]
        if _walk_cost(ts, cand, rend) == c0:
            od = cand
            t = tuple(od)
            if t not in seen:
                seen.add(t)
                out.append(list(od))
                if len(out) >= want:
                    break
    return out


def walk_variants(case, p, kmax=2):
    """(s0, K, ts_t, rend_t, order) with the same walk CX as the plan"""
    ts = [S for S, _ in p.terms]
    w0 = _walk_cost(ts, p.order, p.rend)
    res = [(None, frozenset(), ts, p.rend, list(p.order))]
    wires = sorted(set().union(*ts) | p.rend) if ts else []
    for s0 in wires:
        others = [w for w in wires if w != s0 and w != case.L]
        for kk in range(1, kmax + 1):
            for K in itertools.combinations(others, kk):
                K = frozenset(K)
                ts2 = [_trm(T, s0, K) for T in ts]
                r2 = _trm(p.rend, s0, K)
                if len(set(ts2)) != len(ts2):
                    continue
                c1 = _walk_cost(ts2, p.order, r2)
                if c1 + 2 * kk == w0:
                    res.append((s0, K, ts2, r2, list(p.order)))
                    continue
                c, od, _ = open_path(ts2, (r2,), 20000)
                if c + 2 * kk == w0:
                    res.append((s0, K, ts2, r2, od))
    return res


def _sample_orders(ts, rend, target, want, seed, restarts, cap):
    """random-priority DFS for Walsh tours from {} through all masks ts to rend with exactly `target` CX"""
    rng = np.random.default_rng(seed)
    n = len(ts)
    nodes = [frozenset()] + list(ts)
    Dm = [[len(nodes[i] ^ nodes[j]) for j in range(n + 1)] for i in range(n + 1)]
    endc = [len(nodes[i] ^ rend) for i in range(n + 1)]
    found = []
    seen = set()
    for _ in range(restarts):
        cnt = [0]
        pri = rng.random(n + 1)
        vis = [False] * (n + 1)
        od = []

        def rec(cur, cost, left):
            cnt[0] += 1
            if cnt[0] > cap:
                return True
            if left == 0:
                if cost + endc[cur] == target:
                    t = tuple(od)
                    if t not in seen:
                        seen.add(t)
                        found.append([k - 1 for k in t])
                    return True
                return False
            ks = sorted((k for k in range(1, n + 1) if not vis[k]), key=lambda k: (Dm[cur][k], pri[k]))
            for k in ks:
                c = cost + Dm[cur][k]
                if c + (left - 1) + (0 if left > 1 else endc[k]) > target:
                    break
                vis[k] = True
                od.append(k)
                done = rec(k, c, left - 1)
                od.pop()
                vis[k] = False
                if done:
                    return True
            return False
        rec(0, 0, n)
        if len(found) >= want:
            break
    return found


# depth hints: link class -> (s0 label or None, K labels, Walsh tour as term labels); search order only, every
# entry is rebuilt from ctx and accepted only if its CX count equals the plan's and the circuit checks exactly
DHINTS = {((1, False), (1, False), 0, 'y', 1, 0): (None,
                                          (),
                                          (('vx',),
                                           ('vx', 'vy'),
                                           ('vx', 'vy', 'xo0'),
                                           ('vx', 'xo0'),
                                           ('vx', 'xo0', 'yo0'),
                                           ('xo0', 'yo0'),
                                           ('vy', 'xo0', 'yo0'),
                                           ('vy', 'yo0'),
                                           ('yo0',))),
 ((1, False), (1, False), 0, 'y', 1, 1): (None,
                                          (),
                                          ((),
                                           ('vx',),
                                           ('vx', 'xo0'),
                                           ('vx', 'xo0', 'yo0'),
                                           ('vx', 'vy', 'xo0', 'yo0'),
                                           ('vx', 'vy', 'xo0'),
                                           ('vy',),
                                           ('vy', 'yo0'),
                                           ('yo0',))),
 ((1, False), (1, False), 1, 'x', 0, 0): (None,
                                          (),
                                          (('b0',),
                                           ('b0', 'vy'),
                                           ('b0', 'vy', 'xo0'),
                                           ('b0', 'xo0'),
                                           ('b0', 'vx', 'xo0'),
                                           ('b0', 'vx', 'xo0', 'yo0'),
                                           ('b0', 'vx', 'vy', 'xo0', 'yo0'),
                                           ('b0', 'vx', 'vy', 'yo0'),
                                           ('b0', 'vx', 'yo0'))),
 ((1, False), (1, False), 1, 'x', 1, 0): (None,
                                          (),
                                          (('b0',),
                                           ('b0', 'vx'),
                                           ('b0', 'vx', 'xo0'),
                                           ('b0', 'vx', 'xo0', 'yo0'),
                                           ('b0', 'vx', 'vy', 'xo0', 'yo0'),
                                           ('b0', 'vx', 'vy', 'xo0'),
                                           ('b0', 'vy'),
                                           ('b0', 'vy', 'yo0'),
                                           ('b0', 'yo0'))),
 ((1, False), (2, True), 1, 'x', 0, 0): (None,
                                         (),
                                         (('b0',),
                                          ('b0', 'yo1'),
                                          ('b0', 'vy', 'yo1'),
                                          ('b0', 'vy', 'xo0', 'yo1'),
                                          ('b0', 'vy', 'xo0'),
                                          ('b0', 'vx', 'vy', 'xo0'),
                                          ('b0', 'vx', 'vy'),
                                          ('b0', 'vx'),
                                          ('b0', 'vx', 'yo1'),
                                          ('b0', 'vx', 'xo0', 'yo1'),
                                          ('b0', 'vx', 'vy', 'xo0', 'yo1'))),
 ((1, False), (2, True), 2, 'x', 1, 0): ('b0',
                                         ('b1',),
                                         (('b0', 'b1'),
                                          ('b0', 'b1', 'vy'),
                                          ('b0', 'b1', 'vy', 'xo0'),
                                          ('b0', 'b1', 'vy', 'xo0', 'yo1'),
                                          ('b0', 'b1', 'xo0', 'yo1'),
                                          ('b0', 'b1', 'yo1'),
                                          ('b0', 'b1', 'vx', 'yo1'),
                                          ('b0', 'b1', 'vx'),
                                          ('b0', 'b1', 'vx', 'xo0'),
                                          ('b0', 'b1', 'vx', 'vy', 'xo0'),
                                          ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo1'))),
 ((2, False), (1, False), 1, 'x', 2, 0): (None,
                                          (),
                                          (('b0',),
                                           ('b0', 'vy'),
                                           ('b0', 'vy', 'yo0'),
                                           ('b0', 'vy', 'xo1', 'yo0'),
                                           ('b0', 'vx', 'vy', 'xo1', 'yo0'),
                                           ('b0', 'vx', 'vy', 'yo0'),
                                           ('b0', 'vx', 'yo0'),
                                           ('b0', 'vx'),
                                           ('b0', 'vx', 'xo1'),
                                           ('b0', 'xo1'),
                                           ('b0', 'xo1', 'yo0'))),
 ((2, False), (2, True), 0, 'y', 2, 1): (None,
                                         (),
                                         ((),
                                          ('yo1',),
                                          ('vy', 'yo1'),
                                          ('vy',),
                                          ('vx', 'vy'),
                                          ('vx',),
                                          ('vx', 'xo1'),
                                          ('vx', 'xo1', 'yo1'),
                                          ('vx', 'yo1'),
                                          ('vx', 'vy', 'yo1'),
                                          ('vx', 'vy', 'xo1', 'yo1'),
                                          ('vx', 'vy', 'xo1'),
                                          ('vy', 'xo1'),
                                          ('vy', 'xo1', 'yo1'),
                                          ('xo1', 'yo1'),
                                          ('xo1',))),
 ((2, False), (2, True), 2, 'x', 2, 0): ('b0',
                                         ('b1',),
                                         (('b0', 'b1'),
                                          ('b0', 'b1', 'yo1'),
                                          ('b0', 'b1', 'vy', 'yo1'),
                                          ('b0', 'b1', 'vx', 'vy', 'yo1'),
                                          ('b0', 'b1', 'vx', 'vy', 'xo1', 'yo1'),
                                          ('b0', 'b1', 'vx', 'vy', 'xo1'),
                                          ('b0', 'b1', 'vx', 'xo1'),
                                          ('b0', 'b1', 'vx', 'xo1', 'yo1'),
                                          ('b0', 'b1', 'vx', 'yo1'),
                                          ('b0', 'b1', 'vx'),
                                          ('b0', 'b1', 'vx', 'vy'),
                                          ('b0', 'b1', 'vy'),
                                          ('b0', 'b1', 'vy', 'xo1'),
                                          ('b0', 'b1', 'vy', 'xo1', 'yo1'),
                                          ('b0', 'b1', 'xo1', 'yo1'),
                                          ('b0', 'b1', 'xo1'))),
 ((2, True), (1, False), 2, 'x', 1, 0): ('xo0',
                                         ('b0', 'b1'),
                                         (('b0', 'b1', 'xo0'),
                                          ('b0', 'b1', 'vy', 'xo0'),
                                          ('b0', 'b1', 'vy', 'xo0', 'yo0'),
                                          ('b0', 'b1', 'vy', 'xo0', 'xo1', 'yo0'),
                                          ('b0', 'b1', 'xo0', 'xo1', 'yo0'),
                                          ('b0', 'b1', 'xo0', 'xo1'),
                                          ('b0', 'b1', 'vx', 'xo0', 'xo1'),
                                          ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1'),
                                          ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1', 'yo0'),
                                          ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo0'),
                                          ('b0', 'b1', 'vx', 'xo0', 'yo0'))),
 ((2, True), (2, True), 2, 'x', 1, 0): ('xo0',
                                        ('b0', 'b1'),
                                        (('b0', 'b1', 'xo0'),
                                         ('b0', 'b1', 'xo0', 'yo1'),
                                         ('b0', 'b1', 'vy', 'xo0', 'yo1'),
                                         ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo1'),
                                         ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1', 'yo1'),
                                         ('b0', 'b1', 'vx', 'xo0', 'xo1', 'yo1'),
                                         ('b0', 'b1', 'vx', 'xo0', 'yo1'),
                                         ('b0', 'b1', 'vx', 'xo0'),
                                         ('b0', 'b1', 'vx', 'xo0', 'xo1'),
                                         ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1'),
                                         ('b0', 'b1', 'vx', 'vy', 'xo0'),
                                         ('b0', 'b1', 'vy', 'xo0'),
                                         ('b0', 'b1', 'vy', 'xo0', 'xo1'),
                                         ('b0', 'b1', 'vy', 'xo0', 'xo1', 'yo1'),
                                         ('b0', 'b1', 'xo0', 'xo1', 'yo1'),
                                         ('b0', 'b1', 'xo0', 'xo1')))}
_DFB = {'orders': 12, 'restarts': 60, 'cap': 1500, 'top': 2, 'kmax': 2, 'nvar': 2}


def _var_from_hint(case, p, h):
    s0l, Kl, tour = h
    lab = case.labels(p.nq)
    inv = {v: k for k, v in lab.items()}
    try:
        s0 = inv[s0l] if s0l is not None else None
        K = frozenset(inv[x] for x in Kl)
        tl = [frozenset(inv[x] for x in S) for S in tour]
    except KeyError:
        return None
    ts = [S for S, _ in p.terms]
    pos = {S: i for i, S in enumerate(ts)}
    if len(tl) != len(ts) or set(tl) != set(ts):
        return None
    order = [pos[S] for S in tl]
    if s0 is None:
        ts2, r2 = ts, p.rend
    else:
        ts2 = [_trm(T, s0, K) for T in ts]
        r2 = _trm(p.rend, s0, K)
    if _walk_cost(ts2, order, r2) + 2 * len(K) != _walk_cost(ts, p.order, p.rend):
        return None
    return (s0, K, tuple(order), r2, tuple(ts2))


def depth_plan(case, p, theta_ref=0.37, seed=7):
    """choose basis change, tour and schedule; returns what is needed to emit at any angle"""
    cands = []
    h = DHINTS.get(case.hkey) if USE_HINTS else None
    if h is not None:
        v = _var_from_hint(case, p, h)
        if v is not None:
            cands.append(v)
    if not cands:
        vs = walk_variants(case, p, _DFB['kmax'])
        vs = [vs[0]] + sorted(vs[1:], key=lambda v: -len(v[1]))[:_DFB['nvar']]
        for s0, K, ts2, r2, od in vs:
            tgt = _walk_cost(ts2, od, r2)
            ods = [list(od)] + _sample_orders(ts2, r2, tgt, _DFB['orders'], seed, _DFB['restarts'], _DFB['cap'])
            for o2 in ods:
                cands.append((s0, K, tuple(o2), r2, tuple(ts2)))
    scored = []
    for var in cands:
        gl, _ = emit_ops_v(case, p, theta_ref, var, posopt=False)
        d = min(_depth(_apply_perm(gl, _schedule(gl, m))) for m in (0, 2))
        scored.append((d, len(scored), var))
    scored.sort(key=lambda z: z[:2])
    best = None
    for _, _, var in scored[:_DFB['top']]:
        for po in (True, False):
            gl, ch = emit_ops_v(case, p, theta_ref, var, posopt=po)
            d, pm = _best_perm(gl)
            if best is None or d < best[0]:
                best = (d, var, ch, pm, _sig(gl))
    return {'depth': best[0], 'var': best[1], 'choice': best[2], 'perm': best[3], 'sig': best[4]}


def _sig(gl):
    return tuple((o[0], o[2]) if o[0] == 'rz' else tuple(o) for o in gl)


def emit_final(case, p, dp, theta):
    gl, _ = emit_ops_v(case, p, theta, dp['var'], choice0=dp['choice'])
    s = _sig(gl)
    if len(s) == len(dp['sig']) and all(a == b or (a[0] == 'rz' and b[0] == 'rz' and a[1] == b[1])
                                          for a, b in zip(s, dp['sig'])):
        return _apply_perm(gl, dp['perm'])
    # structure changed (a rotation hit a Clifford angle): schedule this list deterministically
    return _apply_perm(gl, _schedule(gl, 0))
_POSOPT = [True]


# ---------------------------------------------------------------- hints (search order only; verified exactly)
HINTS = {
    ((1, False), (1, False), 0, 'y', 1, 0): [
        (('x', ('-', '-'), 0, 0, 'y', 0, 0, 'marg', 0, (), (0,), 0, 0),
         [('vx', 'xo0'), ('vx', 'xo0', 'yo0'), ('yo0',), ('vy', 'yo0'), ('vx',), ('vx', 'vy'), ('xo0', 'yo0'), ('vy', 'xo0', 'yo0'), ('vx', 'vy', 'xo0')], 0),
    ],
    ((1, False), (1, False), 0, 'y', 1, 1): [
        (('x', ('-', '-'), 0, 0, 'y', 0, 0, 'marg', 0, (), (0,), 1, 0),
         [('vx', 'xo0'), ('vx',), ('yo0',), ('vy', 'yo0'), ('vx', 'xo0', 'yo0'), ('vx', 'vy', 'xo0', 'yo0'), (), ('vy',), ('vx', 'vy', 'xo0')], 1),
    ],
    ((1, False), (1, False), 1, 'x', 0, 0): [
        (('x', ('-', '-'), 0, 0, 'y', 0, 0, 'marg', 0, (), (0,), 0, 0),
         [('b0', 'vx', 'xo0', 'yo0'), ('b0', 'vx', 'xo0'), ('b0',), ('b0', 'vy'), ('b0', 'vx', 'yo0'), ('b0', 'vx', 'vy', 'yo0'), ('b0', 'xo0'), ('b0', 'vy', 'xo0'), ('b0', 'vx', 'vy', 'xo0', 'yo0')], 8),
    ],
    ((1, False), (1, False), 1, 'x', 1, 0): [
        (('x', ('-', '-'), 0, 0, 'y', 0, 0, 'marg', 0, (), (0,), 1, 0),
         [('b0', 'vx', 'xo0'), ('b0', 'vx'), ('b0', 'yo0'), ('b0', 'vy', 'yo0'), ('b0', 'vx', 'xo0', 'yo0'), ('b0', 'vx', 'vy', 'xo0', 'yo0'), ('b0',), ('b0', 'vy'), ('b0', 'vx', 'vy', 'xo0')], 8),
    ],
    ((1, False), (2, True), 1, 'x', 0, 0): [
        (('x', ('-', 'anc'), 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 1, 0),
         [('b0',), ('b0', 'vx', 'vy'), ('b0', 'yo1'), ('b0', 'vx', 'vy', 'xo0', 'yo1'), ('b0', 'vx', 'vy', 'xo0'), ('b0', 'vy', 'yo1'), ('b0', 'vx', 'xo0', 'yo1'), ('b0', 'vx', 'yo1'), ('b0', 'vy', 'xo0', 'yo1'), ('b0', 'vx'), ('b0', 'vy', 'xo0')], 4),
    ],
    ((1, False), (2, True), 2, 'x', 1, 0): [
        (('x', ('-', 'anc'), 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 1, 0),
         [('b0', 'b1', 'xo0', 'yo1'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo1'), ('b0', 'b1'), ('b0', 'b1', 'yo1'), ('b0', 'b1', 'vx', 'vy', 'xo0'), ('b0', 'b1', 'vx'), ('b0', 'b1', 'vy', 'xo0'), ('b0', 'b1', 'vy'), ('b0', 'b1', 'vx', 'xo0'), ('b0', 'b1', 'vx', 'yo1'), ('b0', 'b1', 'vy', 'xo0', 'yo1')], 4),
    ],
    ((2, False), (1, False), 1, 'x', 2, 0): [
        (('x', ('pp', '-'), 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 0, 0),
         [('b0', 'xo1', 'yo0'), ('b0', 'vx', 'vy', 'xo1', 'yo0'), ('b0',), ('b0', 'xo1'), ('b0', 'vx', 'vy', 'yo0'), ('b0', 'vx'), ('b0', 'vy', 'yo0'), ('b0', 'vy'), ('b0', 'vx', 'yo0'), ('b0', 'vx', 'xo1'), ('b0', 'vy', 'xo1', 'yo0')], 41),
    ],
    ((2, False), (2, True), 0, 'y', 2, 1): [
        (('x', ('pp', 'anc'), 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 0, 0),
         [(), ('vx', 'vy'), ('xo1',), ('yo1',), ('xo1', 'yo1'), ('vx', 'xo1'), ('vy', 'xo1'), ('vy', 'xo1', 'yo1'), ('vx', 'xo1', 'yo1'), ('vx', 'vy', 'xo1'), ('vx', 'vy', 'yo1'), ('vx', 'vy', 'xo1', 'yo1'), ('vx',), ('vy',), ('vx', 'yo1'), ('vy', 'yo1')], 5),
    ],
    ((2, False), (2, True), 2, 'x', 2, 0): [
        (('x', ('pp', 'anc'), 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 0, 0, 0, 0),
         [('b0', 'b1'), ('b0', 'b1', 'vx', 'vy'), ('b0', 'b1', 'yo1'), ('b0', 'b1', 'xo1'), ('b0', 'b1', 'xo1', 'yo1'), ('b0', 'b1', 'vx', 'xo1'), ('b0', 'b1', 'vy', 'xo1'), ('b0', 'b1', 'vy', 'xo1', 'yo1'), ('b0', 'b1', 'vx', 'vy', 'yo1'), ('b0', 'b1', 'vx', 'xo1', 'yo1'), ('b0', 'b1', 'vx', 'vy', 'xo1'), ('b0', 'b1', 'vx', 'vy', 'xo1', 'yo1'), ('b0', 'b1', 'vx'), ('b0', 'b1', 'vy'), ('b0', 'b1', 'vy', 'yo1'), ('b0', 'b1', 'vx', 'yo1')], 21),
    ],
    ((2, True), (1, False), 2, 'x', 1, 0): [
        (('y', ('anc', '-'), 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 0, 0),
         [('b0', 'b1', 'xo0', 'xo1'), ('b0', 'b1', 'xo0'), ('b0', 'b1', 'vx', 'xo0', 'yo0'), ('b0', 'b1', 'xo0', 'xo1', 'yo0'), ('b0', 'b1', 'vy', 'xo0', 'yo0'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1', 'yo0'), ('b0', 'b1', 'vy', 'xo0'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1'), ('b0', 'b1', 'vx', 'xo0', 'xo1'), ('b0', 'b1', 'vy', 'xo0', 'xo1', 'yo0'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo0')], 9),
    ],
    ((2, True), (2, True), 2, 'x', 1, 0): [
        (('x', ('anc', 'anc'), 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 0, 0, 0, 1),
         [('b0', 'b1', 'xo0', 'xo1'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1'), ('b0', 'b1', 'xo0'), ('b0', 'b1', 'xo0', 'xo1', 'yo1'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo1'), ('b0', 'b1', 'vx', 'xo0'), ('b0', 'b1', 'vy', 'xo0', 'yo1'), ('b0', 'b1', 'vy', 'xo0'), ('b0', 'b1', 'vx', 'xo0', 'yo1'), ('b0', 'b1', 'xo0', 'yo1'), ('b0', 'b1', 'vx', 'vy', 'xo0'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1', 'yo1'), ('b0', 'b1', 'vx', 'xo0', 'xo1'), ('b0', 'b1', 'vy', 'xo0', 'xo1', 'yo1'), ('b0', 'b1', 'vy', 'xo0', 'xo1'), ('b0', 'b1', 'vx', 'xo0', 'xo1', 'yo1')], 0),
    ],
}

USE_HINTS = True
_PLAN = {}
_FB = {'budget': 400, 'keep': 3, 'swap': 150, 'fast': 2, 'maxs': 0}


def make_case(n, roles, states, h):
    case = Case(int(n), roles, [int(s) for s in states], np.asarray(h))
    r = roles
    case.hkey = case.signature() + (r['direction'], r['x']['links'].index(r['link']),
                                    r['y']['links'].index(r['link']))
    return case


def choose(case):
    tried = []
    for desc, sup, mk in (HINTS.get(case.hkey, []) if USE_HINTS else []):
        p = plan_frame(case, desc, support_labels=sup, mask_pref=mk)
        if p is not None:
            tried.append(p)
    if tried:
        return min(tried, key=lambda p: p.cost)
    best = None
    found = 0
    for i, desc in enumerate(rule_descs(case)):
        if i >= _FB['budget'] or found >= _FB['keep']:
            break
        # the Z_S0 sign multiplier of the Walsh fit only on links with exactly one 3-valent end (time)
        maxs = 1 if sum(len(case.ends[E]['o']) == 2 for E in 'xy') == 1 else _FB['maxs']
        p = plan_frame(case, desc, swap=_FB['swap'], maxs=maxs, fast=_FB['fast'])
        if p is None:
            continue
        found += 1
        if best is None or p.cost < best.cost:
            best = p
    if best is None:
        raise RuntimeError("no aligned class frame")
    return best


def _baseline(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b


def _plan(ctx):
    case = make_case(ctx.n_data, ctx.roles, ctx.states, ctx.h)
    key = (str(ctx.case), int(ctx.n_data), tuple(case.states))
    if key not in _PLAN:
        p = choose(case)
        _PLAN[key] = (case, p, depth_plan(case, p))
    return _PLAN[key]


def _emit_checked(ctx):
    case, p, dp = _plan(ctx)
    theta = float(ctx.theta)
    gl = emit_final(case, p, dp, theta)
    err = check_exact(case, gl, p.nq, theta)
    if not err < 1e-9:
        # the depth layer is a reordering of the same gates; if it ever fails, emit the round-4 order
        gl = emit_ops(case, p, theta)
        err = check_exact(case, gl, p.nq, theta)
        if not err < 1e-9:
            raise RuntimeError("emission check failed: %g" % err)
    b = ctx.new_builder()
    anc = b.alloc(p.nq - case.n) if p.nq > case.n else []
    for o in gl:
        if o[0] == 'rz':
            b.rz(o[1], o[2])
        else:
            getattr(b, o[0])(*o[1:])
    if anc:
        b.free(anc)
    return b


def build(ctx):
    try:
        return _emit_checked(ctx)
    except (RuntimeError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError, AssertionError,
            np.linalg.LinAlgError):
        # no aligned class frame for an unseen link class (or a failed exact check): the production circuit
        return _baseline(ctx)
