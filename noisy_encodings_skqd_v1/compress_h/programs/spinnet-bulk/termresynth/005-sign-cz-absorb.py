"""F5 termresynth, fifth move: plaquette sign factors as CZ pairs absorbed by parity carriers, near-tie frames per run.

SUMMARY: termresynth 004 (pivot-frame plaquette runs with junctions, frameshare 003 hop runs, diag phase fold) plus three exact changes: (1) a plaquette whose pivot table D carries one wire s in every Walsh term (2x3 plaq1 and 2x4 plaq1: s = link 2) runs its walk on the terms without s between two cz(s, pivot) at the walk ends (h.cx(s,p) = cz(s,p).h), (2) every cz whose parity f_a xor f_b (affine wire tracking of the whole segment) some single wire holds somewhere becomes p(pi/2) a, p(pi/2) b and one p(-+pi/2) on that carrier, and h.cx / cx.h pairs whose cz form is absorbable that way are turned into it, (3) each plaquette keeps up to 6 near-tie frames (within 3 two-qubit gates of its best) and a run picks its frames by coordinate descent on the run key; the build emits with and without (1)-(2) and keeps the smaller key (2x3 plaq0>plaq1 122 -> 120, HPD layer 396 -> 394, two layers 792 -> 788; 2x4 plaq0>plaq1 193 -> 192, plaq1>plaq2 191 -> 190, plaq group 251 -> 250, HPD layer 702 -> 701, two layers 1404 -> 1402).
WHY: X_p Z_s D' = CZ(s,p) X_p D' CZ(s,p) and H_p CX(s->p) H_p = CZ(s,p) make the sign-factored walk an operator identity, a phase on the affine function f held by a wire multiplies every path of the path sum by the same factor wherever a wire holds f (pi f_a f_b = pi/2 (f_a + f_b - f_a xor f_b)), and every near-tie frame passes the same independent frame-transport check as the best one, so each segment still equals 004's (exact on every valid state of both sectors, up to one global phase).
DISCOVERY: in 2x3 plaq1 and 2x4 plaq1 every Walsh term of the pivot amplitude contains link 2 (a sign (-1)^{x_2} of the whole amplitude); the cz(2, pivot) at the walk start of plaq1 is absorbed for free in a plaquette run because the preceding plaq0 frame fans the pivot out onto wire 2, which then holds x_2 xor x_4 (-1 per run; the closing cz finds no carrier and stays a cz).
DISCOVERY: near-tie plaquette frames (up to 3 two-qubit gates above the standalone best) change the junction costs at 2x4 only: plaq0>plaq1 193 -> 192 by frame choice alone, nothing at 2x3; a full product over the near-tie frames of the 2x4 three-plaquette group does not finish in 6 minutes, coordinate descent takes 2 sweeps (~70 s more build time).
"""
FAMILY = "termresynth"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:diag", "pair:*", "layer:HPD", "layer:HD", "layer2:HPD", "layer2:HD"]
RULES = ["ht_xt_ht", "zd_mul_diag", "diag_cx_invariant",
         "exp_conj_frame", "exp_agree_on_invariant", "exp_xt_diag", "exp_sum_commuting", "zz_on_parity_wire",
         "rzz_as_cx_rz_cx", "perm_conj_diagonal", "relphase_cancel", "compose_exact_on_invariant",
         "cx_comm_lincomb_flip_target", "kron_disjoint_comm", "commute_proj_of_block", "comm_on_invariant",
         "exact_on_span"]

import itertools

import numpy as np
from scipy.optimize import linear_sum_assignment, linprog

_CACHE = {}
TOL = 1e-11
MAX_MUX_BITS = 9
ALT_MARGIN = 3
ALT_MAX = 6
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
    alts = []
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
                if best is not None and frame_cost + len(mb) > best[0] + ALT_MARGIN:
                    continue
                mux = _mux_cached(ks, vs0, mb, memo)
                if mux is None:
                    continue
                w, plan = mux
                tot = frame_cost + _walk_cost(plan)
                if best is None or tot <= best[0] + ALT_MARGIN:
                    alts.append((tot, dict(piv=piv, ops=ops, w=w, plan=plan, frame_cost=frame_cost)))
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
        seen = {repr((out["piv"], out["ops"]))}
        keep = []
        for tot, info in sorted(alts, key=lambda t: t[0]):
            if tot > best[0] + ALT_MARGIN or len(keep) >= ALT_MAX:
                break
            sig = repr((info["piv"], info["ops"]))
            if sig in seen or not _check(adj, valid, info):
                continue
            seen.add(sig)
            info["cost"] = tot
            keep.append(info)
        out["alts"] = keep
    _CACHE[key] = out
    return out


def _check(adj, valid, a):
    F = _Frame(adj, valid)
    for op in a["ops"]:
        F.apply(op)
    D = F.pivot_table(a["piv"])
    if D is None:
        return False
    ks = np.array(list(D.keys()), dtype=np.int64)
    vs = np.array([D[int(k)] for k in ks])
    pred = np.zeros(len(ks))
    for S, x in a["w"].items():
        par = np.zeros(len(ks), dtype=np.int64)
        for q in S:
            par ^= (ks >> q) & 1
        pred += x * (1.0 - 2.0 * par)
    return bool(np.abs(pred - vs).max() < 1e-10)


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


_SFAC = {}


def _sign_factor(a):
    """(s, w', plan') when every Walsh term of the pivot table contains the wire s (a sign (-1)^{x_s} of the whole
    amplitude): exp(-i t X_p Z_s D') = CZ(s,p) exp(-i t X_p D') CZ(s,p), so the walk runs on the terms without s and
    the two CZ sit at the walk ends; None otherwise."""
    key = id(a)
    if key in _SFAC:
        return _SFAC[key][1]
    out = None
    terms = [frozenset(S) for S in a["w"]]
    common = frozenset.intersection(*terms) if terms else frozenset()
    common = sorted(q for q in common if q != a["piv"])
    if common:
        sw = common[0]
        w2 = {frozenset(S) - {sw}: x for S, x in a["w"].items()}
        if len(w2) == len(a["w"]) and frozenset() not in w2:
            plan2 = _tsp_walk(list(w2))
            if _walk_cost(plan2) <= _walk_cost(a["plan"]) - 2:
                out = (sw, w2, plan2)
    _SFAC[key] = (a, out)
    return out


