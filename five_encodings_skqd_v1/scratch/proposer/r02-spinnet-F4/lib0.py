"""SUMMARY: walsh-mux: per link, a Clifford+Toffoli frame (s=L xor parity(other links) qutrit labels, Clebsch Ry at 3-valent ends, 3 Margolus + 1 CH) aligns every bright pair onto the link wire, then exact Walsh-sparse X-rotation multiplexors (Gray-code phase gadgets) fitted from ctx.h on the occupied patterns only.
DISCOVERY: In s = L xor parity(other links of the end) variables every end is a qutrit n in {0,1,2} (plus a dark intertwiner after a fixed Clebsch Ry at k=2 ends); the hop is the same two-qutrit move (0,1)<->(1,0), (2,1)<->(1,2), (1,1)<->bright[(0,2),(2,0)] in every link class; only the amplitude (1/2, or 1 for the N=2 pair of even-even classes) and signs vary.
DISCOVERY: Aligning all three bright pairs onto ONE pivot wire needs 3 Toffoli-class gates + 1 CH on (s_x,v_x,s_y,v_y) (BFS-minimal); Margolus (3-CX relative-phase Toffoli) works if its -1 phase is oriented away from the CH input, giving a 32-38 CX frame round trip.
DISCOVERY: The 3-valent sign (-1)^(not x_a and x_b) = Z_{x_b} Z_{g} is linear in the flag g = x_a and x_b, so the rccx flag ancilla also makes the Walsh multiplexor sparse (2x3-hop4: 24 -> 16 terms); a 2-opt Gray tour plus swap search on the don't-care-degenerate Walsh supports saves another 2-4 CX per case.
"""
import itertools
import math

import numpy as np

FAMILY = "F4"
PARENT = "000"

TOL = 1e-9

# ---------------------------------------------------------------- simulator
# state block Psi: (2**nq, m) complex, column k = image of code state k


def _idx(nq):
    return np.arange(2 ** nq)


class _Sp:
    """sparse set of columns: entries (row, col, val)"""

    def __init__(self, rows, cols, vals, m):
        self.r = rows
        self.c = cols
        self.v = vals
        self.m = m


def _apply1(psi, nq, U, q, ctrl=()):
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
    # stay: U[b,b]; move: U[1-b, b]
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


def _phase(psi, nq, fn):
    ii = _idx(nq)
    ph = np.array([fn(int(i)) for i in ii])
    psi *= ph[:, None]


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


# ---------------------------------------------------------------- op list
# ops: ('cx',c,t) ('ccx',a,b,t) ('marg',a,b,t) ('rccx',a,b,t) ('ch',c,t)
#      ('x',q) ('z',q) ('h',q) ('s',q) ('sdg',q) ('t',q) ('tdg',q) ('ry',a,q) ('rz',a,q)


def _sim(psi, nq, op, inv=False):
    nm = op[0]
    if nm == 'cx':
        _apply1(psi, nq, _X, op[2], ((op[1], 1),))
    elif nm == 'ccx':
        _apply1(psi, nq, _X, op[3], ((op[1], 1), (op[2], 1)))
    elif nm == 'x':
        _apply1(psi, nq, _X, op[1])
    elif nm == 'z':
        _apply1(psi, nq, _Z, op[1])
    elif nm == 'h':
        _apply1(psi, nq, _H, op[1])
    elif nm == 's':
        _apply1(psi, nq, _SDG if inv else _S, op[1])
    elif nm == 'sdg':
        _apply1(psi, nq, _S if inv else _SDG, op[1])
    elif nm == 't':
        _apply1(psi, nq, _TDG if inv else _T, op[1])
    elif nm == 'tdg':
        _apply1(psi, nq, _T if inv else _TDG, op[1])
    elif nm == 'ch':
        _apply1(psi, nq, _H, op[2], ((op[1], 1),))
    elif nm == 'ry':
        _apply1(psi, nq, _ry(-op[1] if inv else op[1]), op[2])
    elif nm == 'rz':
        _apply1(psi, nq, _rz(-op[1] if inv else op[1]), op[2])
    elif nm in ('marg', 'rccx'):
        for o in (_expand(op, inv)):
            _sim(psi, nq, o)
    else:
        raise ValueError(nm)


