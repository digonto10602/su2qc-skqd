"""F5 termresynth, second move: plaquette pivot frame with per-corner AND flags and a dark-corner flag on the multiplexor.

SUMMARY: each spin-network plaquette is re-synthesised from ctx.term_matrix in a pivot frame built from its corners: CX fan-out from a pivot link (at a corner away from the pivot the link parity is formed and the recoupling done before the fan-out), per 3-valent corner an rccx flag r = e AND (a == b) (e the outside link, a, b the corner's plaquette links), the recoupling Givens rotation as Ry on the vertex bit controlled by r and one link (2-control Gray walk, 4 CX; or a 3-control walk without r when ancillas are short; r may be uncomputed at once to free its wire), the dark flag T = r AND v (rccx; rc3x at a corner without recoupling), optionally N = AND of the NOT T, then H . (sparse Walsh phase polynomial of the pivot amplitude on frame bits plus flags, rz/rzz on a TSP-ordered parity walk, angles 2 theta w_S) . H and the inverse frame; the variant (pivot, flag set) with the fewest two-qubit gates is kept (2x3 plaq0 77 -> 67, plaq1 86 -> 65; 2x4 plaq0 77 -> 65, plaq1 160 -> 139, plaq2 98 -> 65); hops and diag are the continued H3 term circuits.
WHY: in the theta-free frame W (fan-out, corner rotations, flags; each relative-phase Toffoli is a permutation times a diagonal that never involves the pivot, because every pivot-controlled CX comes first) the generator on the valid image equals X_pivot (x) diag(D) (checked at build time by transporting every coupling through the full op list to 1e-11), D = sum_S w_S Z_S exactly on every constrained entry, so W^dag H_p exp(-i theta sum_S w_S Z_S Z_p) H_p W = exp(-i theta H_gamma) on every valid state of both sectors and every theta, the diagonals cancelling between W and W^dag.
DISCOVERY: in the spin-network pivot frame a plaquette's zero-amplitude ("dark") states are exactly the OR over 3-valent corners of e AND v AND (a == b) (e the outside link, v the recoupled vertex bit, a, b the corner's plaquette links); on the bright states |D| depends only on the fanned-out link bits and the sign on outside links as well (2x4 plaq1: 16 Walsh terms on 5 bits once the dark set is a flag, against 377 terms on the 11 raw bits).
DISCOVERY: the flag r = e AND (a == b) serves twice: the recoupling is Ry on v controlled by r and the pivot (4 CX instead of an 8-CX 3-control walk) and the dark flag is T = r AND v (3 CX instead of 6); at 2x3 plaq1 the multiplexor needs 12 Walsh terms with N = NOT OR T as control and 15 with T1, T2 directly, and the latter is cheaper overall (65 two-qubit gates).
DISCOVERY: dark corners co-occur in every combination (2x4 plaq1: all 16 patterns of the four T flags appear), so the flag must be an OR; with only 7 ancillas the 2x4 plaq1 frame can keep at most one r flag alive, and uncomputing r right after T (13 CX per corner and side instead of 14 for the r-free walk) is worth 4 gates there.
"""
FAMILY = "termresynth"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:*", "pair:*", "group:plaqs"]
RULES = ["exp_conj_frame", "exp_agree_on_invariant", "exp_xt_diag", "exp_sum_commuting", "zz_on_parity_wire",
         "rzz_as_cx_rz_cx", "perm_conj_diagonal", "relphase_cancel", "compose_exact_on_invariant"]

import itertools

import numpy as np
from scipy.optimize import linprog

_CACHE = {}
TOL = 1e-11
MAX_MUX_BITS = 9
PI = float(np.pi)


def _bit(x, q):
    return (x >> q) & 1


# ------------------------------------------------------------------------------------------------ data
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


# ------------------------------------------------------------------------------------------------ frame transport
# abstract ops: ('cx', c, t) | ('mcx', ((c, l), ...), t)  (2 or 3 literal controls, emitted as a relative-phase Toffoli)
#               ('mry', ((c, l), ...), k, phi)  (Ry(phi) on k where every literal (wire c has value l) holds)
def _lit_ok(code, lits):
    for c, l in lits:
        if _bit(code, c) != l:
            return False
    return True


