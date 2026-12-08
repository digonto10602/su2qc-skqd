"""F5 termresynth, third move: plaquette pivot frames with OPEN recoupling walks, junction sharing, cx.diag.cx fusion.

SUMMARY: each spin-network plaquette is re-synthesised in the termresynth 002 pivot frame (CX fan-out from a pivot link, per 3-valent corner the flag r = e AND (a == b), recoupling Ry on the vertex bit v under r AND pivot, dark flag T, optional N, H . sparse Walsh walk on the pivot . H, inverse frame), but every recoupling Ry is emitted as an OPEN Gray walk (3 instead of 4 CX; 7 instead of 8 in the flag-free 3-control form) that ends with v holding v XOR r (resp. v XOR e); the dark flag then reads v with a negated literal and the multiplexor table is re-fitted on the new frame (open and closed variants are both searched); runs of consecutive plaquettes reuse the frameshare 002 junction code (rotation merge at the shared corner, flag transitions; code copied from compress_h/programs/spinnet-bulk/frameshare/002-junction-frame-share.py) with each open rotation split into rotation + residual cx and re-fused when they stay adjacent; hops and diag are the continued H3 terms; a final exact peephole turns cx(a,b) . (p / rz on b, diagonal on a, other wires) . cx(a,b) into one rzz (2x3 plaq0 67 -> 65, plaq1 65 -> 61, plaq0>plaq1 126 -> 122, HPD layer 427 -> 417; 2x4 plaq1 139 -> 133, group 259 -> 251, HPD layer 750 -> 741).
WHY: an open Gray walk of rz on v between CX(c -> v) equals CX(resid -> v) times the diagonal phase polynomial of the closed walk and CX(resid -> v) commutes with rx(+-pi/2) on v (cx_comm_lincomb_flip_target), so the emitted gates are exactly CX(resid -> v) . mRy; resid is a positive literal of the dark flag's AND, so T keeps its value with the negated v literal, and the new frame W' is checked at build time by transporting every coupling through the full op list (generator = X_pivot (x) diag(D) on the valid image, D = sum_S w_S Z_S to 1e-10), whence W'^dag H exp(-i theta sum w_S Z_S Z_p) H W' = exp(-i theta H_gamma) on every valid state of both sectors; junctions keep frameshare 002's argument (the residual cx is an ordinary op there, so a moved rotation still crosses no op touching its target), and cx . exp(-i a Z_b) . cx = exp(-i a Z_a Z_b) for the fusion.
DISCOVERY: the 002 recoupling rotation (Ry on the vertex bit under r AND pivot) need not be closed: ending its Gray walk on {r} leaves v XOR= r, a classical, pivot-free change of the frame that the dark flag absorbs by a negated literal (T = r AND NOT v'), so every rotating corner saves 1 CX per frame side (2 per plaquette) and the Walsh support keeps its size (2x3 plaq1 still 15 terms, 19 walk gates).
DISCOVERY: the open residual survives the frameshare junction machinery: at a merged shared corner the residual cx of P's inverse rotation stays adjacent and re-fuses (merged corner unchanged at 4), the other corners keep their saving, and with the cx.p.cx -> rzz fusion of the diag (20 -> 14, 32 -> 24) the HPD layers drop to 417 (2x3, was 427) and 741 (2x4, was 750) two-qubit gates.
"""
FAMILY = "termresynth"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:*", "pair:*", "group:plaqs", "layer:HPD", "layer2:HPD"]
RULES = ["exp_conj_frame", "exp_agree_on_invariant", "exp_xt_diag", "exp_sum_commuting", "zz_on_parity_wire",
         "rzz_as_cx_rz_cx", "perm_conj_diagonal", "relphase_cancel", "compose_exact_on_invariant",
         "cx_comm_lincomb_flip_target"]

import itertools

import numpy as np
from scipy.optimize import linear_sum_assignment, linprog