def _emit_struct(parts, thetas, sign=False):
    g, const = [], set()
    for p in parts:
        if p[0] == "g":
            const.update(range(len(g), len(g) + len(p[1])))
            g += p[1]
        else:
            a, theta = p[2], thetas[p[1]]
            piv, w, plan = a["piv"], a["w"], a["plan"]
            sf = _sign_factor(a) if sign else None
            if sf is not None:
                w, plan = sf[1], sf[2]
                g.append(("cz", [sf[0], piv], None))
            const.add(len(g))
            g.append(("h", [piv], None))
            g += _emit_walk(plan, piv, lambda S: float(2.0 * theta * w[S]))
            const.add(len(g))
            g.append(("h", [piv], None))
            if sf is not None:
                g.append(("cz", [sf[0], piv], None))
    return _cancel_1q(g, const)


def _hcx_sites(ir):
    """h(p) . cx(s,p) and cx(s,p) . h(p) pairs (adjacent on p; every gate on s in between uses s diagonally):
    [(cx index, h index, 'pre' | 'post')].  h(p) cx(s,p) = cz(s,p) h(p) and cx(s,p) h(p) = h(p) cz(s,p)."""
    nxt, prv, last = {}, {}, {}
    for i, (nm, qs, _) in enumerate(ir):
        for q in qs:
            if q in last:
                nxt[(last[q], q)] = i
                prv[(i, q)] = last[q]
            last[q] = i

    def s_diag(lo, hi, sw):
        for k in range(lo + 1, hi):
            nm, qs, _ = ir[k]
            if sw in qs:
                if nm == "cx" and qs[0] == sw:
                    continue
                if nm in _DIAG_G:
                    continue
                return False
        return True

    out = []
    for j, (nm, qs, _) in enumerate(ir):
        if nm != "cx" or len(qs) != 2:
            continue
        sw, p = qs
        i = prv.get((j, p))
        if i is not None and ir[i][0] == "h" and s_diag(i, j, sw):
            out.append((j, i, "pre"))
            continue
        k = nxt.get((j, p))
        if k is not None and ir[k][0] == "h" and s_diag(j, k, sw):
            out.append((j, k, "post"))
    return out


def _apply_hcx(ir, sites):
    drop = {j for j, _, _ in sites}
    before, after = {}, {}
    for j, h, side in sites:
        g = ("cz", list(ir[j][1]), None)
        (before if side == "pre" else after).setdefault(h, []).append(g)
    out = []
    for i, gt in enumerate(ir):
        if i in drop:
            continue
        out += before.get(i, [])
        out.append(gt)
        out += after.get(i, [])
    return out


def _hcx_absorb(ir, nw, nd):
    """turn the h.cx / cx.h pairs whose cz form can be absorbed (_absorb) into that form; the others stay."""
    sites = _hcx_sites(ir)
    if not sites:
        return ir
    # one site at a time would be exact but slow; take every site, keep those whose cz is absorbable, then redo
    trial = _apply_hcx(ir, sites)
    hist = _fold_track(trial, nw, nd)
    held = set()
    for H in hist:
        for f in H:
            held.add(f & ~1)
    ok, pos = [], 0
    # positions of the inserted cz in `trial`, in site order of insertion
    ids = {}
    for t, (nm, qs, _) in enumerate(trial):
        if nm == "cz":
            ids.setdefault(tuple(qs), []).append(t)
    for st in sites:
        qs = tuple(ir[st[0]][1])
        good = False
        for t in ids.get(qs, []):
            g = hist[t][qs[0]] ^ hist[t][qs[1]]
            if g & ~1 and (g & ~1) in held:
                good = True
        if good:
            ok.append(st)
    if not ok:
        return ir
    return _absorb(_apply_hcx(ir, ok), nw, nd)


def _absorb(ir, nw, nd):
    """Every cz(a,b) whose parity f_a xor f_b (tracked affine functions, _fold_track) some single wire holds at some
    point of the list becomes p(pi/2) a, p(pi/2) b in place and p(-+pi/2) on that wire there (pi f_a f_b =
    pi/2 (f_a + f_b - f_a xor f_b)); every rzz(phi) the same way becomes one rz(+-phi) on that wire."""
    hist = _fold_track(ir, nw, nd)
    where = {}
    for i, H in enumerate(hist):
        for w_, f in enumerate(H):
            where.setdefault(f & ~1, (i, w_, f & 1))
    ins, rep = {}, {}
    for i, (nm, qs, p) in enumerate(ir):
        if nm not in ("cz", "rzz") or len(qs) != 2:
            continue
        g = hist[i][qs[0]] ^ hist[i][qs[1]]
        hit = where.get(g & ~1)
        if hit is None or g & ~1 == 0:
            continue
        j, w_, c = hit
        c ^= g & 1
        if nm == "cz":
            rep[i] = [("p", [qs[0]], PI / 2), ("p", [qs[1]], PI / 2)]
            ins.setdefault(j, []).append(("p", [w_], (PI / 2) if c else (-PI / 2)))
        else:
            rep[i] = []
            ins.setdefault(j, []).append(("rz", [w_], (-float(p)) if c else float(p)))
    if not rep:
        return ir
    out = []
    for i, gt in enumerate(ir):
        out += ins.get(i, [])
        out += rep.get(i, [gt])
    out += ins.get(len(ir), [])
    return out


_RUNS = {}
_SIGN = [False]


