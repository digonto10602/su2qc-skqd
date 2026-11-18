"""SUMMARY: walsh-mux with a phase-polynomial vertex sign: per link the class frame (L' = L xor q, M = q_x xor q_y, Bell CX.CH, real Margolus on (not L', not M), CZ + CH tail at 3-valent ends, clean-flag C2Ry intertwiner) aligns every bright pair on L'; at an intertwiner-free 3-valent pivot end the recoupling sign (-1)^(L o1 o2) becomes T/Tdg phases on the four parities that the CX path L -> L' visits anyway (no flag), further signs (-1)^(L f) are moved for free onto parities the path visits twice, and R = H_L . sign-factored Walsh phase polynomial (exact branch-and-bound parity tour) . H_L; per-signature frame and support hints are verified exactly at emission time with a general search fallback (872 CX over the 21 cases).
DISCOVERY: at a 3-valent end without intertwiner rotation the flag is not needed: the sign (-1)^(L o1 o2) equals exp(i pi/4 (L - L^o1 - L^o2 + L^o1^o2)) up to phases on the invariant link wires, and after CX(o1->o2) the path o1->L, (o1^o2)->L, o1->L that builds L' = L^o1^o2 visits exactly these four parities, so 5 CX (parity + M) replace 3 parity CX + a 3-CX flag Margolus (2x3-hop5 and 2x4-hop8 40 -> 38).
DISCOVERY: a sign (-1)^(L f) costs nothing whenever the L-wire passes through both parities X and X^f during the frame's CX path: put S on the first and Sdg on the second (or shift the pi/4 phase counts by +-2); choosing f to cancel a sign of the Walsh diagonal removes terms from the phase polynomial (2x3-hop4, 2x4-hop4/7: 58 -> 56).
DISCOVERY: with the class frame fixed, the per-link cost is 2 x (frame CX) + the CX parity tour over the Walsh support of the residual diagonal (9 to 16 terms on these 21 cases), so the remaining lever is the support size, which the free-sign choice (previous line) and the sign factor Z_S0 reduce.
"""
import itertools
import math

import numpy as np

FAMILY = "F4"
PARENT = "001"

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