_CACHE = {}
TOL = 1e-11
MAX_MUX_BITS = 9
OPEN_MODES = (True, False)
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
            if len(op) > 4 and op[4] is not None:          # open walk: the residual CX(resid -> k) after the rotation
                self.apply(("cx", op[4], op[2]))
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
def _construct(piv, L, corners, anc, rmode, dmode, opened=True):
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
                ops.append(("mry", ((r, 1), ctrl), c["v"], c["phi"], r if opened else None))
                if dmode != "none":
                    t = take()
                    ops.append(("mcx", ((r, 1), (c["v"], 0 if opened else 1)), t))
                    flags.append(("T", t))
                    T_wires.append(t)
                if rmode[i] == "ru":               # uncompute the flag at once: its wire is free again
                    ops.append(("mcx", ((e, 1), (par, 0)), r))
                    free.insert(0, r)
                else:
                    flags.append(("r", r))
                return
            ops.append(("mry", ((e, 1), (par, 0), ctrl), c["v"], c["phi"], e if opened else None))
            vl = 0 if opened else 1
        else:
            vl = 1
        if dmode != "none":
            t = take()
            ops.append(("mcx", tuple(sorted([(q, (vl if q == c["v"] else 1)) for q in c["pos"]])) + ((par, 0),), t))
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


def _apply_ops_codes(ops, codes, resid=True):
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
        elif op[0] == "mry" and len(op) > 4 and op[4] is not None and resid:
            x ^= ((x >> op[4]) & 1) << op[2]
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


def _open_path(lits, resid):
    """Reflected Gray path over the control wires from the empty set to {resid} (resid = the top bit): the subsets in
    visiting order, consecutive ones differing by one wire."""
    qs = [q for q, _ in lits if q != resid] + [resid]
    out = []
    for i in range(1 << len(qs)):
        g = i ^ (i >> 1)
        out.append(frozenset(qs[j] for j in range(len(qs)) if (g >> j) & 1))
    return out


def _op_cost(op):
    if op[0] == "cx":
        return 1
    if op[0] == "mry" and len(op) > 4 and op[4] is not None:
        return (1 << len(op[1])) - 1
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
        base = _construct(piv, L, corners, anc, {i: "gray" for i in rot_idx}, "none", opened=False)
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
        for rm, opened in itertools.product(itertools.product(("r", "ru", "gray"), repeat=len(rot_idx)), OPEN_MODES):
            rmode = dict(zip(rot_idx, rm))
            for dmode in ("N", "T", "none"):
                if dmode == "none" and "ru" in rm:
                    continue
                built = _construct(piv, L, corners, anc, rmode, dmode, opened)
                if built is None:
                    continue
                fc = 2 * sum(_op_cost(op) for op in built[0])
                gk = (dmode, tuple(i for i in rot_idx if rmode[i] == "r"), opened,
                      tuple(i for i in rot_idx if rmode[i] == "gray") if opened else ())
                if gk not in groups or fc < groups[gk][0]:
                    groups[gk] = (fc, built)
        for gk, (frame_cost, (ops, flags)) in sorted(groups.items(), key=lambda t: (t[1][0], t[0])):
            # flag values on the final frame codes: undo the link CX of the frame, replay the classical ops
            pre = ks0.copy()
            for op in reversed([op for op in ops if op[0] == "cx"]):
                pre ^= ((pre >> op[1]) & 1) << op[2]
            if np.any((_apply_ops_codes(ops, pre, resid=False) & ((1 << nd) - 1)) != ks0):
                continue
            ks = _apply_ops_codes(ops, pre)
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
    if len(op) > 4 and op[4] is not None:
        # open Gray walk ending at {resid}: rx(pi/2) . CX(resid->k) . D . rx(-pi/2) = CX(resid->k) . mRy(phi), since
        # CX(resid->k) commutes with rx on k; the inverse is the reversed list with negated angles
        path = _open_path(lits, op[4])
        w = [("rx", [k], PI / 2), ("rz", [k], float(phi * fw[path[0]]))]
        for a_, b_ in zip(path[:-1], path[1:]):
            w.append(("cx", [next(iter(a_ ^ b_)), k], None))
            w.append(("rz", [k], float(phi * fw[b_])))
        w.append(("rx", [k], -PI / 2))
        if inverse:
            w = [(nm, qs, (None if p is None else -p)) for nm, qs, p in reversed(w)]
        return w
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


_DIAG1 = ("p", "rz")