def _run_ir(ctx, run):
    """A run of consecutive plaquettes [(name, theta, analysis)]: W_1, M_1, J_12, M_2, ..., W_m^dag; the frame
    variant of every plaquette (as found, or with its 3-literal flags split) is chosen by the theta-free key."""
    names = tuple(nm for nm, _, _ in run)
    key = (ctx.Lx, names)
    if key not in _RUNS:
        opts = []
        for nm, _, a in run:
            o = []
            for b in [a] + (list(a.get("alts", ())) if len(run) > 1 else []):
                o.append(b)
                sp = _split_rc3x(b, ctx.n_data, ctx.n_wires, 3 * ctx.Lx - 2)
                if sp is not None and len(run) > 1:
                    o.append(sp)
            opts.append(o)
        memo = {}

        def ev(ch):
            if ch not in memo:
                parts = _run_struct(ctx, [(nm, opts[i][c]) for i, ((nm, _, _), c) in enumerate(zip(run, ch))])
                memo[ch] = (_key(_emit_struct(parts, [CONT_THETA] * len(run))), parts)
            return memo[ch]

        # the original variants (first frame, with or without split) exhaustively, then coordinate descent over the
        # near-tie frames of each plaquette (two sweeps)
        base_n = [min(2, len(o)) if len(run) > 1 else 1 for o in opts]
        best = None
        for ch in itertools.product(*[range(n) for n in base_n]):
            k = ev(ch)
            if best is None or k[0] < best[1][0]:
                best = (ch, k)
        for _ in range(2):
            moved = False
            for i in range(len(run)):
                for c in range(len(opts[i])):
                    ch = best[0][:i] + (c,) + best[0][i + 1:]
                    k = ev(ch)
                    if k[0] < best[1][0]:
                        best, moved = (ch, k), True
            if not moved:
                break
        _RUNS[key] = best[1][1]
    return _emit_struct(_RUNS[key], [th for _, th, _ in run], sign=_SIGN[0])




# ================================================================================================ frameshare 003 hop runs
# (code copied from compress_h/programs/spinnet-bulk/frameshare/003-vertex-rotation-carry.py, names prefixed _fs_ / _FS_)

_FS_REF_THETA = 0.37          # fixed reference angle: every structural decision is taken on term_ir(name, _FS_REF_THETA)
_FS_REF_THETA2 = 1.37         # second reference angle, to tell constant gates from angle-dependent ones
_FS_TOL = 1e-10
_FS_DIAG1 = ("p", "rz", "s", "sdg", "z", "gphase")


# ------------------------------------------------------------------------------------------------ gate algebra
def _fs_m1(n, p):
    if n == "x":
        return np.array([[0, 1], [1, 0]], complex)
    if n == "h":
        return np.array([[1, 1], [1, -1]], complex) / np.sqrt(2.0)
    if n == "s":
        return np.diag([1, 1j])
    if n == "sdg":
        return np.diag([1, -1j])
    if n == "p":
        return np.diag([1, np.exp(1j * p)])
    if n == "rz":
        return np.diag([np.exp(-0.5j * p), np.exp(0.5j * p)])
    if n == "ry":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -s], [s, c]], complex)
    if n == "rx":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -1j * s], [-1j * s, c]], complex)
    if n == "unitary":
        return np.asarray(p, complex)
    raise ValueError(f"gate {n}")


def _fs_apply(psi, g, pos):
    """psi: array of shape (2,)*nq + (m,), axis k = local wire k."""
    n, qs, p = g
    if n == "gphase":
        return psi * np.exp(1j * p)
    if len(qs) == 1:
        q = pos[qs[0]]
        out = np.tensordot(_fs_m1(n, p), psi, axes=([1], [q]))
        return np.moveaxis(out, 0, q)
    a, b = pos[qs[0]], pos[qs[1]]
    psi = psi.copy()
    if n == "cx":
        sl = [slice(None)] * psi.ndim
        sl[a] = 1
        sub = psi[tuple(sl)]
        psi[tuple(sl)] = np.flip(sub, axis=b if b < a else b - 1)
        return psi
    for va in (0, 1):
        for vb in (0, 1):
            sl = [slice(None)] * psi.ndim
            sl[a], sl[b] = va, vb
            if n == "cz":
                ph = -1.0 if va & vb else 1.0
            elif n == "cp":
                ph = np.exp(1j * p) if va & vb else 1.0
            elif n == "rzz":
                ph = np.exp(-0.5j * p * (1 if va == vb else -1))
            else:
                raise ValueError(f"gate {n}")
            psi[tuple(sl)] *= ph
    return psi


def _fs_unitary(ir, wires):
    """Full unitary of ir on `wires` (index bit k = wires[k]); out[row, col]."""
    n = len(wires)
    pos = {w: i for i, w in enumerate(wires)}
    psi = np.zeros((2,) * n + (2 ** n,), complex)
    for i in range(2 ** n):
        psi[tuple((i >> k) & 1 for k in range(n)) + (i,)] = 1
    for g in ir:
        psi = _fs_apply(psi, g, pos)
    out = np.zeros((2 ** n, 2 ** n), complex)
    for i in range(2 ** n):
        out[i, :] = psi[tuple((i >> k) & 1 for k in range(n))]
    return out


def _fs_usage(g):
    n, qs, _ = g
    if n == "cx":
        return {qs[0]: "d", qs[1]: "x"}
    if n in ("cz", "cp", "rzz"):
        return {q: "d" for q in qs}
    if n in _FS_DIAG1:
        return {qs[0]: "d"}
    if n in ("x", "rx"):
        return {qs[0]: "x"}
    return {qs[0]: "f"}


def _fs_head_cone(ir, Wt, Wc, frozen):
    """Indices of the maximal head cone: gates on Wt u Wc that use Wc only diagonally, are constant (not in `frozen`)
    and commute (per shared wire, both Z-diagonal or both X-diagonal) with every earlier gate left outside."""
    outside, cone = {}, []
    for i, g in enumerate(ir):
        u = _fs_usage(g)
        ok = i not in frozen and all(w in Wt or (w in Wc and us == "d") for w, us in u.items())
        if ok:
            for w, us in u.items():
                for o in outside.get(w, ()):
                    if not (o == us and us in ("d", "x")):
                        ok = False
        if ok:
            cone.append(i)
        else:
            for w, us in u.items():
                outside.setdefault(w, set()).add(us)
    return cone


def _fs_tail_cone(ir, Wt, Wc, frozen):
    m = len(ir)
    r = _fs_head_cone(ir[::-1], Wt, Wc, {m - 1 - i for i in frozen})
    return sorted(m - 1 - i for i in r)


def _fs_n2(ir):
    return sum(1 for g in ir if len(g[1]) == 2)


def _fs_wrap(x):
    return float((x + np.pi) % (2 * np.pi) - np.pi)