def _expand(op, inv=False):
    """lower marg / rccx into basic ops (forward order); inv -> inverse sequence"""
    nm, a, b, t = op
    if nm == 'marg':
        # Ry(pi/4) cx(b,t) Ry(pi/4) cx(a,t) Ry(-pi/4) cx(b,t) Ry(-pi/4)  == CCX up to a -1 on |a=1,b=0,t=1>
        seq = [('ry', math.pi / 4, t), ('cx', b, t), ('ry', math.pi / 4, t), ('cx', a, t),
               ('ry', -math.pi / 4, t), ('cx', b, t), ('ry', -math.pi / 4, t)]
    else:  # rccx in the qiskit definition
        seq = [('h', t), ('t', t), ('cx', b, t), ('tdg', t), ('cx', a, t), ('t', t),
               ('cx', b, t), ('tdg', t), ('h', t)]
    if inv:
        seq = [_inv(o) for o in reversed(seq)]
    return seq


def _inv(o):
    nm = o[0]
    if nm in ('ry', 'rz'):
        return (nm, -o[1], o[2])
    if nm == 's':
        return ('sdg', o[1])
    if nm == 'sdg':
        return ('s', o[1])
    if nm == 't':
        return ('tdg', o[1])
    if nm == 'tdg':
        return ('t', o[1])
    if nm == 'marg':
        return ('margi',) + o[1:]
    if nm == 'margi':
        return ('marg',) + o[1:]
    return o


def _lower(ops):
    out = []
    for o in ops:
        if o[0] == 'marg':
            out += _expand(o)
        elif o[0] == 'margi':
            out += _expand(('marg',) + o[1:], inv=True)
        else:
            out.append(o)
    return out


def _cx_cost(ops):
    c = 0
    for o in ops:
        c += {'cx': 1, 'ch': 1, 'ccx': 6, 'rccx': 3, 'marg': 3, 'margi': 3}.get(o[0], 0)
    return c


def _rot_count(ops):
    return sum(1 for o in ops if o[0] in ('ry', 'rz') and not _clifford_t(o[1]))


def _clifford_t(a):
    k = a / (math.pi / 4)
    return abs(k - round(k)) < 1e-12


# ---------------------------------------------------------------- Walsh fit


def _chi(S, pts):
    # S: tuple of column positions; pts: (R,k) 0/1 array -> (+1/-1)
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
    """terms: list of frozensets of wires; minimal-ish sum of symmetric differences from {} back to {}"""
    ts = [t for t in terms]
    if not ts:
        return 0, []
    best = None
    if len(ts) <= 7:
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


def _tour(ts, nstart=None):
    """cycle through the empty set and all terms: nearest neighbour from every start, then 2-opt"""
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
    """local search: replace one term by another while the fit stays exact and the Gray cost drops"""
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
                if budget <= 0:
                    return sup
                if fits(t)[0]:
                    sup, cur, improved = t, c, True
                    break
            if improved:
                break
    return sup


_WF = {}


def walsh_fit(points, wires, prefer=()):
    """points: dict pattern(tuple over wires)->real value. returns list of (frozenset(wires), coeff)"""
    key = (tuple(sorted((p, round(v, 12)) for p, v in points.items())), tuple(wires), tuple(prefer))
    if key not in _WF:
        _WF[key] = _walsh_fit(points, wires, prefer)
    return _WF[key]


def _walsh_fit(points, wires, prefer=()):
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
    pref = [i for i, w in enumerate(wires) if w in prefer]
    sets = [keep]
    k2 = sorted(set(keep) | set(pref))
    if k2 != keep:
        sets.append(k2)
    cands = []
    for K in sets:
        d = {}
        for row, v in zip(P[:, K], vals):
            d[tuple(row)] = v
        rp = np.array(list(d), int).reshape(len(d), len(K))
        rv = np.array([d[q] for q in d])
        k = len(K)
        maxw = k if k <= 8 else 4
        allS = [S for r in range(maxw + 1) for S in itertools.combinations(range(k), r)]
        def gcost(sp, K=K, allS=allS):
            ts = [frozenset(K[i] for i in allS[j]) for j in sp]
            return _gray_cost(ts)[0] if len(ts) <= 7 else _tour(ts, 2)[0]
        res = _omp_prune(rp, rv, allS, 3000 if k <= 4 else 300, gcost, 1500)
        if res is None:
            continue
        for t in res:
            cands.append([(frozenset(wires[K[i]] for i in S), xx) for S, xx in t])
    return min(cands, key=lambda t: (_gray_cost([S for S, _ in t])[0], len(t)))


def mux_ops(target, axis, terms, scale):
    """exp(-i * scale * P_target * sum_S c_S Z_S); axis 'z' (rz) or 'y' (ry); CX(w->target) parity network"""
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

def _clebsch(states, h, L, v, o):
    """angle a with Ry(a) mapping the L=1 bright vector of a k=2 end onto v=0"""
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
    return a0