def _fuse(gates):
    """cx(a,b) . X . cx(a,b) -> rzz(a,b) . X' where X holds only p / rz on b (summed into the rzz angle; p(l) =
    e^{il/2} rz(l), the phase is global), p / rz on a (kept: they commute with Z_a Z_b) and gates on other wires (kept
    in order).  Repeated to a fixed point."""
    g = [(nm, list(qs), p) for nm, qs, p in gates]
    changed = True
    while changed:
        changed = False
        i = 0
        while i < len(g):
            nm, qs, _ = g[i]
            if nm != "cx":
                i += 1
                continue
            a, b = qs
            lam, on_b, j = 0.0, [], i + 1
            hit = None
            while j < len(g):
                nj, qj, pj = g[j]
                if a not in qj and b not in qj:
                    j += 1
                    continue
                if nj == "cx" and qj == [a, b]:
                    hit = j
                    break
                if len(qj) == 1 and nj in _DIAG1:
                    if qj[0] == b:
                        lam += float(pj)
                        on_b.append(j)
                    j += 1
                    continue
                break
            if hit is None:
                i += 1
                continue
            drop = set(on_b) | {hit}
            new = g[:i] + [("rzz", [a, b], lam)] + [x for k, x in enumerate(g[i + 1:hit + 1], start=i + 1) if k not in drop]
            g = new + g[hit + 1:]
            changed = True
            i += 1
    return g


# ------------------------------------------------------------------------------------------------ frame sharing
def _jops(op, inverse):
    """Junction ops of one frame op: an open mry is split into its rotation and the residual cx (re-fused at emission
    by _emit_J when they stay adjacent)."""
    if op[0] == "mry" and len(op) > 4 and op[4] is not None:
        rot = ("mry", op[1], op[2], -op[3] if inverse else op[3], False)
        cx = ("cx", op[4], op[2], None, False)
        return [cx, rot] if inverse else [rot, cx]
    return [_jop(op, inverse)]


def _jop(op, inverse):
    """Junction op: (kind, lits/c, target, phi, inv); mry carries its signed angle and inv False."""
    if op[0] == "mry":
        return ("mry", op[1], op[2], -op[3] if inverse else op[3], False)
    if op[0] == "cx":
        return ("cx", op[1], op[2], None, False)
    return ("mcx", op[1], op[2], None, bool(inverse))


def _touch(j):
    """(reads, writes) wire sets of a junction op."""
    if j[0] == "cx":
        return {j[1]}, {j[2]}
    return {c for c, _ in j[1]}, {j[2]}


def _lits_vals(st, lits):
    X, O = st
    m = np.ones(len(X), dtype=np.int64)
    for c, l in lits:
        m &= (((X >> c) & 1) == l).astype(np.int64)
    return _per_orig(m, O)


def _merge_rotations(J, side, orig_codes):
    """Move every later mry back onto an earlier mry with the same target and the same condition on the support
    (no op in between touches the target) and add the angles."""
    J, side = list(J), list(side)
    changed = True
    while changed:
        changed = False
        st = _replay_rows(J, orig_codes)
        for b in range(len(J)):
            if J[b][0] != "mry":
                continue
            k = J[b][2]
            for a in range(b - 1, -1, -1):
                ja = J[a]
                if ja[0] == "mry" and ja[2] == k:
                    ca, cb = _lits_vals(st[a], ja[1]), _lits_vals(st[b], J[b][1])
                    if ca is not None and cb is not None and np.array_equal(ca, cb):
                        J[a] = ("mry", ja[1], k, ja[3] + J[b][3], False)
                        del J[b]
                        del side[b]
                        changed = True
                    break
                r, w = _touch(ja)
                if k in r or k in w:
                    break
            if changed:
                break
    return J, side