def _fs_zyz(W):
    """W = e^{i a} Rz(phi) Ry(theta) Rz(lam); returns time-ordered gates on a placeholder wire -1."""
    d = np.linalg.det(W)
    V = W / np.sqrt(d)
    theta = 2 * np.arctan2(abs(V[1, 0]), abs(V[0, 0]))
    s = np.angle(V[1, 1]) if abs(V[1, 1]) > 1e-12 else 0.0
    t = np.angle(V[1, 0]) if abs(V[1, 0]) > 1e-12 else 0.0
    if abs(V[1, 1]) > 1e-12 and abs(V[1, 0]) > 1e-12:
        phi, lam = s + t, s - t
    elif abs(V[1, 0]) <= 1e-12:
        phi, lam = 2 * s, 0.0
    else:
        phi, lam = 2 * t, 0.0
    return [("rz", [-1], float(lam)), ("ry", [-1], float(theta)), ("rz", [-1], float(phi))]


def _fs_cancel(ir):
    """Peephole on a short list: drop h.h, cx.cx on one pair and merge p.p on one wire when adjacent on their wires."""
    out = list(ir)
    changed = True
    while changed:
        changed = False
        for i in range(len(out)):
            g = out[i]
            j = next((k for k in range(i + 1, len(out)) if set(out[k][1]) & set(g[1])), None)
            if j is None:
                continue
            h = out[j]
            if g[0] == h[0] == "h" and g[1] == h[1]:
                out = out[:i] + out[i + 1:j] + out[j + 1:]
                changed = True
                break
            if g[0] == h[0] == "cx" and g[1] == h[1]:
                out = out[:i] + out[i + 1:j] + out[j + 1:]
                changed = True
                break
            if g[0] == h[0] == "p" and g[1] == h[1]:
                a = _fs_wrap(float(g[2]) + float(h[2]))
                rest = [] if abs(a) < 1e-12 else [("p", list(g[1]), a)]
                out = out[:i] + rest + out[i + 1:j] + out[j + 1:]
                changed = True
                break
    return out


# ------------------------------------------------------------------------------------------------ merge synthesis
def _fs_idx(vb, ab, l):
    return vb | (ab << 1) | sum(bit << (2 + k) for k, bit in enumerate(l))


def _fs_blk(Um, l, ain, aout):
    return Um[np.ix_([_fs_idx(0, aout, l), _fs_idx(1, aout, l)], [_fs_idx(0, ain, l), _fs_idx(1, ain, l)])]


def _fs_is_unitary(B):
    return np.allclose(B.conj().T @ B, np.eye(2), atol=1e-9)


def _fs_synth(T, Hc, v, A, ctrl, vls):
    """One block for H_b . T_a on span{|l, v, A = f_a(l)>: l in vls}; returns (gates, info) or None."""
    wires = [v, A] + list(ctrl)
    UT, UH = _fs_unitary(T, wires), _fs_unitary(Hc, wires)
    fa, fb, M = {}, {}, {}
    for l in vls:
        fa[l] = next((ai for ai in (0, 1) if _fs_is_unitary(_fs_blk(UT, l, ai, 0))), None)
        fb[l] = next((ao for ao in (0, 1) if _fs_is_unitary(_fs_blk(UH, l, 0, ao))), None)
        if fa[l] is None or fb[l] is None:
            return None
        M[l] = _fs_blk(UH, l, 0, fb[l]) @ _fs_blk(UT, l, fa[l], 0)
    tr = [g for g in T if (len(g[1]) == 1 and g[1][0] == A) or (g[0] == "cx" and g[1][1] == A)]
    tr += [g for g in Hc if (len(g[1]) == 1 and g[1][0] == A) or (g[0] == "cx" and g[1][1] == A)]
    tr = _fs_cancel(tr)
    UF = _fs_unitary(tr, wires)
    K = {}
    for l in vls:
        B = _fs_blk(UF, l, fa[l], fb[l])
        if not np.allclose(B, B[0, 0] * np.eye(2), atol=1e-9) or abs(abs(B[0, 0]) - 1) > 1e-9:
            return None
        K[l] = M[l] / B[0, 0]
    nk = len(ctrl)
    zero = tuple([0] * nk)
    units = [tuple(1 if j == k else 0 for j in range(nk)) for k in range(nk)]
    best = None
    for c in [None] + list(ctrl):
        cond = {l: (fb[l] == 1) and (c is None or l[ctrl.index(c)] == 1) for l in vls}
        R = [l for l in vls if cond[l]]
        N = [l for l in vls if not cond[l]]
        if not N:
            continue
        Kr = K[N[0]]
        ok = True
        for l in N:
            r = Kr.conj().T @ K[l]
            if not np.allclose(r, r[0, 0] * np.eye(2), atol=1e-9):
                ok = False
                break
        if not ok:
            continue
        if R:
            G = Kr.conj().T @ K[R[0]]
            G = G / np.sqrt(np.linalg.det(G))
            for l in R:
                r = Kr.conj().T @ K[l] @ G.conj().T
                if not np.allclose(r, r[0, 0] * np.eye(2), atol=1e-9):
                    ok = False
                    break
            if not ok:
                continue
            w, V = np.linalg.eig(G)
            V = V / np.linalg.norm(V, axis=0)
            q, _ = np.linalg.qr(V)          # eigenvectors of a normal matrix: orthonormalise
            V = q
            D = V.conj().T @ G @ V
            if not np.allclose(D, np.diag(np.diag(D)), atol=1e-9):
                continue
            beta0 = float(-2 * np.angle(D[0, 0]))
            betas = [beta0, beta0 + 2 * np.pi]
        else:
            V, betas = np.eye(2, dtype=complex), [0.0]
        for beta in betas:
            Rz = np.diag([np.exp(-0.5j * beta), np.exp(0.5j * beta)])
            psi = {}
            for l in vls:
                Wl = Kr @ V @ (Rz if cond[l] else np.eye(2)) @ V.conj().T
                r = Wl.conj().T @ K[l]
                if not np.allclose(r, r[0, 0] * np.eye(2), atol=1e-9):
                    psi = None
                    break
                psi[l] = float(np.angle(r[0, 0]))
            if psi is None or zero not in psi or any(u not in psi for u in units):
                continue
            coef = [_fs_wrap(psi[u] - psi[zero]) for u in units]
            quad = {}
            fit = True
            for l in vls:
                pred = psi[zero] + sum(coef[k] * l[k] for k in range(nk))
                res = _fs_wrap(psi[l] - pred)
                if abs(res) > 1e-9:
                    fit = False
            if not fit:
                for j in range(nk):
                    for k in range(j + 1, nk):
                        e = tuple(1 if t in (j, k) else 0 for t in range(nk))
                        if e not in psi:
                            continue
                        quad[(j, k)] = _fs_wrap(psi[e] - psi[zero] - coef[j] - coef[k])
                fit = True
                for l in vls:
                    pred = psi[zero] + sum(coef[k] * l[k] for k in range(nk))
                    pred += sum(a * l[j] * l[k] for (j, k), a in quad.items())
                    if abs(_fs_wrap(psi[l] - pred)) > 1e-9:
                        fit = False
                if not fit:
                    continue
            nquad = sum(1 for a in quad.values() if abs(a) > 1e-12)
            cost = _fs_n2(tr) + (0 if not R else (2 if c is None else 4)) + nquad
            if best is None or cost < best[0]:
                best = (cost, c, R, Kr, V, beta, coef, quad)
    if best is None:
        return None
    cost, c, R, Kr, V, beta, coef, quad = best
    g = list(tr)
    U0 = V.conj().T
    U4 = Kr @ V
    for nm, _, p in _fs_zyz(U0):
        g.append((nm, [v], p))
    if R:
        if c is None:
            g += [("rz", [v], beta / 2), ("cx", [A, v], None), ("rz", [v], -beta / 2), ("cx", [A, v], None)]
        else:
            q = beta / 4
            g += [("rz", [v], q), ("cx", [c, v], None), ("rz", [v], -q), ("cx", [A, v], None),
                  ("rz", [v], q), ("cx", [c, v], None), ("rz", [v], -q), ("cx", [A, v], None)]
    for nm, _, p in _fs_zyz(U4):
        g.append((nm, [v], p))
    for k, a in enumerate(coef):
        if abs(a) > 1e-12:
            g.append(("p", [ctrl[k]], a))
    for (j, k), a in quad.items():
        if abs(a) > 1e-12:
            g.append(("cp", [ctrl[j], ctrl[k]], a))
    g = [(nm, qs, (None if p is None else float(p))) for nm, qs, p in g]
    # _fs_build-time check: the block equals H_b . T_a on every valid link configuration, one common phase
    UG = _fs_unitary(g, wires)
    ref, new = [], []
    for l in vls:
        ref.append(_fs_blk(UH, l, 0, fb[l]) @ _fs_blk(UT, l, fa[l], 0))
        new.append(_fs_blk(UG, l, fa[l], fb[l]))
    ref, new = np.concatenate(ref, 1), np.concatenate(new, 1)
    ov = np.vdot(new.ravel(), ref.ravel())
    if abs(ov) < 1e-12:
        return None
    if np.abs(ref - (ov / abs(ov)) * new).max() > _FS_TOL:
        return None
    return g, {"cost": _fs_n2(g)}