class _Frame:
    """The generator as a dict of rows {row: {col: value}} transported through the frame, and the image Vp of the valid
    codes (grown by the partners a rotation mixes in)."""

    def __init__(self, adj, valid):
        self.E = {}
        for (x, y), v in adj.items():
            self.E.setdefault(int(x), {})[int(y)] = v
        self.Vp = set(int(c) for c in valid)

    def apply(self, op):
        if op[0] == "mry":
            self._rot(op[1], op[2], op[3])
            return
        if op[0] == "cx":
            c, t = op[1], op[2]

            def f(x):
                return x ^ (_bit(x, c) << t)
        else:
            lits, t = op[1], op[2]

            def f(x):
                return x ^ ((1 << t) if _lit_ok(x, lits) else 0)
        E2 = {}
        for r, row in self.E.items():
            E2[f(r)] = {f(c): v for c, v in row.items()}
        self.E = E2
        self.Vp = {f(x) for x in self.Vp}

    def _rot(self, lits, k, phi):
        c, s = float(np.cos(phi / 2)), float(np.sin(phi / 2))
        E, Vp = self.E, self.Vp
        pairs = {t & ~(1 << k) for t in set(E) | Vp if _lit_ok(t, lits)}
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
                    if col in E:
                        E[col].pop(t, None)
                for col, v in new.items():
                    E.setdefault(col, {})[t] = v
                E[t] = new
            if t0 in Vp or t1 in Vp:
                Vp.add(t0)
                Vp.add(t1)

    def pivot_table(self, piv):
        """{pivot-0 frame code: D} if every coupling is the pivot partner with a symmetric value, else None."""
        E, Vp = self.E, self.Vp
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
        return D


# ------------------------------------------------------------------------------------------------ star-frame probe
def _needs(E, Vp, k, sigma, piv):
    need, forbid = {}, set()
    for t0 in [t for t in Vp if _bit(t, piv) == sigma and not _bit(t, k)]:
        t1 = t0 | (1 << k)
        r0, r1 = E.get(t0, {}), E.get(t1, {})
        if not r0 and not r1:
            continue
        if t1 not in Vp:
            forbid.add(t0)
            continue
        ang, ok = None, True
        for sc in set(r0) | set(r1):
            v0, v1 = r0.get(sc, 0.0), r1.get(sc, 0.0)
            if abs(v0) > 1e-12 and abs(v1) > 1e-12:
                a = -2.0 * float(np.arctan2(v1, v0)) + (PI if _bit(sc, k) else 0.0)
                a = a - 2 * PI * float(np.round(a / (2 * PI)))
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


def _star_probe(adj, valid, piv, fan, vbs, nd):
    """Star fan-out from the pivot, then greedy class-controlled Givens rotations until every coupling is a pivot flip:
    (rotations [(k, sigma, pat, phi)], D) or None.  Used only to read the corner rotations and the dark set."""
    F = _Frame(adj, valid)
    for q in fan:
        F.apply(("cx", piv, q))
    rots = []
    for _ in range(12):
        best = None
        for k in vbs:
            for sigma in (0, 1):
                need, forbid = _needs(F.E, F.Vp, k, sigma, piv)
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
        F.apply(("mry", tuple(sorted(pat.items())) + ((piv, sigma),), k, ang))
        rots.append(best[1])
    D = F.pivot_table(piv)
    if D is None:
        return None
    return rots, D


def _dark_terms(D, cand, maxk=4):
    """Greedy cover of the zero set of D by AND-terms (dicts bit: value) of at most maxk literals that vanish nowhere on
    the nonzero entries."""
    ks = np.array(list(D.keys()), dtype=np.int64)
    vs = np.array([D[int(k)] for k in ks])
    z = np.abs(vs) < 1e-12
    Z, NZ = ks[z], ks[~z]
    if not len(Z):
        return []
    bits = _min_bits(ks, z.astype(float), cand)
    if bits is None:
        return None
    imps = []
    for kk in range(1, maxk + 1):
        for bs in itertools.combinations(bits, kk):
            for vals in itertools.product((0, 1), repeat=kk):
                m = np.ones(len(NZ), bool)
                for b, v in zip(bs, vals):
                    m &= ((NZ >> b) & 1) == v
                if m.any():
                    continue
                mz = np.ones(len(Z), bool)
                for b, v in zip(bs, vals):
                    mz &= ((Z >> b) & 1) == v
                if mz.any():
                    imps.append((dict(zip(bs, vals)), mz))
    cov = np.zeros(len(Z), bool)
    out = []
    while not cov.all():
        best = max(imps, key=lambda t: ((t[1] & ~cov).sum(), -len(t[0])), default=None)
        if best is None or not (best[1] & ~cov).any():
            return None
        out.append(best[0])
        cov |= best[1]
    return out