def _replay_rows(J, orig_codes):
    """Vectorised classical replay: list over positions of (X rows, O orig index); an mry duplicates the rows where its
    condition holds with the target flipped."""
    X = np.asarray(orig_codes, dtype=np.int64)
    O = np.arange(len(X))
    out = [(X, O)]
    for j in J:
        if j[0] == "cx":
            X = X ^ (((X >> j[1]) & 1) << j[2])
        elif j[0] == "mcx":
            m = np.ones(len(X), bool)
            for c, l in j[1]:
                m &= ((X >> c) & 1) == l
            X = X ^ (m.astype(np.int64) << j[2])
        else:
            m = np.ones(len(X), bool)
            for c, l in j[1]:
                m &= ((X >> c) & 1) == l
            X = np.concatenate([X, X[m] ^ (np.int64(1) << j[2])])
            O = np.concatenate([O, O[m]])
            o = np.argsort(O, kind="stable")
            X, O = X[o], O[o]
        out.append((X, O))
    return out


def _per_orig(vals, O):
    """vals per row -> per-orig array, or None if some orig has two different values."""
    starts = np.flatnonzero(np.r_[True, O[1:] != O[:-1]])
    lo = np.minimum.reduceat(vals, starts)
    hi = np.maximum.reduceat(vals, starts)
    if np.any(lo != hi):
        return None
    return lo


def _gate_table(gates, wires):
    """Classical action of a perm-times-diagonal gate list on local wires: {in index: (out index, phase)}."""
    n = len(wires)
    loc = {w: i for i, w in enumerate(wires)}
    lg = [(nm, [loc[q] for q in qs], p) for nm, qs, p in gates]
    tab = {}
    for b in range(1 << n):
        x = {b: 1.0 + 0j}
        for nm, qs, p in lg:
            nx = {}
            for c, a in x.items():
                if nm == "cx":
                    nx[c ^ (((c >> qs[0]) & 1) << qs[1])] = nx.get(c ^ (((c >> qs[0]) & 1) << qs[1]), 0) + a
                    continue
                q = qs[0]
                bit = (c >> q) & 1
                if nm == "x":
                    k = c ^ (1 << q)
                    nx[k] = nx.get(k, 0) + a
                elif nm == "p":
                    nx[c] = nx.get(c, 0) + a * (np.exp(1j * p) if bit else 1.0)
                elif nm == "h":
                    c0 = c & ~(1 << q)
                    nx[c0] = nx.get(c0, 0) + a / np.sqrt(2)
                    nx[c0 | (1 << q)] = nx.get(c0 | (1 << q), 0) + a / np.sqrt(2) * (-1 if bit else 1)
                else:
                    raise ValueError(nm)
            x = {k: v for k, v in nx.items() if abs(v) > 1e-12}
        if len(x) != 1:
            raise ValueError("not a permutation times a diagonal")
        (k, v), = x.items()
        tab[b] = (k, complex(v))
    return tab


def _op_phase(j, X):
    """Phase per row of the junction mcx op j applied to rows X (classical inputs)."""
    wires = [c for c, _ in j[1]] + [j[2]]
    tab = _gate_table(_emit_j(j), wires)
    idx = np.zeros(len(X), dtype=np.int64)
    for i, w in enumerate(wires):
        idx |= ((X >> w) & 1) << i
    ph = np.array([tab[b][1] for b in range(1 << len(wires))])
    return ph[idx]


_RCCX_PH = None


def _rccx_phase(a, b, t):
    """phase of rccx(a, b, t) on effective control values a, b and target value t (arrays of 0/1)."""
    global _RCCX_PH
    if _RCCX_PH is None:
        tab = _gate_table(_rccx(0, 1, 2), [0, 1, 2])
        _RCCX_PH = np.array([tab[k][1] for k in range(8)])
    return _RCCX_PH[a | (b << 1) | (t << 2)]


_QUARTER = [k * PI / 4 for k in range(8)]


def _fit_fix(R, bits):
    """R (per orig, unit modulus) = c * exp(i sum_k alpha_k bits_k)?  -> (c, alphas) or None; alphas multiples of pi/4."""
    nb = len(bits)
    key = np.zeros(len(R), dtype=np.int64)
    for i, b in enumerate(bits):
        key |= b.astype(np.int64) << i
    ks, inv = np.unique(key, return_inverse=True)
    rep = np.zeros(len(ks), complex)
    rep[inv] = R
    if np.abs(R - rep[inv]).max() > 1e-9:
        return None
    kb = np.array([[(k >> i) & 1 for i in range(nb)] for k in ks])
    for al in itertools.product(_QUARTER, repeat=nb):
        f = np.exp(1j * (kb @ np.array(al)))
        c = rep[0] / f[0]
        if np.abs(rep - c * f).max() < 1e-9:
            return c, al
    return None