# ------------------------------------------------------------------------------------------------ structure
_FS_CACHE = {}


def _fs_structure(ctx, names):
    key = (ctx.Lx, tuple(names))
    if key in _FS_CACHE:
        return _FS_CACHE[key]
    nd = int(ctx.n_data)
    valid = np.unique(np.concatenate([np.asarray(ctx.valid_codes(t), np.int64) for t in (0, 2)]))
    hops = sorted({nm for nm in names if nm.startswith("hop")})
    flips = {}
    for h in hops:
        f = 0
        for t in (0, 2):
            cs = np.asarray(ctx.valid_codes(t), np.int64)
            M = ctx.term_matrix(h, t).tocoo()
            for i, j, x in zip(M.row, M.col, M.data):
                if i != j and abs(x) > 1e-13:
                    f |= int(cs[i]) ^ int(cs[j])
        flips[h] = {q for q in range(nd) if (f >> q) & 1}
    cnt = {}
    for h in hops:
        for q in flips[h]:
            cnt[q] = cnt.get(q, 0) + 1
    verts = sorted(q for q, k in cnt.items() if k > 1)
    links = {v: sorted({q for h in hops if v in flips[h] for q in flips[h] if q not in verts}) for v in verts}
    ref = {h: [(n, list(q), p) for n, q, p in ctx.term_ir(h, _FS_REF_THETA)] for h in hops}
    ref2 = {h: [(n, list(q), p) for n, q, p in ctx.term_ir(h, _FS_REF_THETA2)] for h in hops}
    frozen = {}
    for h in hops:
        fz = set()
        for i, (g1, g2) in enumerate(zip(ref[h], ref2[h])):
            if g1[2] is not None and not isinstance(g1[2], (list, np.ndarray)):
                if abs(float(g1[2]) - float(g2[2])) > 1e-12:
                    fz.add(i)
        frozen[h] = fz
    rng = np.random.default_rng(12345)
    zdiag = {}
    for h in hops:
        ws = sorted({q for g in ref[h] for q in g[1]})
        pos = {w: i for i, w in enumerate(ws)}
        n = len(ws)
        psi = rng.normal(size=(2,) * n + (2,)) + 1j * rng.normal(size=(2,) * n + (2,))
        out = psi
        for g in ref[h]:
            out = _fs_apply(out, g, pos)
        dz = set()
        for w in ws:
            sgn = np.ones((2,) * n + (1,))
            sl = [slice(None)] * (n + 1)
            sl[pos[w]] = 1
            sgn[tuple(sl)] = -1
            o2 = sgn * psi
            for g in ref[h]:
                o2 = _fs_apply(o2, g, pos)
            if np.abs(o2 - sgn * out).max() < 1e-9:
                dz.add(w)
        zdiag[h] = (set(ws), dz)
    vl = {v: sorted({tuple((int(c) >> w) & 1 for w in links[v]) for c in valid}) for v in verts}
    st = {"nd": nd, "flips": flips, "verts": verts, "links": links, "ref": ref, "frozen": frozen, "zdiag": zdiag,
          "vl": vl}
    _FS_CACHE[key] = st
    return st