def _corners(rots, terms, L, piv):
    """Corner records from the star-frame rotations and dark terms, or None when they do not have the corner form.
    Corner: links (a,) [corner (piv, a)] or (a, b), pos (the two positive non-plaquette literals), v, e, phi."""
    nl = set(L)
    groups = {}
    for t in terms:
        lk = tuple(sorted((q, l) for q, l in t.items() if q in nl))
        pos = tuple(sorted(q for q, l in t.items() if q not in nl and l == 1))
        if len(pos) != 2 or len(t) != len(lk) + 2:
            return None
        groups.setdefault(pos, []).append(lk)
    corners = []
    for pos, lks in groups.items():
        lks = sorted(lks)
        if len(lks) == 1 and len(lks[0]) == 1 and lks[0][0][1] == 0:
            links = (lks[0][0][0],)
        elif len(lks) == 2 and len(lks[0]) == 2 and lks[0][0][1] == 0 and lks[0][1][1] == 0 and \
                [q for q, _ in lks[0]] == [q for q, _ in lks[1]] and lks[1][0][1] == 1 and lks[1][1][1] == 1:
            links = tuple(q for q, _ in lks[0])
        else:
            return None
        corners.append(dict(links=links, pos=pos, v=None, e=None, phi=None))
    byk = {}
    for k, sigma, pat, phi in rots:
        byk.setdefault(k, []).append((sigma, pat, phi))
    for k, rl in byk.items():
        cs = [c for c in corners if k in c["pos"]]
        if len(cs) != 1:
            return None
        c = cs[0]
        e = [q for q in c["pos"] if q != k][0]
        if len(c["links"]) == 1:
            want = [(1, {e: 1, c["links"][0]: 0})]
        else:
            a, b = c["links"]
            want = [(0, {e: 1, a: 1, b: 1}), (1, {e: 1, a: 0, b: 0})]
        got = sorted((s, tuple(sorted(p.items()))) for s, p, _ in rl)
        if got != sorted((s, tuple(sorted(p.items()))) for s, p in want):
            return None
        phis = {round(f, 9) for _, _, f in rl}
        if len(phis) != 1:
            return None
        c.update(v=k, e=e, phi=rl[0][2])
    return corners


