"""F5 termresynth, first move: every spin-network plaquette rebuilt directly from its generator matrix.

SUMMARY: each plaquette term is re-synthesised from ctx.term_matrix: CX fan-out from a pivot link onto the other plaquette links, greedy class-controlled Givens rotations (Gray-code uniformly controlled Ry, the class given by the pivot side and 2-3 frame-bit literals) on the recoupled vertex bits until every coupling is a pivot flip, up to two rccx AND-flags on clean ancillas, then H . (sparse Walsh phase polynomial of the pivot amplitude D, rz/rzz on a TSP-ordered parity walk, angles 2 theta w_S) . H and the inverse frame; plaquettes whose multiplexor needs more than 9 control bits (2x4 plaq1) and all other factors keep the continued H3 term circuit.
WHY: in the theta-free frame W (fan-out, Givens rotations, AND-flags) the generator on the span of the valid image equals X_pivot (x) diag(D) (every coupling checked at build time to be the pivot partner, to 1e-11), D = sum_S w_S Z_S exactly on every constrained entry, so W^dag H_p exp(-i theta sum_S w_S Z_S Z_p) H_p W = exp(-i theta H_gamma) on every valid state of both sectors and every theta, and the rccx relative phases are diagonal on wires the middle block only reads, so they cancel.
DISCOVERY: the su2qc wrapper is not needed: on the 2x3 plaquettes one Givens rotation per recoupled vertex bit, controlled by the pivot side and two frame bits (the 3-AND of the corner links seen through the fan-out), puts the generator in X_pivot (x) diag(D) form; 2x3 plaq0 105 -> 77 and plaq1 105 -> 86 two-qubit gates, 2x4 plaq0 105 -> 77.
DISCOVERY: the pivot amplitude D has a 53-term minimal Walsh support on the 7 frame control bits (2x3 plaq0), but two AND-flags (not l1 and not l2; l3 and v9) cut it to about 30 terms; one flag alone gains almost nothing, so flags must be searched in pairs.
"""
FAMILY = "termresynth"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:plaq0", "term:plaq1", "group:plaqs"]
RULES = ["exp_conj_frame", "exp_agree_on_invariant", "exp_xt_diag", "exp_sum_commuting", "zz_on_parity_wire",
         "rzz_as_cx_rz_cx", "perm_conj_diagonal", "relphase_cancel", "compose_exact_on_invariant"]

import itertools

import numpy as np
from scipy.optimize import linprog

_CACHE = {}
TOL = 1e-11
MAX_MUX_BITS = 9      # larger multiplexors: keep the H3 term circuit (build-time bound)
PI = float(np.pi)


# ------------------------------------------------------------------------------------------------ data
def _bit(x, q):
    return (x >> q) & 1


def _entries(ctx, name):
    adj, valid = {}, []
    for twoB in (0, 2):
        cs = np.asarray(ctx.valid_codes(twoB), dtype=np.int64)
        valid.append(cs)
        M = ctx.term_matrix(name, twoB).tocoo()
        for i, j, v in zip(M.row, M.col, M.data):
            v = complex(v)
            if abs(v) > 1e-13:
                if abs(v.imag) > 1e-13:
                    raise ValueError("complex generator entry")
                adj[(int(cs[i]), int(cs[j]))] = v.real
    return adj, np.unique(np.concatenate(valid))


# ------------------------------------------------------------------------------------------------ frame
def _frame_code(x, piv, fanmask):
    return x ^ (((x >> piv) & 1) * fanmask)


def _rotate(E, Vp, k, sigma, piv, pat, phi):
    """Apply Ry(phi) on bit k to every pair (t, t | 1<<k) with pivot bit sigma and frame bits matching pat:
    H -> W H W^T on the dict-of-rows E (couplings only flip the pivot).  Vp grows by the pair partners."""
    c, s = float(np.cos(phi / 2)), float(np.sin(phi / 2))
    rows = set(E) | set(Vp)
    pairs = set()
    for t in rows:
        if _bit(t, piv) == sigma and all(_bit(t, q) == v for q, v in pat.items()):
            pairs.add(t & ~(1 << k))
    for t0 in pairs:
        t1 = t0 | (1 << k)
        r0, r1 = E.get(t0, {}), E.get(t1, {})
        n0, n1 = {}, {}
        for col in set(r0) | set(r1):
            a, b = r0.get(col, 0.0), r1.get(col, 0.0)
            x, y = c * a - s * b, s * a + c * b
            if abs(x) > 1e-14:
                n0[col] = x
            if abs(y) > 1e-14:
                n1[col] = y
        for t, old, new in ((t0, r0, n0), (t1, r1, n1)):
            for col in old:
                E[col].pop(t, None)
            for col, v in new.items():
                E.setdefault(col, {})[t] = v
            E[t] = new
        if t0 in Vp or t1 in Vp:
            Vp.add(t0)
            Vp.add(t1)