def _fs_plan(ctx, names):
    """Merges (a_pos, b_pos, v, anc_a, anc_b, T_idx, H_idx, block) for a factor list; decided at the reference angle."""
    key = ("plan", ctx.Lx, tuple(names))
    if key in _FS_CACHE:
        return _FS_CACHE[key]
    st = _fs_structure(ctx, names)
    nd, ref = st["nd"], st["ref"]
    cands = []
    for v in st["verts"]:
        Wc = set(st["links"][v])
        pos_v = [i for i, nm in enumerate(names) if nm.startswith("hop") and v in st["flips"][nm]]
        for ia, ib in zip(pos_v, pos_v[1:]):
            if any(not names[k].startswith("hop") for k in range(ia + 1, ib)):
                continue
            between_ok = True
            for k in range(ia + 1, ib):
                ws, dz = st["zdiag"][names[k]]
                if v in ws or any(w in ws and w not in dz for w in Wc):
                    between_ok = False
            if not between_ok:
                continue
            a, b = names[ia], names[ib]
            ancs_a = sorted({q for g in ref[a] for q in g[1] if q >= nd})
            ancs_b = sorted({q for g in ref[b] for q in g[1] if q >= nd})
            found = None
            for A in ancs_a:
                for B in ancs_b:
                    T_idx = _fs_tail_cone(ref[a], {v, A}, Wc, st["frozen"][a])
                    H_idx = _fs_head_cone(ref[b], {v, B}, Wc, st["frozen"][b])
                    if not T_idx or not H_idx:
                        continue
                    T = [ref[a][i] for i in T_idx]
                    Hc = [tuple((g[0], [A if q == B else q for q in g[1]], g[2])) for g in (ref[b][i] for i in H_idx)]
                    if any(q == A for g in (ref[b][i] for i in H_idx) for q in g[1]) and A != B:
                        continue
                    old = _fs_n2(T) + _fs_n2(Hc)
                    res = _fs_synth(T, Hc, v, A, st["links"][v], st["vl"][v])
                    if res is None or res[1]["cost"] >= old:
                        continue
                    gain = old - res[1]["cost"]
                    if found is None or gain > found[0]:
                        found = (gain, A, B, T_idx, H_idx, res[0])
            if found is not None:
                cands.append((found[0], ia, ib, v, found[1], found[2], found[3], found[4], found[5]))
    cands.sort(key=lambda x: (-x[0], x[1], x[2]))
    used_tail, used_head, merges = set(), set(), []
    for c in cands:
        _, ia, ib, v, A, B, T_idx, H_idx, blk = c
        if ia in used_tail or ib in used_head:
            continue
        # cones of one hop must be disjoint (head cone of an earlier merge vs tail cone of a later one)
        clash = False
        for m in merges:
            if m[1] == ia and set(m[6]) & set(T_idx):
                clash = True
            if m[0] == ib and set(m[5]) & set(H_idx):
                clash = True
        if clash:
            continue
        used_tail.add(ia)
        used_head.add(ib)
        merges.append((ia, ib, v, A, B, T_idx, H_idx, blk))
    _FS_CACHE[key] = merges
    return merges


def _fs_assign_ancillas(ctx, names, merges, nd):
    """Physical ancilla wire for every (factor position, local anc wire); chains (merges) share one wire."""
    st_anc = {}
    for i, nm in enumerate(names):
        st_anc[i] = sorted({q for g in ctx.term_ir(nm, _FS_REF_THETA) for q in g[1] if q >= nd})
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x

    for i, ancs in st_anc.items():
        for q in ancs:
            find((i, q))
    for ia, ib, v, A, B, *_ in merges:
        parent[find((ib, B))] = find((ia, A))
    groups = {}
    for x in list(parent):
        groups.setdefault(find(x), []).append(x)
    ivals = sorted(((min(p for p, _ in mem), max(p for p, _ in mem)), r) for r, mem in groups.items())
    wires = list(range(nd, int(ctx.n_wires)))
    busy = []                     # (end position, wire)
    colour = {}
    for (lo, hi), r in ivals:
        free = [w for w in wires if all(not (e >= lo and w == ww) for e, ww in busy)]
        if not free:
            raise RuntimeError("frameshare 003: out of ancilla wires")
        w = free[0]
        busy.append((hi, w))
        colour[r] = w
    return {x: colour[find(x)] for x in parent}


def _fs_build(ctx):
    names = [f["name"] for f in ctx.factors]
    nd = int(ctx.n_data)
    merges = _fs_plan(ctx, names)
    amap = _fs_assign_ancillas(ctx, names, merges, nd)
    drop = {i: set() for i in range(len(names))}
    pre = {i: [] for i in range(len(names))}
    for ia, ib, v, A, B, T_idx, H_idx, blk in merges:
        drop[ia] |= set(T_idx)
        drop[ib] |= set(H_idx)
        w = amap[(ia, A)]
        pre[ib] += [(nm, [w if q == A else q for q in qs], p) for nm, qs, p in blk]
    ir = []
    for i, f in enumerate(ctx.factors):
        g = [(n, list(q), p) for n, q, p in ctx.term_ir(f["name"], f["theta"])]
        ir += pre[i]
        for j, (n, qs, p) in enumerate(g):
            if j in drop[i]:
                continue
            ir.append((n, [amap.get((i, q), q) if q >= nd else q for q in qs], p))
    return ir


# ================================================================================================ diag phase folding
# The diagonal term exp(-i theta H_diag) is the phase polynomial of the continued H3 diag circuit (CX network + p / rz):
# sum_T lambda_T(theta) f_T(x) with f_T the parity of the data wires in T at the diag's slot.  Every wire value of the
# segment circuit is tracked as an affine function of path variables (inputs, ancilla zeros, and one fresh variable per
# non-diagonal one-qubit gate output); a phase e^{i lambda f} may sit at any point where some wire (or the XOR of two or
# three wires) holds the same affine function, because every path of the path sum receives the same factor there.  Terms
# that would need a parity ladder are first re-expressed with the don't-care patterns of the valid codes on their wires.
_DIAG_G = {"p", "rz", "cz", "cp", "rzz", "s", "sdg", "z", "gphase"}
_FOLD_REF = (0.37, 1.37)
_FOLD = {}
_FOLD_WIN3 = 400      # three-wire placements are searched within this many gates of the slot (build time)