# ------------------------------------------------------------------------------------------------ construction
def _construct(piv, L, corners, anc, rmode, dmode):
    """Abstract op list of the frame W, the flag wires (role, wire) and the link-wire contents, or None.
    rmode[i] in ('r', 'gray') for the rotating corners (index in corners); dmode in ('none', 'T', 'N')."""
    ops, flags = [], []
    free = list(anc)
    content = {l: 1 << L.index(l) for l in L}

    def take():
        if not free:
            raise IndexError
        return free.pop(0)

    def mask(*ls):
        m = 0
        for l in ls:
            m ^= 1 << L.index(l)
        return m

    def provide(target):
        """a link wire (not the pivot) that holds the parity `target`, adding CX among non-pivot link wires."""
        others = [l for l in L if l != piv]
        best = None
        for q in others:
            rest = [l for l in others if l != q]
            for n in range(0, len(rest) + 1):
                for S in itertools.combinations(rest, n):
                    m = content[q]
                    for s in S:
                        m ^= content[s]
                    if m == target and (best is None or n < len(best[1])):
                        best = (q, S)
                if best is not None:
                    break
        if best is None:
            return None
        q, S = best
        for s in S:
            ops.append(("cx", s, q))
            content[q] ^= content[s]
        return q

    T_wires = []

    def corner_ops(i, c, par, ctrl):
        """rotation (if any) and dark flag of corner c; par = wire with the corner parity (literal 0 = equal links),
        ctrl = (wire, value) such that ctrl AND e AND par-equal is the 3-AND of the corner's links."""
        if c["v"] is not None and c["phi"] is not None:
            e = c["e"]
            if rmode[i] in ("r", "ru"):
                r = take()
                ops.append(("mcx", ((e, 1), (par, 0)), r))
                ops.append(("mry", ((r, 1), ctrl), c["v"], c["phi"]))
                if dmode != "none":
                    t = take()
                    ops.append(("mcx", ((r, 1), (c["v"], 1)), t))
                    flags.append(("T", t))
                    T_wires.append(t)
                if rmode[i] == "ru":               # uncompute the flag at once: its wire is free again
                    ops.append(("mcx", ((e, 1), (par, 0)), r))
                    free.insert(0, r)
                else:
                    flags.append(("r", r))
                return
            ops.append(("mry", ((e, 1), (par, 0), ctrl), c["v"], c["phi"]))
        if dmode != "none":
            t = take()
            ops.append(("mcx", tuple(sorted([(q, 1) for q in c["pos"]])) + ((par, 0),), t))
            flags.append(("T", t))
            T_wires.append(t)

    try:
        done = set()
        # (1) recoupling at corners away from the pivot, before the fan-out
        for i, c in enumerate(corners):
            if len(c["links"]) == 2 and c["phi"] is not None:
                a, b = c["links"]
                if content[a] != mask(a) or content[b] != mask(b):
                    return None
                ops.append(("cx", a, b))
                content[b] ^= content[a]
                corner_ops(i, c, b, (a, 1))
                done.add(i)
        # (2) fan-out from the pivot onto the untouched link wires
        for l in L:
            if l != piv and content[l] == mask(l):
                ops.append(("cx", piv, l))
                content[l] ^= content[piv]
        # (3) corners at the pivot, then (4) the remaining corners
        order = [i for i, c in enumerate(corners) if i not in done and len(c["links"]) == 1] + \
                [i for i, c in enumerate(corners) if i not in done and len(c["links"]) == 2]
        for i in order:
            c = corners[i]
            if len(c["links"]) == 1:
                par = provide(mask(piv, c["links"][0]))
                ctrl = (piv, 1)
            else:
                if c["phi"] is not None:
                    return None
                par = provide(mask(*c["links"]))
                ctrl = None
            if par is None:
                return None
            corner_ops(i, c, par, ctrl)
        # (5) N = AND of NOT T (one rccx / rc3x, or rc3x then rccx for four flags)
        if dmode == "N" and len(T_wires) >= 2:
            lits = [(t, 0) for t in T_wires]
            while len(lits) > 1:
                grp, lits = lits[:3], lits[3:]
                n = take()
                ops.append(("mcx", tuple(grp), n))
                if lits:
                    lits = [(n, 1)] + lits
                    flags.append(("a", n))
                else:
                    flags.append(("N", n))
    except IndexError:
        return None
    return ops, flags


def _apply_ops_codes(ops, codes):
    """Classical action of the non-rotation ops on an array of codes (rotations skipped)."""
    x = codes.copy()
    for op in ops:
        if op[0] == "cx":
            x ^= ((x >> op[1]) & 1) << op[2]
        elif op[0] == "x":
            x ^= np.int64(1) << op[1]
        elif op[0] == "mcx":
            m = np.ones(len(x), bool)
            for c, l in op[1]:
                m &= ((x >> c) & 1) == l
            x ^= m.astype(np.int64) << op[2]
    return x


# ------------------------------------------------------------------------------------------------ Walsh support
def _determined(ks, vs, bits):
    proj = np.zeros(len(ks), dtype=np.int64)
    for i, q in enumerate(bits):
        proj |= ((ks >> q) & 1) << i
    o = np.lexsort((vs, proj))
    p, v = proj[o], vs[o]
    same = p[1:] == p[:-1]
    return not np.any(np.abs(v[1:] - v[:-1])[same] > 1e-10)


def _min_bits(ks, vs, order):
    """Drop bits in the given order (first = least wanted) while the table stays determined."""
    bits = [q for q in order if len(np.unique((ks >> q) & 1)) > 1]
    if not _determined(ks, vs, bits):
        return None
    for q in list(bits):
        trial = [b for b in bits if b != q]
        if _determined(ks, vs, trial):
            bits = trial
    return bits