# ---------------------------------------------------------------- hints (search-order only; verified)
HINTS = {((1, False), (1, False), 0): [(('x', ('-', '-'), 0, 0, 0, 'y', 0, 0, 'marg', 0, (), (0,)),
                                [('vx', 'xo0'), ('vx', 'xo0', 'yo0'), (), ('vy',), ('vx', 'yo0'),
                                 ('vx', 'vy', 'yo0'), ('xo0',), ('vy', 'xo0'), ('vx', 'vy', 'xo0', 'yo0')]),
                               (('x', ('-', '-'), 0, 0, 0, 'y', 0, 0, 'marg', 0, (), (0,)),
                                [('vx',), ('vx', 'yo0'), ('xo0',), ('vy', 'xo0'), ('vx', 'xo0', 'yo0'),
                                 ('vx', 'vy', 'xo0', 'yo0'), (), ('vy',), ('vx', 'vy', 'yo0')])],
 ((1, False), (1, False), 1): [(('x', ('-', '-'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (), (0,)),
                                [('b0', 'vx', 'xo0'), ('b0', 'vx', 'xo0', 'yo0'), ('b0',), ('b0', 'vy'),
                                 ('b0', 'vx', 'yo0'), ('b0', 'vx', 'vy', 'yo0'), ('b0', 'xo0'),
                                 ('b0', 'vy', 'xo0'), ('b0', 'vx', 'vy', 'xo0', 'yo0')]),
                               (('x', ('-', '-'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (), (0,)),
                                [('b0', 'vx'), ('b0', 'vx', 'yo0'), ('b0', 'xo0'), ('b0', 'vy', 'xo0'),
                                 ('b0', 'vx', 'xo0', 'yo0'), ('b0', 'vx', 'vy', 'xo0', 'yo0'), ('b0',),
                                 ('b0', 'vy'), ('b0', 'vx', 'vy', 'yo0')])],
 ((1, False), (2, True), 1): [(('x', ('-', 'anc'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1)),
                               [('b0', 'xo0'), ('b0', 'vx', 'vy', 'xo0'), ('b0',), ('b0', 'xo0', 'yo1'),
                                ('b0', 'vx', 'vy', 'yo1'), ('b0', 'vx'), ('b0', 'vy', 'yo1'), ('b0', 'vy'),
                                ('b0', 'vx', 'yo1'), ('b0', 'vy', 'xo0'), ('b0', 'vx', 'xo0', 'yo1')])],
 ((1, False), (2, True), 2): [(('x', ('-', 'anc'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1)),
                               [('b0', 'b1'), ('b0', 'b1', 'vx', 'vy'), ('b0', 'b1', 'yo1'),
                                ('b0', 'b1', 'xo0'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo1'),
                                ('b0', 'b1', 'vx', 'xo0'), ('b0', 'b1', 'vy', 'xo0', 'yo1'),
                                ('b0', 'b1', 'vx'), ('b0', 'b1', 'vy', 'yo1'), ('b0', 'b1', 'vy'),
                                ('b0', 'b1', 'vx', 'yo1')])],
 ((2, False), (1, False), 1): [(('x', ('pp', '-'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 0),
                                [('b0',), ('b0', 'vx', 'vy'), ('b0', 'yo0'), ('b0', 'xo1', 'yo0'),
                                 ('b0', 'vx', 'vy', 'xo1'), ('b0', 'vx', 'xo1'), ('b0', 'vy', 'xo1', 'yo0'),
                                 ('b0', 'vy'), ('b0', 'vx', 'yo0'), ('b0', 'vx'), ('b0', 'vy', 'yo0')])],
 ((2, False), (2, True), 0): [(('x', ('pp', 'anc'), 0, 0, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 1),
                               [('xo1',), ('vx', 'vy', 'xo1'), (), ('yo1',), ('vy',), ('vx',), ('xo1', 'yo1'),
                                ('vx', 'yo1'), ('vy', 'yo1'), ('vx', 'vy'), ('vx', 'vy', 'yo1'),
                                ('vx', 'vy', 'xo1', 'yo1'), ('vx', 'xo1'), ('vy', 'xo1'),
                                ('vx', 'xo1', 'yo1'), ('vy', 'xo1', 'yo1')])],
 ((2, False), (2, True), 2): [(('x', ('pp', 'anc'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1), 0),
                               [('b0', 'b1'), ('b0', 'b1', 'vx', 'vy'), ('b0', 'b1', 'yo1'),
                                ('b0', 'b1', 'xo1'), ('b0', 'b1', 'xo1', 'yo1'), ('b0', 'b1', 'vx', 'xo1'),
                                ('b0', 'b1', 'vy', 'xo1'), ('b0', 'b1', 'vy', 'xo1', 'yo1'),
                                ('b0', 'b1', 'vx', 'vy', 'yo1'), ('b0', 'b1', 'vx', 'xo1', 'yo1'),
                                ('b0', 'b1', 'vx', 'vy', 'xo1'), ('b0', 'b1', 'vx', 'vy', 'xo1', 'yo1'),
                                ('b0', 'b1', 'vx'), ('b0', 'b1', 'vy'), ('b0', 'b1', 'vy', 'yo1'),
                                ('b0', 'b1', 'vx', 'yo1')])],
 ((2, True), (1, False), 2): [(('x', ('anc', '-'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1)),
                               [('b0', 'b1', 'xo0', 'xo1'), ('b0', 'b1', 'xo0', 'xo1', 'yo0'),
                                ('b0', 'b1', 'xo0', 'yo0'), ('b0', 'b1', 'vx', 'vy', 'xo0'),
                                ('b0', 'b1', 'vx', 'xo0'), ('b0', 'b1', 'vy', 'xo0', 'yo0'),
                                ('b0', 'b1', 'vy', 'xo0', 'xo1'), ('b0', 'b1', 'vx', 'xo0', 'xo1', 'yo0'),
                                ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1'), ('b0', 'b1', 'vy', 'xo0'),
                                ('b0', 'b1', 'vx', 'xo0', 'yo0')])],
 ((2, True), (2, True), 2): [(('x', ('anc', 'anc'), 0, 1, 0, 'y', 0, 0, 'marg', 0, (0, 2), (0, 2, 1)),
                              [('b0', 'b1', 'xo0', 'xo1'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1'),
                               ('b0', 'b1', 'xo0'), ('b0', 'b1', 'xo0', 'xo1', 'yo1'),
                               ('b0', 'b1', 'vx', 'vy', 'xo0', 'yo1'), ('b0', 'b1', 'vx', 'xo0'),
                               ('b0', 'b1', 'vy', 'xo0', 'yo1'), ('b0', 'b1', 'vy', 'xo0'),
                               ('b0', 'b1', 'vx', 'xo0', 'yo1'), ('b0', 'b1', 'xo0', 'yo1'),
                               ('b0', 'b1', 'vx', 'vy', 'xo0'), ('b0', 'b1', 'vx', 'vy', 'xo0', 'xo1', 'yo1'),
                               ('b0', 'b1', 'vx', 'xo0', 'xo1'), ('b0', 'b1', 'vy', 'xo0', 'xo1', 'yo1'),
                               ('b0', 'b1', 'vy', 'xo0', 'xo1'), ('b0', 'b1', 'vx', 'xo0', 'xo1', 'yo1')])]}


_CHOICE = {}
USE_HINTS = False


def _end_modes(case, E, pe):
    e = case.ends[E]
    if len(e['o']) < 2:
        return ['-']
    if e['ang'] is not None:
        return ['anc']
    if E == pe:
        return ['pp', 'anc'] + ['xor:%d' % k for k in range(len(case.pure))]
    return ['anc'] + ['xor:%d' % k for k in range(len(case.pure))]


def _rule_descs(case):
    """roles-only recipe in priority order: pivot end (a flag-free 3-valent end first), per-end mode,
    the CZ+CH tail iff some end is 3-valent, gauges, free signs; about a hundred frames"""
    three = [E for E in 'xy' if len(case.ends[E]['o']) == 2]
    pes = sorted('xy', key=lambda E: (not (E in three and case.ends[E]['ang'] is None), E))
    tails = [((0, 2), (0, 2, 1)), ((0, 2), (2, 0, 1)), ((1, 3), (0, 2, 1)), ((0, 3), (0, 2, 1)),
             ((1, 2), (0, 2, 1))] if three else [((), (0,))]
    csh = (0, 1) if any(case.ends[E]['ang'] is not None for E in 'xy') else (0,)
    for cshift in csh:
        for pe in pes:
            for mx in _end_modes(case, 'x', pe):
                for my in _end_modes(case, 'y', pe):
                    fsr = range(4) if (mx == 'pp' or my == 'pp') else range(2)
                    for sub, perm in tails:
                        for gz in range(4):
                            for fs in fsr:
                                yield (pe, (mx, my), cshift, gz, 0, 'y', 0, 0, 'marg', 0, sub, perm, fs)


def _search(case, gen, budget, keep):
    """evaluate frames in order (cheap alignment test, Walsh fit only for aligned frames); stop after
    `keep` aligned frames or `budget` frames"""
    best = None
    found = 0
    for i, desc in enumerate(gen):
        if i >= budget or found >= keep:
            break
        r = case.evaluate(desc, maxs=1)
        if r is None:
            continue
        found += 1
        if best is None or r[0] < best[0]:
            best = (r[0], (desc, None), r)
    return best


def choose(case):
    sig = case.signature()
    tried = []
    for desc, sup in (HINTS.get(sig, []) if USE_HINTS else []):
        r = case.evaluate(desc, support_labels=sup, strict=sup is not None)
        if r is not None:
            tried.append((r[0], (desc, sup), r))
    if tried:
        tried.sort(key=lambda x: x[0])
        return tried[0][1], tried[0][2]
    _SWAP[0] = 300
    try:
        best = _search(case, _rule_descs(case), 600, 4)
        if best is None:
            best = _search(case, _fallback_descs(case), 3000, 2)
    finally:
        _SWAP[0] = 1500
    if best is None:
        raise RuntimeError("no aligned class frame")
    return best[1], best[2]


def _fallback_descs(case):
    """wider ordered search space (roles only): every mode pair, Bell orientation, Margolus target/orientation"""
    for pe in 'xy':
        for fm in sorted(case.mode_options(pe), key=lambda f: (('pp' not in f), f)):
            for sub in ((), (0, 2), (1, 3), (0, 3), (1, 2)):
                for perm in itertools.permutations(range(len(sub) + 1)):
                    for gz in range(4):
                        for bell in range(2):
                            for t in 'xy':
                                for orient in (0, 1):
                                    yield (pe, fm, 0, gz, bell, t, 0, 0, 'marg', orient, sub, perm)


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
            out.append(('rz', o[1], t))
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


def build(ctx):
    case = Case(int(ctx.n_data), ctx.roles, [int(s) for s in ctx.states], np.asarray(ctx.h))
    key = (str(ctx.case), int(ctx.n_data), tuple(case.states))
    r = None
    if key in _CHOICE:
        desc, sup = _CHOICE[key]
        r = case.evaluate(desc, support_labels=sup)
    if r is None:
        desc, r = choose(case)
        _CHOICE[key] = desc
    _, F, nq, terms, ph = r
    R = rotation_ops(case.L, terms, ph, float(ctx.theta))
    gl = basic(full_ops(F, R))
    err = check_exact(case, gl, nq, float(ctx.theta))
    if not err < 1e-9:
        raise RuntimeError("emission check failed: %g" % err)
    b = ctx.new_builder()
    anc = b.alloc(nq - case.n) if nq > case.n else []
    for o in gl:
        if o[0] == 'rz':
            b.rz(o[1], o[2])
        else:
            getattr(b, o[0])(*o[1:])
    if anc:
        b.free(anc)
    return b