def _needs(E, Vp, k, sigma, piv):
    """Pairs on side sigma along bit k: {t0: angle} that need a Givens rotation, and the set of forbidden pairs."""
    need, forbid = {}, set()
    for t0 in [t for t in Vp if _bit(t, piv) == sigma and not _bit(t, k)]:
        t1 = t0 | (1 << k)
        r0, r1 = E.get(t0, {}), E.get(t1, {})
        if not r0 and not r1:
            continue
        if t1 not in Vp:
            forbid.add(t0)
            continue
        ang = None
        ok = True
        for sc in set(r0) | set(r1):
            v0, v1 = r0.get(sc, 0.0), r1.get(sc, 0.0)
            if abs(v0) > 1e-12 and abs(v1) > 1e-12:
                a = -2.0 * float(np.arctan2(v1, v0)) + (PI if _bit(sc, k) else 0.0)
                a = a - 2 * PI * float(np.round(a / (2 * PI)))                  # Ry(a + 2 pi) = -Ry(a): sign only
                if a <= -PI + 1e-9:
                    a += 2 * PI
                if ang is not None and abs(ang - a) > 1e-8:
                    ok = False
                ang = a
        if ang is not None and ok and abs(ang) > 1e-9:
            need[t0] = ang
        else:
            forbid.add(t0)
    return need, forbid


def _find_pat(codes_in, codes_out, cand, maxk=4):
    """Smallest set of literals (bit: value) true on every code of codes_in and false on every code of codes_out."""
    cin = np.asarray(sorted(codes_in), dtype=np.int64)
    cout = np.asarray(sorted(codes_out), dtype=np.int64)
    const = [q for q in cand if np.all(((cin >> q) & 1) == ((cin[0] >> q) & 1))]
    for kk in range(0, min(maxk, len(const)) + 1):
        for bits in itertools.combinations(const, kk):
            m = 0
            for q in bits:
                m |= 1 << q
            val = int(cin[0]) & m
            if len(cout) and np.any((cout & m) == val):
                continue
            return {q: _bit(val, q) for q in bits}
    return None


def _frame(adj, valid, piv, fan, vbs, nd):
    """Fan-out from the pivot, then greedy class-controlled Givens rotations on the vertex bits until every coupling is
    a pivot flip.  Returns (rotations [(k, sigma, pat, phi)], D {pivot-0 frame code: value or None}) or None."""
    fanmask = sum(1 << q for q in fan)
    E = {}
    for (x, y), v in adj.items():
        E.setdefault(int(_frame_code(x, piv, fanmask)), {})[int(_frame_code(y, piv, fanmask))] = v
    Vp = set(int(c) for c in _frame_code(valid, piv, fanmask))
    rots = []
    for _ in range(12):
        best = None
        for k in vbs:
            for sigma in (0, 1):
                need, forbid = _needs(E, Vp, k, sigma, piv)
                if not need:
                    continue
                groups = {}
                for t, a in sorted(need.items()):
                    groups.setdefault(round(a, 7), (a, []))[1].append(t)
                for g_, (ang, cls) in sorted(groups.items()):
                    out = list(forbid) + [t for t, a in need.items() if round(a, 7) != g_]
                    pat = _find_pat(cls, out, [q for q in range(nd) if q not in (piv, k)])
                    if pat is None:
                        continue
                    sc = (len(pat), -len(cls))
                    if best is None or sc < best[0]:
                        best = (sc, (k, sigma, pat, ang))
        if best is None:
            break
        k, sigma, pat, ang = best[1]
        _rotate(E, Vp, k, sigma, piv, pat, ang)
        rots.append(best[1])
    # D and the residual: every coupling must be the pivot partner
    D = {}
    for t in {x & ~(1 << piv) for x in Vp | set(E)}:
        u = t | (1 << piv)
        rt, ru = E.get(t, {}), E.get(u, {})
        if any(col != u and abs(v) > TOL for col, v in rt.items()) or \
                any(col != t and abs(v) > TOL for col, v in ru.items()):
            return None
        if t in Vp or u in Vp:
            v = rt.get(u, 0.0)
            if abs(v - ru.get(t, 0.0)) > TOL or ((t not in Vp or u not in Vp) and abs(v) > TOL):
                return None
            D[t] = float(v) if (t in Vp and u in Vp) else 0.0
    return rots, D