def _walsh(ks, vs, bits, iters=10, eps=1e-3):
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
        return None
    out = {}
    for S, x in zip(cols, best[1]):
        if abs(x) > 1e-12:
            out[frozenset(bits[i] for i in range(n) if (S >> i) & 1)] = float(x)
    return out


# ------------------------------------------------------------------------------------------------ parity walk
def _tsp_walk(terms, restarts=24, seed=0):
    """Closed walk from the empty set through the term sets (one CX q -> t per step, rz at a visited term), 2-opt /
    or-opt, then terms whose detour costs >= 2 become one rzz(q, t).  Ops: ('cx', q), ('rz', S), ('rzz', q, S)."""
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


def _indicator_walsh(lits):
    """Walsh coefficients of the indicator of a literal conjunction: {frozenset(wires): coefficient}."""
    fw = {}
    for S in itertools.product((0, 1), repeat=len(lits)):
        c = 1.0
        for (q, l), s_ in zip(lits, S):
            c *= 0.5 * ((-1) ** l if s_ else 1.0)
        fw[frozenset(q for (q, _), s_ in zip(lits, S) if s_)] = c
    return fw


_WALK_MEMO = {}


def _ind_walk(lits):
    key = tuple(q for q, _ in lits)
    if key not in _WALK_MEMO:
        _WALK_MEMO[key] = _tsp_walk(list(_indicator_walsh(lits)))
    return _WALK_MEMO[key]


def _op_cost(op):
    if op[0] == "cx":
        return 1
    if op[0] == "x":
        return 0
    if op[0] == "mcx":
        return 3 if len(op[1]) == 2 else 6
    return _walk_cost(_ind_walk(op[1]))


def _mux_cached(ks, vs, mb, memo):
    """Walsh support and parity walk of the table projected on the bits mb, memoised on the projected table (flag
    wires differ between variants, the projected functions often do not)."""
    proj = np.zeros(len(ks), dtype=np.int64)
    for i, q in enumerate(mb):
        proj |= ((ks >> q) & 1) << i
    pts, idx = np.unique(proj, return_index=True)
    key = (len(mb), pts.tobytes(), np.round(vs[idx], 12).tobytes())
    if key not in memo:
        pos = list(range(len(mb)))
        w = _walsh(proj, vs, pos)
        memo[key] = None if w is None else (w, _tsp_walk(list(w)))
    if memo[key] is None:
        return None
    w, plan = memo[key]
    wm = {frozenset(mb[i] for i in S): x for S, x in w.items()}
    pm = []
    for o in plan:
        if o[0] == "cx":
            pm.append(("cx", mb[o[1]]))
        elif o[0] == "rz":
            pm.append(("rz", frozenset(mb[i] for i in o[1])))
        else:
            pm.append(("rzz", mb[o[1]], frozenset(mb[i] for i in o[2])))
    return wm, pm