def _fold_track(ir, nw, nd):
    """Affine function held by every wire before each gate (and after the last): int with bit 0 = constant 1, bit 1+w =
    the input of data wire w, higher bits fresh path variables; ancillas start at the constant 0."""
    F = [(1 << (1 + w)) if w < nd else 0 for w in range(nw)]
    nxt = 1 + nw
    hist = []
    for nm, qs, _ in ir:
        hist.append(tuple(F))
        if not qs:
            continue
        if nm == "cx":
            F[qs[1]] ^= F[qs[0]]
        elif nm == "x":
            F[qs[0]] ^= 1
        elif nm in _DIAG_G:
            pass
        else:
            for q in qs:
                F[q] = 1 << nxt
                nxt += 1
    hist.append(tuple(F))
    return hist


def _diag_poly(ctx, theta):
    """{data-wire mask: p-angle} of the continued H3 diag circuit at theta (phase e^{i angle parity}), or None when the
    circuit is not a CX network that closes to the identity with p / rz phases on data wires."""
    g = ctx.term_ir("diag", theta)
    nd = int(ctx.n_data)
    par = {}
    terms = {}
    for nm, qs, p in g:
        if not qs:
            if nm == "gphase":
                continue
            return None
        if any(q >= nd for q in qs):
            return None
        if nm == "cx":
            par[qs[1]] = par.get(qs[1], 1 << qs[1]) ^ par.get(qs[0], 1 << qs[0])
        elif nm in ("p", "rz"):
            S = par.get(qs[0], 1 << qs[0])
            terms[S] = terms.get(S, 0.0) + float(p)
        else:
            return None
    if any(m != (1 << q) for q, m in par.items()):
        return None
    return terms


def _fold_cost_tables(hist):
    """per position: dict function (constant bit dropped) -> (wire, constant)."""
    tabs = []
    for H in hist:
        d = {}
        for w, f in enumerate(H):
            d.setdefault(f & ~1, (w, f & 1))
        tabs.append(d)
    return tabs


def _fold_find(g, tabs, hist, slot, max_k=3):
    """cheapest placement of the affine function g (constant bit included): (cost, pos, wires, const) or None.
    cost 0: one wire holds g; 1: two wires; 3: three wires (cx . rzz . cx).  Positions are tried nearest to the slot."""
    g0 = g & ~1
    order = sorted(range(len(tabs)), key=lambda i: (abs(i - slot), i))
    for i in order:
        hit = tabs[i].get(g0)
        if hit is not None:
            return (0, i, (hit[0],), (g ^ hit[1]) & 1)
    for i in order:
        d, H = tabs[i], hist[i]
        for w, f in enumerate(H):
            o = d.get((g0 ^ f) & ~1)
            if o is not None and o[0] != w:
                return (1, i, (w, o[0]), (g ^ f ^ o[1]) & 1)
    if max_k < 3:
        return None
    for i in order:
        if abs(i - slot) > _FOLD_WIN3:
            break
        d, H = tabs[i], hist[i]
        n = len(H)
        for w1 in range(n):
            for w2 in range(w1 + 1, n):
                o = d.get((g0 ^ H[w1] ^ H[w2]) & ~1)
                if o is not None and o[0] not in (w1, w2):
                    return (3, i, (w1, w2, o[0]), (g ^ H[w1] ^ H[w2] ^ o[1]) & 1)
    return None


def _fold_reexpress(T, valid, cost_of):
    """Re-express the parity of the wires T on the valid codes (don't-cares elsewhere) as a combination of parities of
    subsets of T: [(subset, coefficient)] with chi_T = a_0 + sum a_j chi_{S_j} on every occurring pattern, or None."""
    pats = np.unique(np.stack([(valid >> q) & 1 for q in T], axis=1), axis=0)
    subs = [s for k in range(1, len(T) + 1) for s in itertools.combinations(range(len(T)), k)]
    A = np.array([[1.0] + [(-1.0) ** int(sum(p[i] for i in s)) for s in subs] for p in pats])
    rhs = np.array([(-1.0) ** int(p.sum()) for p in pats])
    cvec = np.array([0.0] + [cost_of(tuple(T[i] for i in s)) + 0.01 for s in subs])
    r = linprog(np.concatenate([cvec, cvec]), A_eq=np.hstack([A, -A]), b_eq=rhs, bounds=(0, None), method="highs")
    if r.status != 0:
        return None
    w = r.x[:len(cvec)] - r.x[len(cvec):]
    w = np.round(w * 8.0) / 8.0                      # the vertex solutions are small dyadic rationals
    if np.abs(A @ w - rhs).max() > 1e-12:
        return None
    return [(tuple(T[i] for i in s), float(x)) for s, x in zip(subs, w[1:]) if x != 0.0]