def _wire_cols(X, O, nw, exclude):
    cols = {}
    for w in range(nw):
        if w in exclude:
            continue
        v = _per_orig((X >> w) & 1, O)
        if v is None or v.min() == v.max():
            continue
        cols[w] = v.astype(np.int64)
    return cols


def _cands(cols, h, fP):
    """Transition candidates realising t ^= h with their cost: ('none'), ('cx', c, l), ('rccx', (a,la), (b,lb)),
    ('prccx', (a,la), (c,d,lb)) [b' = d ^ c]."""
    out = []
    if not h.any():
        out.append((0, ("none",), []))
        return out
    for w, v in cols.items():
        for l in (0, 1):
            if np.array_equal(v ^ (1 - l), h):
                out.append((1, ("cx", w, l), [v ^ (1 - l)]))
    one = h == 1
    lits = []
    for w, v in cols.items():
        vv = v[one]
        if vv.min() == vv.max():
            lits.append((w, int(vv[0])))
    for (a, la), (b, lb) in itertools.combinations(lits, 2):
        ea, eb = cols[a] ^ (1 - la), cols[b] ^ (1 - lb)
        if np.array_equal(ea & eb, h):
            out.append((3, ("rccx", (a, la), (b, lb)), [ea, eb]))
            out.append((3, ("rccx", (b, lb), (a, la)), [eb, ea]))
    if not out or min(c for c, _, _ in out) > 3:
        byc = {}
        for w, v in cols.items():
            byc.setdefault(v[one].tobytes(), []).append(w)
        for a, la in lits:
            ea = cols[a] ^ (1 - la)
            for w, v in cols.items():
                if w == a:
                    continue
                for w2, v2 in cols.items():
                    if w2 in (a, w) or w2 < w and False:
                        continue
                    pv = v ^ v2
                    pp = pv[one]
                    if pp.min() != pp.max():
                        continue
                    lb = int(pp[0])
                    eb = pv ^ (1 - lb)
                    if np.array_equal(ea & eb, h):
                        out.append((5, ("prccx", (a, la), (w2, w, lb)), [ea, eb]))
                        out.append((5, ("prccx2", (a, la), (w2, w, lb)), [eb, ea]))
    return out


def _cand_phase(c, fP, eff):
    if c[0] in ("none", "cx"):
        return np.ones(len(fP), complex)
    return _rccx_phase(eff[0], eff[1], fP)


def _cand_gates(c, t, fix):
    """Gate list of a transition candidate with its one-qubit phase fixes fix = (alpha_t_before, alpha_t_after,
    alpha per effective control)."""
    a_t0, a_t1 = fix[0], fix[1]
    pre, post, core = [], [], []
    ctrl_fix = []
    if c[0] == "none":
        core = []
    elif c[0] == "cx":
        w, l = c[1], c[2]
        if not l:
            pre.append(("x", [w], None))
            post.insert(0, ("x", [w], None))
        ctrl_fix = [(w, fix[2])]
        core = [("cx", [w, t], None)]
    else:
        if c[0] == "rccx":
            (a, la), (b, lb) = c[1], c[2]
        elif c[0] == "prccx":
            (a, la), (cc, d, lb) = c[1], c[2]
            b = d
            pre.append(("cx", [cc, d], None))
            post.insert(0, ("cx", [cc, d], None))
        else:                                            # prccx2: the parity wire is the first rccx control
            (b, lb), (cc, d, la) = c[1], c[2]
            a = d
            pre.append(("cx", [cc, d], None))
            post.insert(0, ("cx", [cc, d], None))
        for w, l in ((a, la), (b, lb)):
            if not l:
                pre.append(("x", [w], None))
                post.insert(0, ("x", [w], None))
        ctrl_fix = [(a, fix[2]), (b, fix[3])]
        core = _rccx(a, b, t)
    g = list(pre)
    for w, al in ctrl_fix:
        if abs(al) > 1e-12:
            g.append(("p", [w], al))
    if abs(a_t0) > 1e-12:
        g.append(("p", [t], a_t0))
    g += core
    if abs(a_t1) > 1e-12:
        g.append(("p", [t], a_t1))
    return g + post