# ------------------------------------------------------------------------------------------------ analysis
def _analyse(ctx, name):
    key = (ctx.Lx, name)
    if key in _CACHE:
        return _CACHE[key]
    nd = ctx.n_data
    anc = list(range(nd, ctx.n_wires))
    adj, valid = _entries(ctx, name)
    flips = sorted({x ^ y for x, y in adj})
    common, anyf = flips[0], 0
    for f in flips:
        common &= f
        anyf |= f
    L = [q for q in range(nd) if _bit(common, q)]
    vbs = [q for q in range(nd) if _bit(anyf, q) and not _bit(common, q)]
    best, ties = None, []
    memo = {}
    for piv in L:
        fan = [q for q in L if q != piv]
        pr = _star_probe(adj, valid, piv, fan, vbs, nd)
        if pr is None:
            continue
        rots, Dstar = pr
        terms = _dark_terms(Dstar, [q for q in range(nd) if q != piv])
        if terms is None:
            continue
        corners = _corners(rots, terms, L, piv)
        if corners is None:
            continue
        rot_idx = [i for i, c in enumerate(corners) if c["phi"] is not None]
        # the data frame (fan-out + rotations) is the same for every flag variant: transport once
        base = _construct(piv, L, corners, anc, {i: "gray" for i in rot_idx}, "none")
        if base is None:
            continue
        F = _Frame(adj, valid)
        for op in base[0]:
            F.apply(op)
        D = F.pivot_table(piv)
        if D is None:
            continue
        ks0 = np.array(list(D.keys()), dtype=np.int64)
        vs0 = np.array([D[int(k)] for k in ks0])
        # every (rotation mode, dark mode) variant; variants with the same flag functions (same dark mode, same
        # corners keeping r alive) share the multiplexor, so only the cheapest frame of each group is evaluated
        groups = {}
        for rm in itertools.product(("r", "ru", "gray"), repeat=len(rot_idx)):
            rmode = dict(zip(rot_idx, rm))
            for dmode in ("N", "T", "none"):
                if dmode == "none" and "ru" in rm:
                    continue
                built = _construct(piv, L, corners, anc, rmode, dmode)
                if built is None:
                    continue
                fc = 2 * sum(_op_cost(op) for op in built[0])
                gk = (dmode, tuple(i for i in rot_idx if rmode[i] == "r"))
                if gk not in groups or fc < groups[gk][0]:
                    groups[gk] = (fc, built)
        for gk, (frame_cost, (ops, flags)) in sorted(groups.items(), key=lambda t: (t[1][0], t[0])):
            # flag values on the final frame codes: undo the link CX of the frame, replay the classical ops
            pre = ks0.copy()
            for op in reversed([op for op in ops if op[0] == "cx"]):
                pre ^= ((pre >> op[1]) & 1) << op[2]
            ks = _apply_ops_codes(ops, pre)
            if np.any((ks & ((1 << nd) - 1)) != ks0):
                continue
            data = [q for q in range(nd) if q != piv]
            fw = [w for _, w in flags]
            orders = [data + fw]
            rw = [w for r_, w in flags if r_ == "r"]
            if rw:
                orders.append(data + [w for w in fw if w not in rw])
                orders.append(rw + data + [w for w in fw if w not in rw])
            for order in orders:
                mb = _min_bits(ks, vs0, order)
                if mb is None or len(mb) > MAX_MUX_BITS:
                    continue
                if best is not None and frame_cost + len(mb) > best[0]:
                    continue
                mux = _mux_cached(ks, vs0, mb, memo)
                if mux is None:
                    continue
                w, plan = mux
                tot = frame_cost + _walk_cost(plan)
                if best is None or tot <= best[0]:
                    info = dict(piv=piv, ops=ops, w=w, plan=plan, frame_cost=frame_cost)
                    if best is None or tot < best[0]:
                        best, ties = (tot, info), []
                    ties.append(info)
    if best is not None and len(ties) > 1:
        # equal two-qubit counts: the smaller (two-qubit depth, n_1q) of the emitted circuits (theta-free skeleton)
        best = (best[0], min(ties, key=lambda a: _key(_emit(a, CONT_THETA))[1:]))
    if best is not None:
        # independent check of the chosen frame: transport the generator through the full op list (ancillas included)
        a = best[1]
        F = _Frame(adj, valid)
        for op in a["ops"]:
            F.apply(op)
        D = F.pivot_table(a["piv"])
        ok = D is not None
        if ok:
            ks = np.array(list(D.keys()), dtype=np.int64)
            vs = np.array([D[int(k)] for k in ks])
            pred = np.zeros(len(ks))
            for S, x in a["w"].items():
                par = np.zeros(len(ks), dtype=np.int64)
                for q in S:
                    par ^= (ks >> q) & 1
                pred += x * (1.0 - 2.0 * par)
            ok = bool(np.abs(pred - vs).max() < 1e-10)
        if not ok:
            best = None
    out = None if best is None else best[1]
    if out is not None:
        out["cost"] = best[0]
    _CACHE[key] = out
    return out


# ------------------------------------------------------------------------------------------------ emission
def _rccx(a, b, t, inverse=False):
    q = PI / 4
    g = [("h", [t], None), ("p", [t], q), ("cx", [b, t], None), ("p", [t], -q), ("cx", [a, t], None),
         ("p", [t], q), ("cx", [b, t], None), ("p", [t], -q), ("h", [t], None)]
    if inverse:
        g = [(nm, qs, (None if p is None else -p)) for nm, qs, p in reversed(g)]
    return g