# ------------------------------------------------------------------------------------------------ Walsh support
def _table(D, feats):
    """Constrained entries as (codes, values) with feature bits appended: feats = [(bit position, a, la, c, lc)]."""
    ks = np.array([k for k, v in D.items() if v is not None], dtype=np.int64)
    vs = np.array([D[int(k)] for k in ks])
    for fb, a, la, c, lc in feats:
        f = ((((ks >> a) & 1) == la) & (((ks >> c) & 1) == lc)).astype(np.int64)
        ks = ks | (f << fb)
    return ks, vs


def _determined(ks, vs, bits):
    proj = np.zeros(len(ks), dtype=np.int64)
    for i, q in enumerate(bits):
        proj |= ((ks >> q) & 1) << i
    o = np.lexsort((vs, proj))
    p, v = proj[o], vs[o]
    same = p[1:] == p[:-1]
    return not np.any(np.abs(v[1:] - v[:-1])[same] > 1e-10)


def _min_bits(ks, vs, cand):
    """Greedy minimal set of bits that determines the table (drop bits one at a time, last first)."""
    bits = [q for q in cand if len(np.unique((ks >> q) & 1)) > 1]
    if not _determined(ks, vs, bits):
        raise ValueError("table not determined by the candidate bits")
    for q in sorted(bits, reverse=True):
        trial = [b for b in bits if b != q]
        if _determined(ks, vs, trial):
            bits = trial
    return bits


def _walsh(ks, vs, bits, iters=10, eps=1e-3):
    """Sparse Walsh expansion of the table over `bits` (reweighted L1 with an exact refit): {frozenset: w}."""
    n = len(bits)
    proj = np.zeros(len(ks), dtype=np.int64)
    for i, q in enumerate(bits):
        proj |= ((ks >> q) & 1) << i
    pts, idx = np.unique(proj, return_index=True)
    rhs = vs[idx]
    cols = np.arange(1 << n, dtype=np.int64)
    par = np.zeros((len(pts), len(cols)), dtype=np.int64)
    for i in range(n):
        par ^= ((pts[:, None] >> i) & 1) & ((cols[None, :] >> i) & 1)
    A = 1.0 - 2.0 * par
    nS = len(cols)
    wt = np.ones(nS)
    best = None
    for _ in range(iters):
        r = linprog(np.concatenate([wt, wt]), A_eq=np.hstack([A, -A]), b_eq=rhs, bounds=(0, None), method="highs")
        if r.status != 0:
            break
        w = r.x[:nS] - r.x[nS:]
        supp = np.abs(w) > 1e-9
        x = np.linalg.lstsq(A[:, supp], rhs, rcond=None)[0]
        if np.abs(A[:, supp] @ x - rhs).max() < 1e-12 and (best is None or supp.sum() < best[0]):
            ww = np.zeros(nS)
            ww[supp] = x
            best = (int(supp.sum()), ww)
        wt = 1.0 / (np.abs(w) + eps)
    if best is None:
        raise ValueError("no exact Walsh expansion")
    out = {}
    for S, x in zip(cols, best[1]):
        if abs(x) > 1e-12:
            out[frozenset(bits[i] for i in range(n) if (S >> i) & 1)] = float(x)
    return out