def _transitions(J, nP, orig_codes, nw, anc, tag):
    """Pair every ancilla wire u uncomputed last in the P part (J[:nP]) with a Q ancilla v computed first in the Q part
    and replace the uncompute / compute pair by the cheapest transition gate block t ^= f_P ^ f_Q.  Returns (J with
    'blk' entries, Q wire permutation)."""
    st = _replay_rows(J, orig_codes)
    lastP, firstQ = {}, {}

    def touched(j):
        return [j[1], j[2]] if j[0] == "cx" else [c for c, _ in j[1]] + [j[2]]

    for i in range(nP):
        for w in touched(J[i]):
            if w in anc:
                lastP[w] = i
    for i in range(nP, len(J)):
        for w in touched(J[i]):
            if w in anc and w not in firstQ:
                firstQ[w] = i
    cost = {2: 3, 3: 6}
    best = {}
    colcache = {}
    for u, iu in lastP.items():
        ju = J[iu]
        if ju[0] != "mcx" or ju[2] != u:
            continue
        X0, O0 = st[iu]
        fP = _per_orig((X0 >> u) & 1, O0)
        if fP is None:
            continue
        phU = _per_orig_c(_op_phase(ju, X0), O0)
        if phU is None:
            continue
        for v, jv in firstQ.items():
            jj = J[jv]
            if jj[0] != "mcx" or jj[2] != v:
                continue
            X1, O1 = st[jv + 1]
            fQ = _per_orig((X1 >> v) & 1, O1)
            if fQ is None:
                continue
            phC = _per_orig_c(_op_phase(jj, st[jv][0]), st[jv][1])
            if phC is None:
                continue
            h = fP ^ fQ
            orig_ph = phU * phC
            save0 = cost[len(ju[1])] + cost[len(jj[1])]
            for p in range(iu + 1, jv + 1):
                if p not in colcache:
                    colcache[p] = _wire_cols(st[p][0], st[p][1], nw, set())
                cols = {w: c for w, c in colcache[p].items() if w not in (u, v)}
                for cc, c, eff in _cands(cols, h, fP):
                    if save0 - cc <= 0 or (u, v) in best and best[(u, v)][0] >= save0 - cc:
                        continue
                    R = orig_ph / _cand_phase(c, fP, eff)
                    fit = _fit_fix(R, [fP, fQ] + eff)
                    if fit is None:
                        continue
                    best[(u, v)] = (save0 - cc, p, c, fit[1])
    if not best:
        return J, {}
    us = sorted({u for u, _ in best})
    vs = sorted({v for _, v in best})
    M = np.zeros((len(us), len(vs)))
    for (u, v), b in best.items():
        M[us.index(u), vs.index(v)] = b[0]
    ri, ci = linear_sum_assignment(-M)
    chosen = [(us[r], vs[c]) for r, c in zip(ri, ci) if M[r, c] > 0]
    perm = {v: u for u, v in chosen}
    srcs = [w for w in anc if w not in perm]
    dsts = [w for w in anc if w not in perm.values()]
    for a_, b_ in zip(srcs, dsts):
        perm[a_] = b_
    drop, ins = set(), {}
    for u, v in chosen:
        _, p, c, fix = best[(u, v)]
        drop.add(lastP[u])
        drop.add(firstQ[v])
        if p > nP:
            c = _relabel_c(c, perm)
        ins.setdefault(p, []).append(("blk", _cand_gates(c, u, fix)))
    out = []
    for i in range(len(J) + 1):
        out += ins.get(i, [])
        if i < len(J) and i not in drop:
            out.append(J[i] if i < nP else _relabel_j(J[i], perm))
    return out, perm


def _relabel_j(j, perm):
    if j[0] == "cx":
        return ("cx", perm.get(j[1], j[1]), perm.get(j[2], j[2]), None, False)
    return (j[0], tuple((perm.get(c, c), l) for c, l in j[1]), perm.get(j[2], j[2]), j[3], j[4])