def _rc3x(a, b, c, t, inverse=False):
    """Relative-phase 3-control Toffoli (6 CX): a permutation times a diagonal."""
    q = PI / 4
    g = [("h", [t], None), ("p", [t], q), ("cx", [c, t], None), ("p", [t], -q), ("h", [t], None),
         ("cx", [a, t], None), ("p", [t], q), ("cx", [b, t], None), ("p", [t], -q), ("cx", [a, t], None),
         ("p", [t], q), ("cx", [b, t], None), ("p", [t], -q), ("h", [t], None), ("p", [t], q),
         ("cx", [c, t], None), ("p", [t], -q), ("h", [t], None)]
    if inverse:
        g = [(nm, qs, (None if p is None else -p)) for nm, qs, p in reversed(g)]
    return g


def _emit_op(op, inverse):
    if op[0] == "cx":
        return [("cx", [op[1], op[2]], None)]
    if op[0] == "x":
        return [("x", [op[1]], None)]
    if op[0] == "mcx":
        lits, t = op[1], op[2]
        neg = [q for q, l in lits if l == 0]
        g = [("x", [q], None) for q in neg]
        qs = [q for q, _ in lits]
        g += _rccx(qs[0], qs[1], t, inverse) if len(qs) == 2 else _rc3x(qs[0], qs[1], qs[2], t, inverse)
        g += [("x", [q], None) for q in neg]
        return g
    lits, k, phi = op[1], op[2], op[3]
    fw = _indicator_walsh(lits)
    plan = _ind_walk(lits)
    sign = -1.0 if inverse else 1.0
    g = [("rx", [k], PI / 2)]
    g += _emit_walk(plan, k, lambda S: float(sign * phi * fw[S]))
    g += [("rx", [k], -PI / 2)]
    return g


def _cancel_1q(gates, const_ids):
    """Delete adjacent inverse pairs of theta-independent one-qubit gates on one wire (x x, h h, rx(a) rx(-a),
    p(a) p(-a)); const_ids = indices of gates whose parameter is a constant (never a theta-dependent one)."""
    out, last = [], {}
    for i, (nm, qs, p) in enumerate(gates):
        if len(qs) == 1 and (nm in ("x", "h") or (nm in ("rx", "p") and i in const_ids)):
            q = qs[0]
            st = last.get(q)
            if st:
                j = st[-1]
                pj = out[j]
                if pj is not None and len(pj[1]) == 1 and pj[0] == nm and pj[3] and \
                        (nm in ("x", "h") or abs(pj[2] + p) < 1e-12):
                    out[j] = None
                    st.pop()
                    continue
        out.append((nm, qs, p, len(qs) == 1 and (nm in ("x", "h") or (nm in ("rx", "p") and i in const_ids))))
        for q in qs:
            last.setdefault(q, []).append(len(out) - 1)
    return [(nm, qs, p) for g in out if g is not None for nm, qs, p in [g[:3]]]


CONT_THETA = 0.37      # any angle: the gate list and therefore the key do not depend on it


def _key(gates):
    """(n_2q, two-qubit depth, n_1q) of a gate list (one-qubit gates as wires)."""
    lev, n2, n1 = {}, 0, 0
    for nm, qs, _ in gates:
        if len(qs) == 2:
            n2 += 1
            d = max(lev.get(qs[0], 0), lev.get(qs[1], 0)) + 1
            lev[qs[0]] = lev[qs[1]] = d
        else:
            n1 += 1
    return n2, max(lev.values(), default=0), n1


def plaq_ir(ctx, name, theta):
    a = _analyse(ctx, name)
    if a is None:
        return ctx.term_ir(name, theta)
    return _emit(a, theta)


def _emit(a, theta):
    piv, w = a["piv"], a["w"]
    g = []
    for op in a["ops"]:
        g += _emit_op(op, False)
    n0 = len(g)
    g += [("h", [piv], None)]
    g += _emit_walk(a["plan"], piv, lambda S: float(2.0 * theta * w[S]))
    g += [("h", [piv], None)]
    n1 = len(g)
    for op in reversed(a["ops"]):
        g += _emit_op(op, True)
    # frame gates (outside the theta walk) carry constant parameters only
    const_ids = set(range(n0)) | set(range(n1, len(g)))
    return _cancel_1q(g, const_ids)


def build(ctx):
    ir = []
    for f in ctx.factors:
        if f["kind"] == "plaq":
            ir += plaq_ir(ctx, f["name"], f["theta"])
        else:
            ir += ctx.term_ir(f["name"], f["theta"])
    return ir