# ------------------------------------------------------------------------------------------------ parity walk
def _tsp_walk(terms, restarts=24, seed=0):
    """Plan for exp(-i sum_S a_S Z_S Z_t) on target t: closed walk from the empty set through the term sets
    (one CX q -> t per step, rz at a visited term), 2-opt / or-opt, then terms whose detour costs >= 2 become one
    rzz(q, t) at a neighbouring visited set.  Ops: ('cx', q), ('rz', S), ('rzz', q, S)."""
    has_empty = frozenset() in terms
    nodes = [frozenset()] + sorted([t for t in terms if t], key=lambda s: (len(s), sorted(s)))
    n = len(nodes)
    Dm = np.array([[len(a ^ b) for b in nodes] for a in nodes])
    rng = np.random.default_rng(seed)

    def tlen(t):
        return int(sum(Dm[t[i], t[(i + 1) % len(t)]] for i in range(len(t))))

    def improve(t):
        L = len(t)
        improved = True
        while improved:
            improved = False
            for i in range(1, L - 1):
                for j in range(i + 1, L):
                    a, b, c, d = t[i - 1], t[i], t[j], t[(j + 1) % L]
                    if Dm[a, c] + Dm[b, d] < Dm[a, b] + Dm[c, d]:
                        t[i:j + 1] = t[i:j + 1][::-1]
                        improved = True
            for i in range(1, L):
                x, p, q = t[i], t[i - 1], t[(i + 1) % L]
                gain = Dm[p, x] + Dm[x, q] - Dm[p, q]
                rest = t[:i] + t[i + 1:]
                bestj, bestd = None, 0
                for j in range(len(rest)):
                    a, b = rest[j], rest[(j + 1) % len(rest)]
                    dd = Dm[a, x] + Dm[x, b] - Dm[a, b] - gain
                    if dd < bestd:
                        bestj, bestd = j, dd
                if bestj is not None:
                    t[:] = rest[:bestj + 1] + [x] + rest[bestj + 1:]
                    improved = True
                    break
        return t

    best = None
    for r in range(restarts):
        un = set(range(1, n))
        t = [0]
        while un:
            cur = t[-1]
            dm = min(Dm[cur, j] for j in un)
            c = sorted(j for j in un if Dm[cur, j] == dm)
            t.append(c[int(rng.integers(len(c)))] if r else c[0])
            un.discard(t[-1])
        t = improve(t)
        k = t.index(0)
        t = t[k:] + t[:k]
        kept, rz_at = list(t), {}
        changed = True
        while changed:
            changed = False
            for i in range(1, len(kept)):
                x, p, q = kept[i], kept[i - 1], kept[(i + 1) % len(kept)]
                if Dm[p, x] + Dm[x, q] - Dm[p, q] >= 2:
                    anc = [y for y in kept if y != x and Dm[x, y] == 1]
                    if anc:
                        rz_at.setdefault(anc[0], []).append(x)
                        kept.pop(i)
                        changed = True
                        break
        cost = tlen(kept) + sum(len(v) for v in rz_at.values())
        if best is None or cost < best[0]:
            best = (cost, kept, rz_at)
    _, kept, rz_at = best
    ops, A = [], frozenset()
    for pos, k in enumerate(kept + [0]):
        tgt = nodes[k]
        for q in sorted(A ^ tgt):
            ops.append(("cx", q))
        A = tgt
        if pos == len(kept):
            break
        if pos > 0 or has_empty:
            ops.append(("rz", A))
        for x in rz_at.get(k, []):
            ops.append(("rzz", next(iter(nodes[x] ^ A)), nodes[x]))
    return ops


def _walk_cost(plan):
    return sum(1 for o in plan if o[0] != "rz")


def _emit_walk(plan, t, angle_of):
    g = []
    for o in plan:
        if o[0] == "cx":
            g.append(("cx", [o[1], t], None))
        elif o[0] == "rz":
            g.append(("rz", [t], angle_of(o[1])))
        else:
            g.append(("rzz", [o[1], t], angle_of(o[2])))
    return g


# ------------------------------------------------------------------------------------------------ analysis
def _rotation_walsh(piv, sigma, pat):
    rbits = [piv] + sorted(pat)
    lit = {piv: sigma}
    lit.update(pat)
    fw = {}
    for S in itertools.product((0, 1), repeat=len(rbits)):
        c = 1.0
        for q, s_ in zip(rbits, S):
            c *= 0.5 * ((-1) ** lit[q] if s_ else 1.0)
        fw[frozenset(q for q, s_ in zip(rbits, S) if s_)] = c
    return fw