def _relabel_c(c, perm):
    if c[0] == "none":
        return c
    if c[0] == "cx":
        return ("cx", perm.get(c[1], c[1]), c[2])
    (a, la), rest = c[1], c[2]
    if c[0] == "rccx":
        return (c[0], (perm.get(a, a), la), (perm.get(rest[0], rest[0]), rest[1]))
    return (c[0], (perm.get(a, a), la), (perm.get(rest[0], rest[0]), perm.get(rest[1], rest[1]), rest[2]))


def _per_orig_c(vals, O):
    starts = np.flatnonzero(np.r_[True, O[1:] != O[:-1]])
    out = vals[starts]
    rep = np.repeat(out, np.diff(np.r_[starts, len(O)]))
    if np.abs(vals - rep).max() > 1e-9:
        return None
    return out


def _emit_j(j):
    if j[0] == "blk":
        return list(j[1])
    if j[0] == "mry":
        return _emit_op(("mry", j[1], j[2], j[3]), False)
    if j[0] == "cx":
        return [("cx", [j[1], j[2]], None)]
    return _emit_op(("mcx", j[1], j[2]), j[4])


def _emit_J(J):
    """Emission of a junction list: an mry followed by cx(c -> its target) with c a positive literal of the mry is
    one open walk (CX(c->k) . mRy); cx(c -> k) followed by such an mry is the inverse of the open walk of the negated
    angle (mRy . CX(c->k) inverted); everything else op by op."""
    out, i = [], 0
    while i < len(J):
        j = J[i]
        nx = J[i + 1] if i + 1 < len(J) else None
        if j[0] == "mry" and nx is not None and nx[0] == "cx" and nx[2] == j[2] and (nx[1], 1) in j[1]:
            out += _emit_op(("mry", j[1], j[2], j[3], nx[1]), False)
            i += 2
            continue
        if j[0] == "cx" and nx is not None and nx[0] == "mry" and nx[2] == j[2] and (j[1], 1) in nx[1]:
            out += _emit_op(("mry", nx[1], nx[2], -nx[3], j[1]), True)
            i += 2
            continue
        out += _emit_j(j)
        i += 1
    return out


def _support(ctx, name, ops):
    adj, valid = _entries(ctx, name)
    F = _Frame(adj, valid)
    for op in ops:
        F.apply(op)
    return sorted(F.Vp)


def _relabel_op(op, perm):
    if op[0] == "cx":
        return ("cx", perm.get(op[1], op[1]), perm.get(op[2], op[2]))
    if op[0] == "mcx":
        return ("mcx", tuple((perm.get(c, c), l) for c, l in op[1]), perm.get(op[2], op[2]))
    if len(op) > 4 and op[4] is not None:
        return ("mry", tuple((perm.get(c, c), l) for c, l in op[1]), perm.get(op[2], op[2]), op[3],
                perm.get(op[4], op[4]))
    return ("mry", tuple((perm.get(c, c), l) for c, l in op[1]), perm.get(op[2], op[2]), op[3])


def _relabel_plan(plan, perm):
    out = []
    for o in plan:
        if o[0] == "cx":
            out.append(("cx", perm.get(o[1], o[1])))
        elif o[0] == "rz":
            out.append(("rz", frozenset(perm.get(q, q) for q in o[1])))
        else:
            out.append(("rzz", perm.get(o[1], o[1]), frozenset(perm.get(q, q) for q in o[2])))
    return out


def _junction(ctx, nmP, aP, aQ):
    """Junction op list W_Q W_P^dag after rotation merging and flag transitions; Q's analysis relabelled."""
    JP = [j for op in reversed(aP["ops"]) for j in _jops(op, True)]
    JQ = [j for op in aQ["ops"] for j in _jops(op, False)]
    J = JP + JQ
    side = [0] * len(JP) + [1] * len(JQ)
    sup = _support(ctx, nmP, aP["ops"])
    J, side = _merge_rotations(J, side, sup)
    nP = side.count(0)
    J, perm = _transitions(J, nP, sup, ctx.n_wires, list(range(ctx.n_data, ctx.n_wires)), nmP)
    aQ = dict(aQ, ops=[_relabel_op(op, perm) for op in aQ["ops"]],
              w={frozenset(perm.get(q, q) for q in S): x for S, x in aQ["w"].items()},
              plan=_relabel_plan(aQ["plan"], perm))
    return J, aQ