def _fold_plan(ctx, names, base_ir):
    """theta-free plan of the diag insertions for a factor list: per diag slot a list of
    (pos, kind, wires, sign, [(H3 term mask, coefficient)])."""
    key = (ctx.Lx, tuple(names), _SIGN[0])
    if key in _FOLD:
        return _FOLD[key]
    nd, nw = int(ctx.n_data), int(ctx.n_wires)
    ref = [_diag_poly(ctx, t) for t in _FOLD_REF]
    slots = [i for i, nm in enumerate(names) if nm == "diag"]
    if any(r is None for r in ref) or not slots:
        _FOLD[key] = None
        return None
    masks = sorted(m for m in set(ref[0]) | set(ref[1]) if abs(ref[0].get(m, 0.0)) > 1e-12 or
                   abs(ref[1].get(m, 0.0)) > 1e-12)
    valid = np.unique(np.concatenate([np.asarray(ctx.valid_codes(t), np.int64) for t in (0, 2)]))
    hist = _fold_track(base_ir["ir"], nw, nd)
    tabs = _fold_cost_tables(hist)
    plans = []
    for si in base_ir["slots"]:
        end = hist[si]

        def g_of(ws):
            g = 0
            for w in ws:
                g ^= end[w]
            return g

        memo = {}

        def find(ws):
            ws = tuple(sorted(ws))
            if ws not in memo:
                memo[ws] = _fold_find(g_of(ws), tabs, hist, si)
            return memo[ws]

        def cost_of(ws):
            f = find(ws)
            if f is not None:
                return f[0]
            return 2 * (len(ws) - 2) + 1 if len(ws) >= 2 else 0

        # term list: (wires, [(H3 mask, coefficient)])
        items = {}
        for m in masks:
            T = tuple(q for q in range(nd) if (m >> q) & 1)
            c = cost_of(T)
            rep = None
            if c > 1 and len(T) >= 3:
                rep = _fold_reexpress(T, valid, cost_of)
                if rep is not None and sum(cost_of(S) for S, _ in rep) >= c:
                    rep = None
            if rep is None:
                rep = [(T, 1.0)]
            for S, a in rep:
                items.setdefault(S, []).append((m, a))
        # drop terms whose total coefficient vanishes at both reference angles (structural, never angle-valued)
        plan = []
        for S, contrib in sorted(items.items(), key=lambda t: (len(t[0]), t[0])):
            if all(abs(sum(a * r.get(m, 0.0) for m, a in contrib)) < 1e-12 for r in ref):
                continue
            if g_of(S) & ~1 == 0:              # a constant parity on the valid image: a global phase
                continue
            f = find(S)
            if f is None:
                plan.append((si, "ladder", S, 0, contrib))
            else:
                cost, pos, ws, const = f
                kind = {0: "rz", 1: "rzz", 3: "rzz3"}[cost]
                plan.append((pos, kind, ws, const, contrib))
        plans.append(plan)
    _FOLD[key] = plans
    return plans


def _fold_emit(ir, plans, lam):
    """insert the planned gates; lam = {H3 mask: p-angle at this case's diag angle} per slot (list)."""
    ins = {}
    for plan, L in zip(plans, lam):
        for pos, kind, ws, const, contrib in plan:
            ang = float(sum(a * L.get(m, 0.0) for m, a in contrib))
            s = -1.0 if const else 1.0
            if kind == "rz":
                g = [("rz", [ws[0]], s * ang)]
            elif kind == "rzz":
                g = [("rzz", [ws[0], ws[1]], s * ang)]
            elif kind == "rzz3":
                g = [("cx", [ws[0], ws[1]], None), ("rzz", [ws[1], ws[2]], s * ang), ("cx", [ws[0], ws[1]], None)]
            else:
                lad = [("cx", [w, ws[-1]], None) for w in ws[:-2]]
                g = lad + [("rzz", [ws[-2], ws[-1]], ang)] + lad[::-1]
            ins.setdefault(pos, []).extend(g)
    out = []
    for i, gt in enumerate(ir):
        out += ins.get(i, [])
        out.append(gt)
    out += ins.get(len(ir), [])
    return out


# ================================================================================================ segment build
class _SubCtx:
    """the case context restricted to a run of factors (for the frameshare 003 hop-run code)."""

    def valid_codes(self, twoB):
        return self.base.valid_codes(twoB)

    def term_matrix(self, name, twoB):
        return self.base.term_matrix(name, twoB)

    def term_ir(self, name, theta):
        return self.base.term_ir(name, theta)


def _sub(ctx, factors):
    s = _SubCtx()
    s.base, s.factors, s.Lx, s.n_data, s.n_wires = ctx, factors, ctx.Lx, ctx.n_data, ctx.n_wires
    return s


def _hop_run_ir(ctx, run):
    """a run of hop factors: the frameshare 003 carried hop run when it is the full hop group in order, else H3."""
    names = [f["name"] for f in run]
    full = ["hop%d" % i for i in range(3 * int(ctx.Lx) - 2)]
    if names == full:
        return [(n, list(q), p) for n, q, p in _fs_build(_sub(ctx, run))]
    out = []
    for f in run:
        out += [(n, list(q), p) for n, q, p in ctx.term_ir(f["name"], f["theta"])]
    return out


def _base(ctx):
    """the segment without its diag factors: {'ir': gates, 'slots': [index where each diag factor sits]}."""
    ir, slots = [], []
    i, fs = 0, list(ctx.factors)
    while i < len(fs):
        f = fs[i]
        if f["name"] == "diag":
            slots.append(len(ir))
            i += 1
            continue
        if f["kind"] == "plaq" and _analyse(ctx, f["name"]) is not None:
            run = []
            while i < len(fs) and fs[i]["kind"] == "plaq" and _analyse(ctx, fs[i]["name"]) is not None:
                run.append((fs[i]["name"], fs[i]["theta"], _analyse(ctx, fs[i]["name"])))
                i += 1
            ir += _run_ir(ctx, run)
            continue
        if f["name"].startswith("hop"):
            run = []
            while i < len(fs) and fs[i]["name"].startswith("hop"):
                run.append(fs[i])
                i += 1
            ir += _hop_run_ir(ctx, run)
            continue
        ir += [(n, list(q), p) for n, q, p in ctx.term_ir(f["name"], f["theta"])]
        i += 1
    return {"ir": ir, "slots": slots}


def build(ctx):
    best = None
    for sign in (False, True):
        _SIGN[0] = sign
        g = _build1(ctx)
        if sign:
            g = _absorb(g, int(ctx.n_wires), int(ctx.n_data))
            g2 = _hcx_absorb(g, int(ctx.n_wires), int(ctx.n_data))
            if _key(g2) < _key(g):
                g = g2
        k = _key(g)
        if best is None or k < best[0]:
            best = (k, g)
    _SIGN[0] = False
    return best[1]


def _build1(ctx):
    names = [f["name"] for f in ctx.factors]
    base = _base(ctx)
    ir = base["ir"]
    if base["slots"]:
        plans = _fold_plan(ctx, names, base)
        if plans is None:
            # no fold: the continued H3 diag at its slot
            out, k = [], 0
            dth = [f["theta"] for f in ctx.factors if f["name"] == "diag"]
            for s, th in zip(base["slots"], dth):
                out += ir[k:s] + [(n, list(q), p) for n, q, p in ctx.term_ir("diag", th)]
                k = s
            ir = out + ir[k:]
        else:
            lam = [_diag_poly(ctx, f["theta"]) for f in ctx.factors if f["name"] == "diag"]
            ir = _fold_emit(ir, plans, lam)
    return _fuse(ir)