def _analyse(ctx, name):
    key = (ctx.Lx, name)
    if key in _CACHE:
        return _CACHE[key]
    nd = ctx.n_data
    adj, valid = _entries(ctx, name)
    flips = sorted({x ^ y for x, y in adj})
    common, anyf = flips[0], 0
    for f in flips:
        common &= f
        anyf |= f
    pl = [q for q in range(nd) if _bit(common, q)]
    vbs = [q for q in range(nd) if _bit(anyf, q) and not _bit(common, q)]
    anc = list(range(nd, ctx.n_wires))
    base = []
    for piv in pl:
        fan = [q for q in pl if q != piv]
        fr = _frame(adj, valid, piv, fan, vbs, nd)
        if fr is None:
            continue
        rots, D = fr
        rot = []
        for k, sigma, pat, phi in rots:
            fw = _rotation_walsh(piv, sigma, pat)
            rot.append((k, phi, fw, _tsp_walk(list(fw))))
        frame_cost = 2 * len(fan) + 2 * sum(_walk_cost(r[3]) for r in rot)
        ks, vs = _table(D, [])
        mbits = _min_bits(ks, vs, [q for q in range(nd) if q != piv])
        if len(mbits) > MAX_MUX_BITS:
            continue
        w = _walsh(ks, vs, mbits)
        plan = _tsp_walk(list(w))
        base.append((frame_cost + _walk_cost(plan), len(base),
                     dict(piv=piv, fan=fan, rot=rot, w=w, plan_mux=plan, feats=[]), D, mbits, frame_cost))
    if not base:
        _CACHE[key] = None
        return None
    base.sort(key=lambda t: (t[0], t[1]))
    best = (base[0][0], base[0][2])
    # AND-flags on clean ancillas (rccx compute + uncompute = 6 CX each) for the cheapest frames
    for total0, _, a0, D, mbits, frame_cost in base[:2]:
        if len(anc) < 2 or len(mbits) > 9:
            break
        singles = []
        for a, c in itertools.combinations(mbits, 2):
            for la, lc in itertools.product((0, 1), repeat=2):
                f1 = [(anc[0], a, la, c, lc)]
                k2, v2 = _table(D, f1)
                singles.append((len(_walsh(k2, v2, list(mbits) + [anc[0]], iters=2)), a, la, c, lc))
        singles.sort()
        top = [t[1:] for t in singles[:8]]
        options = [[f] for f in top] + [[f, g] for f, g in itertools.combinations(top, 2) if f[0::2] != g[0::2]]
        for opt in options:
            feats = [(anc[i],) + tuple(f) for i, f in enumerate(opt)]
            k2, v2 = _table(D, feats)
            w2 = _walsh(k2, v2, list(mbits) + [f[0] for f in feats])
            p2 = _tsp_walk(list(w2))
            tot = frame_cost + _walk_cost(p2) + 6 * len(feats)
            if tot < best[0]:
                a1 = dict(a0)
                a1.update(w=w2, plan_mux=p2, feats=feats)
                best = (tot, a1)
    _CACHE[key] = best[1]
    return best[1]


# ------------------------------------------------------------------------------------------------ emission
def _rccx(a, b, t, inverse=False):
    """Relative-phase Toffoli (the H3 rccx macro): h t, p(pi/4), cx(b,t), p(-pi/4), cx(a,t), p(pi/4), cx(b,t),
    p(-pi/4), h t; the inverse is the reversed list with negated phases."""
    q = PI / 4
    g = [("h", [t], None), ("p", [t], q), ("cx", [b, t], None), ("p", [t], -q), ("cx", [a, t], None),
         ("p", [t], q), ("cx", [b, t], None), ("p", [t], -q), ("h", [t], None)]
    if inverse:
        g = [(nm, qs, (None if p is None else -p)) for nm, qs, p in reversed(g)]
    return g


def _flag(fb, a, la, c, lc, inverse=False):
    g = []
    neg = [q for q, l in ((a, la), (c, lc)) if l == 0]
    g += [("x", [q], None) for q in neg]
    g += _rccx(a, c, fb, inverse)
    g += [("x", [q], None) for q in neg]
    return g


def _rot_gates(r, sign):
    """UCRy on bit k: exp(-i (sign*phi/2) f Y), f = sum fw_S Z_S (the class indicator), Y = Rx(-pi/2) Z Rx(pi/2)."""
    k, phi, fw, plan = r
    g = [("rx", [k], PI / 2)]
    g += _emit_walk(plan, k, lambda S: float(sign * phi * fw[S]))
    g += [("rx", [k], -PI / 2)]
    return g


def plaq_ir(ctx, name, theta):
    a = _analyse(ctx, name)
    if a is None:
        return ctx.term_ir(name, theta)
    piv, fan, w = a["piv"], a["fan"], a["w"]
    g = [("cx", [piv, q], None) for q in fan]
    for r in a["rot"]:
        g += _rot_gates(r, +1)
    for f in a["feats"]:
        g += _flag(*f)
    g += [("h", [piv], None)]
    g += _emit_walk(a["plan_mux"], piv, lambda S: float(2.0 * theta * w[S]))
    g += [("h", [piv], None)]
    for f in reversed(a["feats"]):
        g += _flag(*f, inverse=True)
    for r in reversed(a["rot"]):
        g += _rot_gates(r, -1)
    g += [("cx", [piv, q], None) for q in reversed(fan)]
    return g


def build(ctx):
    ir = []
    for f in ctx.factors:
        if f["kind"] == "plaq":
            ir += plaq_ir(ctx, f["name"], f["theta"])
        else:
            ir += ctx.term_ir(f["name"], f["theta"])
    return ir