def _split_rc3x(a, nd, nw, nlinks):
    """Variant of an analysis with every 3-literal flag that reads exactly one non-link wire (a vertex bit or flag)
    split into a 2-literal AND of the other two on a fresh ancilla, kept alive to the end of the frame, and a 2-literal
    AND with the remaining literal; None when the ancillas do not suffice."""
    ops = list(a["ops"])
    used = set()
    for op in ops:
        if op[0] != "cx":
            used.add(op[2])
    free = [w for w in range(nd, nw) if w not in used]
    out = []
    links = set(range(nlinks))
    for op in ops:
        if op[0] == "mcx" and len(op[1]) == 3:
            lk = [lit for lit in op[1] if lit[0] in links and lit[0] < nd]
            other = [lit for lit in op[1] if lit not in lk]
            if len(lk) == 2 and len(other) == 1 and free:
                r = free.pop(0)
                out.append(("mcx", tuple(lk), r))
                out.append(("mcx", ((r, 1), other[0]), op[2]))
                continue
        out.append(op)
    if out == ops:
        return None
    return dict(a, ops=out)


def _run_struct(ctx, run):
    """theta-free structure of a run: list of ('g', const gates) and ('m', index into run, analysis)."""
    parts = []
    nmP, aP = run[0]
    parts.append(("g", [x for op in aP["ops"] for x in _emit_op(op, False)]))
    parts.append(("m", 0, aP))
    for i, (nmQ, aQ) in enumerate(run[1:], start=1):
        J, aQ = _junction(ctx, nmP, aP, aQ)
        parts.append(("g", _emit_J(J)))
        parts.append(("m", i, aQ))
        nmP, aP = nmQ, aQ
    parts.append(("g", [x for op in reversed(aP["ops"]) for x in _emit_op(op, True)]))
    return parts


def _emit_struct(parts, thetas):
    g, const = [], set()
    for p in parts:
        if p[0] == "g":
            const.update(range(len(g), len(g) + len(p[1])))
            g += p[1]
        else:
            a, theta = p[2], thetas[p[1]]
            piv, w = a["piv"], a["w"]
            const.add(len(g))
            g.append(("h", [piv], None))
            g += _emit_walk(a["plan"], piv, lambda S: float(2.0 * theta * w[S]))
            const.add(len(g))
            g.append(("h", [piv], None))
    return _cancel_1q(g, const)


_RUNS = {}


def _run_ir(ctx, run):
    """A run of consecutive plaquettes [(name, theta, analysis)]: W_1, M_1, J_12, M_2, ..., W_m^dag; the frame
    variant of every plaquette (as found, or with its 3-literal flags split) is chosen by the theta-free key."""
    names = tuple(nm for nm, _, _ in run)
    key = (ctx.Lx, names)
    if key not in _RUNS:
        opts = []
        for nm, _, a in run:
            o = [a]
            sp = _split_rc3x(a, ctx.n_data, ctx.n_wires, 3 * ctx.Lx - 2)
            if sp is not None and len(run) > 1:
                o.append(sp)
            opts.append(o)
        best = None
        for combo in itertools.product(*opts):
            parts = _run_struct(ctx, [(nm, a) for (nm, _, _), a in zip(run, combo)])
            k = _key(_emit_struct(parts, [CONT_THETA] * len(run)))
            if best is None or k < best[0]:
                best = (k, parts)
        _RUNS[key] = best[1]
    return _emit_struct(_RUNS[key], [th for _, th, _ in run])



def build(ctx):
    ir, run = [], []
    for f in ctx.factors:
        a = _analyse(ctx, f["name"]) if f["kind"] == "plaq" else None
        if a is not None:
            run.append((f["name"], f["theta"], a))
            continue
        if run:
            ir += _run_ir(ctx, run)
            run = []
        ir += ctx.term_ir(f["name"], f["theta"])
    if run:
        ir += _run_ir(ctx, run)
    return _fuse(ir)
