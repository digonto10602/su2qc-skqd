"""Round 3, family startreach (spin network): round-2 restricted layer, then support-aware CNOT-phase region resynthesis.

SUMMARY: the round-2 circuit (one-hot B=1 start; per term the continued H3 circuit, the LinRot block synthesis or the pivot-frame plaquette on the touched strings, the restricted Walsh diagonal; support-constant reduction; pp2), then up to 6 rounds of a new pass: every maximal block of CX / rzz / cz / cp / p / rz / x gates on at most 7 wires that can be gathered at its first gate is replaced by a cheaper CNOT-phase block that equals it only on the region values the structural support carries there (don't cares elsewhere): its final linear map may differ by the annihilator of those values, its phase function is refitted on them with a sparse parity set (backward elimination over all parities of the block's wires) and resynthesised as the block's own network with gates deleted, as a Gray-synth network or as a TSP parity walk into one wire, the cheapest kept; the parity weights are a fixed pseudo-inverse of the case's own phase values, so they stay affine in the angles on one gate list; each round is followed by the support-constant reduction and pp2, and is kept only if the final states at 2 reference and 6 extra sample points equal the unoptimised ones to 1e-9.
WHY: each replaced block acts as W (x) 1 and its replacement W' agrees with W up to one constant phase on every column of the region values present in the generic structural support (kron_agree_of_support, perm_conj_diagonal), which contains the support at every angle set, the blocks only move past gates on disjoint wires or past gates that close their wires (kron_disjoint_comm), and the phase weights lie in the span checked at redundant sample points, so the state equals the round-2 state (itself exact by agree_on_reachable_n / circuit_exact_on_reachable) up to a global phase at every angle set.
DISCOVERY: after the round-2 start pipeline the region values that the structural support carries make many CNOT-phase blocks (relative-phase Toffoli interiors, hop multiplexor walks, cone frames) cheaper once their phase function is refitted on those values only: 2x3 HD B0 / B1 170 / 202 -> 162 / 175 and HPD 285 / 319 -> 277 / 291, 2x4 HD 279 / 325 -> 252 / 290 and HPD 501 / 546 -> 469 / 507 two-qubit gates.
DISCOVERY: the pass pays only when a block's phase is fitted as one affine family in the angles (the span of its values at 8-10 sample points, where all constant frame phases collapse into one direction) instead of spanning every parity separately: per-parity spanning gave 2x3 B1 HD 202 -> 197, the family fit 175; the block's own network with gates deleted, Gray-synth and a TSP parity walk into one wire each win some of the blocks.
DISCOVERY: _tsp_walk of termresynth-002 (copied into startreach-002) can drop a term: a node that has become the rzz anchor of a removed term can itself be removed later, and the terms attached to it are never emitted (seen in a 2x3 B0 HPD region walk, parity 0b111 missing); its plaquette uses are guarded by the build-time simulation, and the region pass uses a copy that never removes an anchor.
"""
FAMILY = "startreach"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["start", "start+layer:*"]
RULES = ["agree_on_reachable_n", "circuit_exact_on_reachable", "exp_step_maps", "exp_mulVec_supported",
         "kron_agree_of_support", "cry_as_rzz", "cx_xorLinear",
         "kron_disjoint_comm", "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target", "cx_involutive",
         "perm_eq_of_fun_eq", "exp_conj_frame", "exp_agree_on_invariant", "exp_xt_diag", "exp_sum_commuting",
         "zz_on_parity_wire", "rzz_as_cx_rz_cx", "perm_conj_diagonal", "relphase_cancel", "compose_exact_on_invariant", "exact_on_span"]

import itertools
import math

import numpy as np
from scipy.optimize import linprog

REF = 0.37                      # fixed reference angle of the per-term choice (never the case's angle)
TWO_Q = ("cx", "cz", "cp", "rzz")

# Roles of the one-hot qubits of the spin-network B=1 start (measured layout of the start object):
# pivot = the sin(a) string, c1 / c2 = the cos(a) pair (c2 carries sign s1), s2 = second sin string (sign s2).
_ROLES = {3: {"pivot": 10, "c1": 7, "c2": 11, "s2": None},
          4: {"pivot": 13, "c1": 10, "c2": 17, "s2": 14}}

_PLAN = {}                      # (Lx, sector, factor names) -> per factor (label | None, contract, local reach)


def _n2q(ir):
    return sum(1 for g in ir if g[0] in TWO_Q)


def _cry(ctrl, tgt, phi, on):
    """ry(phi) on tgt when ctrl == on, identity otherwise: exp(-i s phi/4 Z_c Y_t) as one rzz between the
    basis change Y = rx(-pi/2) Z rx(pi/2), then ry(phi/2) (s = +1 for on = 0, -1 for on = 1)."""
    sg = 1.0 if on == 0 else -1.0
    return [("rx", [tgt], math.pi / 2), ("rzz", [ctrl, tgt], sg * phi / 2),
            ("rx", [tgt], -math.pi / 2), ("ry", [tgt], phi / 2)]


def _start(ctx, a, signs):
    """B0: X on the set bits of the vacuum; B1: the one-hot preparation."""
    s0 = [int(c) for c in ctx.reachable()[0]]
    common_set = s0[0]
    diff = 0
    for c in s0:
        common_set &= c
        diff |= c ^ s0[0]
    ir = [("x", [q], None) for q in range(ctx.n_data) if common_set >> q & 1]
    if ctx.sector == "B0":
        if len(s0) != 1:
            raise ValueError("B0 start is not one string")
        return ir
    R = _ROLES[ctx.Lx]
    hot = sorted(q for q in (R["pivot"], R["c1"], R["c2"], R["s2"]) if q is not None)
    if hot != [q for q in range(ctx.n_data) if diff >> q & 1] or len(s0) != len(hot):
        raise ValueError("B1 start support is not the one-hot layout of _ROLES")
    if any(bin(c & diff).count("1") != 1 for c in s0):
        raise ValueError("B1 start strings are not one-hot")
    sg = list(signs)
    p, c1, c2, s2 = R["pivot"], R["c1"], R["c2"], R["s2"]
    s1 = float(sg[0])
    # pivot: cos(a)|0> + sin(a)|1>
    ir.append(("ry", [p], 2.0 * a))
    # pivot = 0 branch: c1 -> (s1 |0> + |1>)/sqrt2 (the |0> part becomes c2)
    ir += _cry(p, c1, 2.0 * math.atan2(1.0, s1), 0)
    # c2 := 1 xor c1 xor pivot (one-hot on the support)
    ir += [("cx", [c1, c2], None), ("cx", [p, c2], None), ("x", [c2], None)]
    if s2 is not None:
        # pivot = 1 branch: s2 -> (|0> + s2sign |1>)/sqrt2, then clear the pivot where s2 is set
        ir += _cry(p, s2, 2.0 * math.atan2(float(sg[1]), 1.0), 1)
        ir.append(("cx", [s2, p], None))
    return ir


def _plan(ctx):
    """Per factor: None (continued H3 term), ('lin', law) (LinRot block synthesis on the touched components) or
    ('tr', a) (pivot-frame plaquette synthesis on all valid codes or on the touched components only); the cheapest
    two-qubit count at the fixed reference angle REF wins."""
    key = (ctx.Lx, ctx.sector, tuple(f["name"] for f in ctx.factors))
    if key in _PLAN:
        return _PLAN[key]
    out = []
    for k, f in enumerate(ctx.factors):
        out.append(_term_choice(ctx, k, f))
    if ctx.Lx in _DESCENT_LX:
        # one coordinate-descent sweep over the term options on the finished key at the fixed reference points
        cur = _plan_key(ctx, out)
        for _ in range(_SWEEPS):
            moved = False
            for k, f in enumerate(ctx.factors):
                tkey = (ctx.Lx, ctx.sector, tuple(g["name"] for g in ctx.factors[:k + 1]))
                for alt in _CANDS.get(tkey, ()):
                    if alt is out[k]:
                        continue
                    trial = out[:k] + [alt] + out[k + 1:]
                    kk = _plan_key(ctx, trial)
                    if kk < cur:
                        cur, out, moved = kk, trial, True
            if not moved:
                break
    _PLAN[key] = out
    return out


_DESCENT_LX = (3,)
_SWEEPS = 3
_CANDS = {}


def _finish(ctx, ir, dec):
    ir = _reduce(ir, dec)
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g


def _ref_circuits(ctx, plan):
    refs = []
    for j in range(len(_REF_POINTS)):
        th = _ref_thetas(len(ctx.factors), j)
        for sg in _sign_patterns(ctx):
            refs.append(_assemble(ctx, plan, th, _REF_POINTS[j] * 0.77 + 0.1, sg))
    sk = _skel(refs[0])
    if any(_skel(r) != sk for r in refs):
        raise ValueError("reference gate lists differ in skeleton")
    return refs, sk


def _plan_key(ctx, plan):
    """Worst (n_2q, two-qubit depth, n_1q) over the sign patterns of the finished circuit at reference point 0."""
    refs, _ = _ref_circuits(ctx, plan)
    dec = _decide(refs)
    n = len(_sign_patterns(ctx))
    return max(_key(_finish(ctx, r, dec)) for r in refs[:n])


_TERM = {}


def _term_choice(ctx, k, f):
    nm = f["name"]
    tkey = (ctx.Lx, ctx.sector, tuple(g["name"] for g in ctx.factors[:k + 1]))
    if tkey in _TERM:
        return _TERM[tkey]
    if f["kind"] == "diag":
        terms = _diag_terms(ctx, k)
        best = None
        if terms is not None and _n2q(_diag_emit(terms, REF)) < _n2q(ctx.term_ir(nm, REF)) and \
                _verify(ctx, k, lambda t, terms=terms: _diag_emit(terms, t)):
            best = ("diag", terms)
        _TERM[tkey] = best
        return best
    from scipy.sparse import csgraph
    reach, lin = ctx.c2x4.reach, ctx.c2x4.linsynth
    twoB = 0 if ctx.sector == "B0" else 2
    codes = np.asarray(ctx.valid_codes(twoB), np.int64)
    pos = {int(c): i for i, c in enumerate(codes)}
    sets = ctx.reachable()
    H = ctx.term_matrix(nm, twoB).tocsr()
    A = (abs(H) > 1e-12).astype(np.int8).tocsr()
    A.setdiag(0)
    A.eliminate_zeros()
    _, lab = csgraph.connected_components(A, directed=False)
    touched = np.unique(lab[[pos[int(c)] for c in sets[k]]])
    idx = np.flatnonzero(np.isin(lab, touched))
    states = [int(c) for c in codes[idx]]
    cands = [(_n2q(ctx.term_ir(nm, REF)), 0, None)]
    if len(idx) <= _MAX_TOUCH:
        h = H[idx][:, idx].toarray()

        def syn(t, states=states, h=h):
            with lin.use_linear("lp"):
                return [(g[0], [int(q) for q in g[1]], g[2]) for g in reach.synth_on(states, h, ctx.n_data, t)]
        base = syn(REF)
        if _n2q(base) < cands[0][0] or ctx.Lx in _DESCENT_LX:
            law = _fit_law(syn, base)
            if _verify(ctx, k, lambda t, law=law: _at(law, t)):
                cands.append((_n2q(base), 1, ("lin", law)))
    for j, restrict in enumerate((None, (twoB, frozenset(states)))):
        if f["kind"] != "plaq":
            continue
        a = _analyse(ctx, nm, restrict)
        if a is not None and _verify(ctx, k, lambda t, a=a: _emit(a, t)):
            cands.append((_n2q(_emit(a, REF)), 2 + j, ("tr", a)))
    cands.sort(key=lambda c: (c[0], c[1]))
    best = cands[0][2]
    _CANDS[tkey] = [c[2] for c in cands]
    _TERM[tkey] = best
    return best


_PERIOD = {"p": 2 * math.pi, "rz": 4 * math.pi, "ry": 4 * math.pi, "rx": 4 * math.pi, "cp": 2 * math.pi,
           "rzz": 4 * math.pi, "gphase": 2 * math.pi}
_LAW_PTS = (1.37, -0.91, 2.6)   # fit partner and verification angles of the angle-linear synthesis (fixed)


def _wrap(x, per):
    return (x + per / 2) % per - per / 2


def _fit_law(syn, base):
    """The angle-linear synthesis emits parameters p0 + b (theta - REF) on a theta-free gate list (linsynth LinRot):
    fit b from REF and one partner, verify gate list, constants and parameters at further angles, return the law."""
    part = syn(_LAW_PTS[0])
    sk = [(g[0], tuple(g[1])) for g in base]
    if [(g[0], tuple(g[1])) for g in part] != sk:
        raise ValueError("restricted synthesis changes its gate list with the angle")
    law = []
    for (nm, qs, p), (_, _, q) in zip(base, part):
        if nm in _PERIOD:
            law.append((nm, qs, float(p), (float(q) - float(p)) / (_LAW_PTS[0] - REF)))
        else:
            law.append((nm, qs, p, None))
    for t in _LAW_PTS[1:]:
        chk = syn(t)
        if [(g[0], tuple(g[1])) for g in chk] != sk:
            raise ValueError("restricted synthesis changes its gate list with the angle")
        for (nm, qs, p0, b), (_, _, q) in zip(law, chk):
            if b is not None:
                if abs(_wrap(p0 + b * (t - REF) - float(q), _PERIOD[nm])) > 1e-12:
                    raise ValueError(f"{nm} on {qs} is not affine in the angle")
            elif (p0 is None) != (q is None) or (p0 is not None and not np.array_equal(np.asarray(p0, complex),
                                                                                       np.asarray(q, complex))):
                raise ValueError(f"constant gate {nm} on {qs} differs between angles")
    return law


def _at(law, th):
    return [(nm, list(qs), (p0 + b * (th - REF)) if b is not None else (None if p0 is None else np.array(p0)))
            for nm, qs, p0, b in law]


_MAX_TOUCH = 500                # largest touched set tried with the block synthesis (larger sets lose to H3 and are slow)


# ------------------------------------------------------------------ diagonal factor on the reachable set
def _diag_cost(w):
    return 0 if w <= 1 else 2 * w - 3


def _phase_poly(ir, n):
    """Parity masks of a CX + p gate list (the H3 diagonal circuit): the set of masks that carry a phase."""
    par = [1 << q for q in range(n)]
    masks = set()
    for nm, qs, p in ir:
        if nm == "cx":
            par[qs[1]] ^= par[qs[0]]
        elif nm == "p":
            masks.add(par[qs[0]])
        else:
            raise ValueError(f"diagonal circuit holds a {nm} gate")
    if any(par[q] != 1 << q for q in range(n)):
        raise ValueError("CX network of the diagonal circuit does not close")
    return masks


def _solve_exact(A, rhs):
    x = np.linalg.lstsq(A, rhs, rcond=None)[0]
    return x, float(np.abs(A @ x - rhs).max()) if len(rhs) else 0.0


def _diag_terms(ctx, k):
    """Walsh terms {mask: w} with sum_S w_S Z_S(x) = H_diag(x) - const on every codeword x of the reachable set before
    factor k; columns: every sub-mask of a phase mask of the H3 diagonal circuit (and the empty mask); the support is
    pruned greedily (most expensive column first) while the system stays exactly solvable, and an exact solution is
    required (residual <= 1e-12)."""
    twoB = 0 if ctx.sector == "B0" else 2
    codes = np.asarray(ctx.valid_codes(twoB), np.int64)
    pos = {int(c): i for i, c in enumerate(codes)}
    S = np.asarray(ctx.reachable()[k], np.int64)
    hd = ctx.term_matrix(ctx.factors[k]["name"], twoB).diagonal()
    if np.abs(hd.imag).max() > 1e-13:
        raise ValueError("diagonal generator is not real")
    f = np.array([hd.real[pos[int(x)]] for x in S])
    cols = {0}
    for m in _phase_poly(ctx.term_ir(ctx.factors[k]["name"], REF), ctx.n_data):
        bits = [q for q in range(ctx.n_data) if m >> q & 1]
        for r in range(len(bits) + 1):
            for c in itertools.combinations(bits, r):
                cols.add(sum(1 << q for q in c))
    cols = sorted(cols, key=lambda m: (bin(m).count("1"), m))
    allbits = 0
    for m in cols:
        allbits |= m
    proj, idx = np.unique(S & allbits, return_index=True)
    rhs = f[idx]
    # every codeword with the same projection must carry the same value, else the columns cannot represent f
    o = np.searchsorted(proj, S & allbits)
    if np.abs(f - rhs[o]).max() > 1e-12:
        return None

    def mat(cs):
        M = np.empty((len(proj), len(cs)))
        for j, m in enumerate(cs):
            par = np.zeros(len(proj), np.int64)
            for q in range(ctx.n_data):
                if m >> q & 1:
                    par ^= (proj >> q) & 1
            M[:, j] = 1.0 - 2.0 * par
        return M
    Afull = mat(cols)
    x, res = _solve_exact(Afull, rhs)
    if res > 1e-12:
        return None
    wcost = np.array([float(_diag_cost(bin(m).count("1"))) for m in cols])
    cands = []
    # (i) greedy pruning, most expensive column first
    cur = list(range(len(cols)))
    for j in sorted(cur, key=lambda j: (-wcost[j], -bin(cols[j]).count("1"), cols[j])):
        if wcost[j] == 0:
            continue
        trial = [i for i in cur if i != j]
        if _solve_exact(Afull[:, trial], rhs)[1] <= 1e-12:
            cur = trial
    cands.append(cur)
    # (ii) cost-weighted, iteratively reweighted L1 on the projected system (column span basis); every LP support
    #      is pruned greedily as in (i)
    U_, s_, _ = np.linalg.svd(np.hstack([Afull, rhs[:, None]]), full_matrices=False)
    U_ = U_[:, s_ > 1e-9 * s_[0]]
    Ap, bp = U_.T @ Afull, U_.T @ rhs
    n = len(cols)
    wt = wcost + 0.01
    for _ in range(8):
        r = linprog(np.concatenate([wt, wt]), A_eq=np.hstack([Ap, -Ap]), b_eq=bp, bounds=(0, None), method="highs")
        if r.status != 0:
            break
        w = r.x[:n] - r.x[n:]
        sel = [j for j in range(n) if abs(w[j]) > 1e-9 or wcost[j] == 0]
        if _solve_exact(Afull[:, sel], rhs)[1] <= 1e-12:
            for j in sorted(sel, key=lambda j: (-wcost[j], -bin(cols[j]).count("1"), cols[j])):
                if wcost[j] == 0:
                    continue
                trial = [i for i in sel if i != j]
                if _solve_exact(Afull[:, trial], rhs)[1] <= 1e-12:
                    sel = trial
            cands.append(sel)
        wt = (wcost + 0.01) / (np.abs(w) + 1e-3)
    cur = min(cands, key=lambda s: (sum(wcost[j] for j in s), len(s), s))
    x, res = _solve_exact(Afull[:, cur], rhs)
    keep = [cols[j] for j, v in zip(cur, x) if abs(v) > 1e-12 or cols[j] == 0]
    x, res = _solve_exact(mat(keep), rhs)
    if res > 1e-12:
        raise ValueError("diagonal Walsh fit lost exactness")
    return {m: float(v) for m, v in zip(keep, x) if m != 0}


def _diag_emit(terms, theta):
    """exp(-i theta sum_S w_S Z_S) up to the global phase: rz on one wire, rzz on two, a CX ladder into the last wire
    around one rzz for more."""
    g = []
    for m in sorted(terms, key=lambda m: (bin(m).count("1"), m)):
        qs = [q for q in range(64) if m >> q & 1]
        ang = 2.0 * theta * terms[m]
        if len(qs) == 1:
            g.append(("rz", [qs[0]], ang))
            continue
        t = qs[-1]
        lad = [("cx", [q, t], None) for q in qs[:-2]]
        g += lad + [("rzz", [qs[-2], t], ang)] + lad[::-1]
    return g


# ------------------------------------------------------------------ pivot-frame plaquette synthesis (termresynth 002)
_CACHE = {}
TOL = 1e-11
MAX_MUX_BITS = 9
PI = float(np.pi)


def _bit(x, q):
    return (x >> q) & 1


# ------------------------------------------------------------------------------------------------ data
def _entries(ctx, name, restrict=None):
    adj, valid = {}, []
    for twoB in ((0, 2) if restrict is None else (restrict[0],)):
        cs = np.asarray(ctx.valid_codes(twoB), dtype=np.int64)
        keep = None if restrict is None else np.isin(cs, np.asarray(sorted(restrict[1]), dtype=np.int64))
        valid.append(cs if keep is None else cs[keep])
        M = ctx.term_matrix(name, twoB).tocoo()
        for i, j, v in zip(M.row, M.col, M.data):
            v = complex(v)
            if keep is not None and not (keep[i] and keep[j]):
                continue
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
def _analyse(ctx, name, restrict=None):
    key = (ctx.Lx, name, None if restrict is None else (restrict[0], tuple(sorted(restrict[1]))))
    if key in _CACHE:
        return _CACHE[key]
    nd = ctx.n_data
    anc = list(range(nd, ctx.n_wires))
    adj, valid = _entries(ctx, name, restrict)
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



# ------------------------------------------------------------------ build-time check of every synthesised option
_VER_THETAS = (0.37, -1.91)      # fixed check angles (never the case's)
_VER_TOL = 1e-9


def _sim_state(ir, idx, amp):
    """Sparse simulation of ir on the vector sum amp_i |idx_i> (ancillas 0); returns (idx, amp)."""
    idx = np.asarray(idx, np.int64).copy()
    amp = np.asarray(amp, complex).copy()
    for nm, qs, p in ir:
        if nm == "gphase":
            amp = amp * np.exp(1j * float(p))
            continue
        if len(qs) == 1:
            q = int(qs[0])
            bit = np.int64(1) << np.int64(q)
            M = _mat1(nm, p)
            hasb = (idx & bit) != 0
            if abs(M[0, 1]) == 0 and abs(M[1, 0]) == 0:
                amp = amp * np.where(hasb, M[1, 1], M[0, 0])
                continue
            base = np.unique(idx & ~bit)
            a0 = np.zeros(len(base), complex)
            a1 = np.zeros(len(base), complex)
            pos = np.searchsorted(base, idx & ~bit)
            a0[pos[~hasb]] = amp[~hasb]
            a1[pos[hasb]] = amp[hasb]
            idx = np.concatenate([base, base | bit])
            amp = np.concatenate([M[0, 0] * a0 + M[0, 1] * a1, M[1, 0] * a0 + M[1, 1] * a1])
        else:
            a_, b_ = int(qs[0]), int(qs[1])
            ba = (idx >> np.int64(a_)) & 1
            bb = (idx >> np.int64(b_)) & 1
            if nm == "cx":
                idx = idx ^ (ba << np.int64(b_))
            elif nm == "cz":
                amp = amp * np.where((ba & bb) == 1, -1.0, 1.0)
            elif nm == "cp":
                amp = amp * np.where((ba & bb) == 1, np.exp(1j * p), 1.0)
            elif nm == "rzz":
                amp = amp * np.exp(-0.5j * p * (1 - 2 * ba) * (1 - 2 * bb))
            else:
                raise ValueError(nm)
        keep = np.abs(amp) > 1e-15
        idx, amp = idx[keep], amp[keep]
    return idx, amp


def _verify(ctx, k, fn):
    """True iff the option fn(theta) maps a fixed pseudo-random vector on the reachable set before factor k to
    exp(-i theta H_gamma) of it (one global phase, ancillas back to 0, nothing outside) at both check angles."""
    from scipy.sparse.linalg import expm_multiply
    twoB = 0 if ctx.sector == "B0" else 2
    codes = np.asarray(ctx.valid_codes(twoB), np.int64)
    pos = {int(c): i for i, c in enumerate(codes)}
    ii = np.array([pos[int(c)] for c in ctx.reachable()[k]], np.int64)
    H = ctx.term_matrix(ctx.factors[k]["name"], twoB).tocsr()
    rng = np.random.default_rng(20261205 + k)
    for t in _VER_THETAS:
        v = np.zeros(len(codes), complex)
        v[ii] = rng.normal(size=len(ii)) + 1j * rng.normal(size=len(ii))
        v /= np.linalg.norm(v)
        w = expm_multiply(-1j * t * H, v)
        oi, oa = _sim_state(fn(t), codes[ii], v[ii])
        tgt = {int(c): a for c, a in zip(codes, w) if abs(a) > 1e-15}
        got = {}
        for c, a in zip(oi.tolist(), oa):
            got[c] = got.get(c, 0.0) + a
        ov = sum(np.conj(tgt.get(c, 0.0)) * a for c, a in got.items())
        if abs(ov) < 0.5:
            return False
        ph = ov / abs(ov)
        keys = set(got) | set(tgt)
        err = math.sqrt(sum(abs(got.get(c, 0.0) - ph * tgt.get(c, 0.0)) ** 2 for c in keys))
        if err > _VER_TOL:
            return False
    return True


# ------------------------------------------------------------------ support-constant reduction (state contract)
# Reference points of the structural support: fixed, case-independent angles (never the case's).  The support of the
# state before every gate at a generic point contains the support at every point (the amplitudes are trigonometric
# polynomials in the angles), so a two-qubit gate whose qubit is constant there acts as its one-qubit reduct on the
# state for every angle set.
_REF_POINTS = (0.6180339887, 1.4142135623)
_RED = {}
_TOL = 1e-12


def _ref_thetas(n, j):
    x = _REF_POINTS[j]
    return [math.fmod(x * (k + 1.7) * 1.3247179572, math.pi) + 0.05 for k in range(n)]


def _mat1(nm, p):
    c, s = math.cos, math.sin
    if nm == "x":
        return np.array([[0, 1], [1, 0]], complex)
    if nm == "h":
        return np.array([[1, 1], [1, -1]], complex) / math.sqrt(2)
    if nm == "s":
        return np.diag([1, 1j])
    if nm == "sdg":
        return np.diag([1, -1j])
    if nm == "p":
        return np.diag([1, np.exp(1j * p)])
    if nm == "rz":
        return np.diag([np.exp(-0.5j * p), np.exp(0.5j * p)])
    if nm == "ry":
        return np.array([[c(p / 2), -s(p / 2)], [s(p / 2), c(p / 2)]], complex)
    if nm == "rx":
        return np.array([[c(p / 2), -1j * s(p / 2)], [-1j * s(p / 2), c(p / 2)]], complex)
    if nm == "unitary":
        return np.asarray(p, complex)
    raise ValueError(nm)


def _sim_supports(ir):
    """Sparse simulation of ir on |0...0>; returns per gate the support (sorted int64) right before it."""
    idx = np.zeros(1, np.int64)
    amp = np.ones(1, complex)
    out = []
    for nm, qs, p in ir:
        out.append(idx)
        if nm == "gphase":
            continue
        if len(qs) == 1:
            q = int(qs[0])
            bit = np.int64(1) << np.int64(q)
            M = _mat1(nm, p)
            hasb = (idx & bit) != 0
            if abs(M[0, 1]) == 0 and abs(M[1, 0]) == 0:
                amp = amp * np.where(hasb, M[1, 1], M[0, 0])
                continue
            base = np.unique(idx & ~bit)
            a0 = np.zeros(len(base), complex)
            a1 = np.zeros(len(base), complex)
            pos = np.searchsorted(base, idx & ~bit)
            a0[pos[~hasb]] = amp[~hasb]
            a1[pos[hasb]] = amp[hasb]
            n0 = M[0, 0] * a0 + M[0, 1] * a1
            n1 = M[1, 0] * a0 + M[1, 1] * a1
            idx = np.concatenate([base, base | bit])
            amp = np.concatenate([n0, n1])
        else:
            a_, b_ = int(qs[0]), int(qs[1])
            ba = (idx >> np.int64(a_)) & 1
            bb = (idx >> np.int64(b_)) & 1
            if nm == "cx":
                idx = idx ^ (ba << np.int64(b_))
            elif nm == "cz":
                amp = amp * np.where((ba & bb) == 1, -1.0, 1.0)
            elif nm == "cp":
                amp = amp * np.where((ba & bb) == 1, np.exp(1j * p), 1.0)
            elif nm == "rzz":
                z = (1 - 2 * ba) * (1 - 2 * bb)
                amp = amp * np.exp(-0.5j * p * z)
            else:
                raise ValueError(nm)
        keep = np.abs(amp) > _TOL
        idx, amp = idx[keep], amp[keep]
        o = np.argsort(idx)
        idx, amp = idx[o], amp[o]
    return out


def _pairs(sup, a, b):
    ba = (sup >> np.int64(a)) & 1
    bb = (sup >> np.int64(b)) & 1
    return set(int(v) for v in np.unique(2 * ba + bb))


def _decide(ir_refs):
    """Per two-qubit gate index: None (keep) or the reduction ('ctrl', qubit, value) / ('diag', present pair values),
    from the union of the reference supports."""
    sups = [_sim_supports(r) for r in ir_refs]
    dec = {}
    for i, (nm, qs, p) in enumerate(ir_refs[0]):
        if len(qs) != 2:
            continue
        a, b = int(qs[0]), int(qs[1])
        vals = set()
        for S in sups:
            vals |= _pairs(S[i], a, b)
        va = {v >> 1 for v in vals}
        vb = {v & 1 for v in vals}
        if len(va) == 1:
            dec[i] = ("const", a, next(iter(va)), vals)
        elif len(vb) == 1 and nm != "cx":
            dec[i] = ("const", b, next(iter(vb)), vals)
        elif nm != "cx" and len(vals) <= 3:
            dec[i] = ("diag", None, None, vals)
    return dec


def _phase_form(nm):
    """Phase of a diagonal two-qubit gate on pair value v = 2 x_a + x_b as (k[v], c[v]): phase = k[v] * param + c[v]."""
    if nm == "cz":
        return [0, 0, 0, 0], [0.0, 0.0, 0.0, math.pi]
    if nm == "cp":
        return [0, 0, 0, 1], [0.0, 0.0, 0.0, 0.0]
    if nm == "rzz":
        return [-0.5, 0.5, 0.5, -0.5], [0.0, 0.0, 0.0, 0.0]
    raise ValueError(nm)


def _lin_coeffs(nm, vals):
    """(ka, ca), (kb, cb): one-qubit phases p(ka param + ca) on a and p(kb param + cb) on b that reproduce the gate's
    phase on the present pair values up to one constant (integer combinations of the gate's phases, so the result
    stays affine modulo the periods)."""
    k, c = _phase_form(nm)
    va = sorted({v >> 1 for v in vals})
    vb = sorted({v & 1 for v in vals})
    if len(va) == 1:
        x = va[0] << 1
        return (0, 0.0), ((k[x | 1] - k[x], c[x | 1] - c[x]) if len(vb) > 1 else (0, 0.0))
    if len(vb) == 1:
        y = vb[0]
        return (k[2 | y] - k[y], c[2 | y] - c[y]), (0, 0.0)
    miss = ({0, 1, 2, 3} - set(vals)).pop()
    # three present values: phase = c0 + ca x_a + cb x_b exactly; solve with the missing corner excluded
    if miss == 3:          # 00, 01, 10
        return (k[2] - k[0], c[2] - c[0]), (k[1] - k[0], c[1] - c[0])
    if miss == 0:          # 01, 10, 11
        return (k[3] - k[1], c[3] - c[1]), (k[3] - k[2], c[3] - c[2])
    if miss == 1:          # 00, 10, 11
        return (k[2] - k[0], c[2] - c[0]), (k[3] - k[2], c[3] - c[2])
    return (k[3] - k[1], c[3] - c[1]), (k[1] - k[0], c[1] - c[0])     # miss == 2: 00, 01, 11


def _reduce(ir, dec):
    out = []
    for i, (nm, qs, p) in enumerate(ir):
        d = dec.get(i)
        if d is None:
            out.append((nm, list(qs), p))
            continue
        a, b = int(qs[0]), int(qs[1])
        if nm == "cx":
            if d[2] == 1:
                out.append(("x", [b], None))
            continue
        par = 0.0 if p is None else float(p)
        for q, (kk, cc) in zip((a, b), _lin_coeffs(nm, d[3])):
            if kk != 0 or abs(math.remainder(cc, 2 * math.pi)) > 1e-15:
                out.append(("p", [q], kk * par + cc))
    return out


def _assemble(ctx, plan, thetas, a, signs):
    ir = _start(ctx, a, signs)
    for f, th, ch in zip(ctx.factors, thetas, plan):
        if ch is None:
            ir += [(g[0], list(g[1]), g[2]) for g in ctx.term_ir(f["name"], th)]
        elif ch[0] == "lin":
            ir += _at(ch[1], th)
        elif ch[0] == "diag":
            ir += _diag_emit(ch[1], th)
        else:
            ir += [(g[0], list(g[1]), g[2]) for g in _emit(ch[1], th)]
    return ir


def _sign_patterns(ctx):
    if ctx.sector == "B0":
        return [tuple(ctx.signs)]
    n = len(ctx.signs)
    return [tuple(1 - 2 * ((m >> k) & 1) for k in range(n)) for m in range(1 << n)]


def _skel(ir):
    return [(g[0], tuple(int(q) for q in g[1])) for g in ir]



# ====================================================================================================================
# Round 3: support-aware CNOT-phase region resynthesis (state contract)
# ====================================================================================================================
# A region is a set of CX / rzz / cz / cp / p / rz / x gates on at most _RG_MAXW wires that can be gathered into one
# block at its first gate (every gate in between that touches a region wire closes that wire, every later region
# gate avoids closed wires, a wire joins only if nothing touched it since the region start), so it acts as
# W (x) 1 there.  W maps x -> L x with the phase sum_m A_m [m.x]; the state before the block only carries the
# region values P (projection of the structural support), so any W' with W' = e^{i c} W on the columns P
# (kron_agree_of_support) can replace it: L' x = L x on P (final rows differ by a vector of the annihilator of the
# differences of P, constants fixed by X gates) and phase sum_s w_s [s.x] = sum_m A_m [m.x] - c on P.  The phase
# function is affine in the angles; its values at the reference and extra sample points span the space it lives in
# (checked: the samples are redundant), a sparse parity set S spans that space on P, and w = pinv(B_S) f is a fixed
# linear map of the case's own phase values, hence affine in the angles on one gate list.

_RG_MAXW = 7
_RG_ITERS = 6
_RG_RTOL = 1e-9
_RG_EXTRA = (0.3090169943, 0.7071067811, 1.7320508075, 2.2360679774, 0.5772156649, 1.2020569031)
_RG_CD = ("p", "rz", "x", "s", "sdg", "cx", "cz", "cp", "rzz")
_RG_MEMO = {}


def _rg_regions(ir):
    n = len(ir)
    used = [False] * n
    wires = [[int(q) for q in g[1]] for g in ir]
    regs = []
    for i0 in range(n):
        if used[i0] or ir[i0][0] not in _RG_CD:
            continue
        Q = list(wires[i0])
        active, closed, seen = set(Q), set(), set(Q)
        idx = [i0]
        for j in range(i0 + 1, n):
            g = ir[j]
            qs = wires[j]
            if g[0] == "gphase":
                continue
            if not any(q in active or q in closed for q in qs):
                seen.update(qs)
                continue
            blocked = used[j] or g[0] not in _RG_CD or any(q in closed for q in qs)
            new = [q for q in qs if q not in active]
            if not blocked and new and (len(active) + len(closed) + len(new) > _RG_MAXW or any(q in seen for q in new)):
                blocked = True
            if blocked:
                for q in qs:
                    if q in active:
                        active.discard(q)
                        closed.add(q)
                seen.update(qs)
                if not active:
                    break
                continue
            for q in new:
                active.add(q)
                Q.append(q)
            seen.update(qs)
            idx.append(j)
        for k in idx:
            used[k] = True
        regs.append((idx, Q))
    return regs


def _rg_terms(ir, idx, Q):
    """Phase polynomial {mask: {gate index | -1: coefficient}} (phase = sum_mask [mask.x] * sum_g coef_g param_g,
    -1 = constant 1) and the final affine rows [(mask, const)] of the region."""
    loc = {q: i for i, q in enumerate(Q)}
    par = [(1 << i, 0) for i in range(len(Q))]
    terms = {}

    def add(m, c, gi, coef):
        if m == 0:
            return
        d = terms.setdefault(m, {})
        d[gi] = d.get(gi, 0.0) + (-coef if c else coef)

    for k in idx:
        nm, qs, _ = ir[k]
        qs = [loc[int(q)] for q in qs]
        if nm == "cx":
            a, b = qs
            par[b] = (par[b][0] ^ par[a][0], par[b][1] ^ par[a][1])
        elif nm == "x":
            par[qs[0]] = (par[qs[0]][0], par[qs[0]][1] ^ 1)
        elif nm in ("p", "rz"):
            add(*par[qs[0]], k, 1.0)
        elif nm == "s":
            add(*par[qs[0]], -1, PI / 2)
        elif nm == "sdg":
            add(*par[qs[0]], -1, -PI / 2)
        elif nm == "rzz":
            a, b = qs
            add(par[a][0] ^ par[b][0], par[a][1] ^ par[b][1], k, 1.0)
        elif nm in ("cz", "cp"):
            a, b = qs
            gi, c = (-1, PI) if nm == "cz" else (k, 1.0)
            add(*par[a], gi, c / 2)
            add(*par[b], gi, c / 2)
            add(par[a][0] ^ par[b][0], par[a][1] ^ par[b][1], gi, -c / 2)
        else:
            raise ValueError(nm)
    return terms, par


def _rg_cols(P, masks):
    P = np.asarray(P, np.int64)
    out = np.empty((len(P), len(masks)))
    for j, m in enumerate(masks):
        v = P & np.int64(m)
        par = np.zeros(len(P), np.int64)
        while np.any(v):
            par ^= v & 1
            v >>= 1
        out[:, j] = par
    return out


def _rg_fvals(ir, terms, masks, Pc):
    if not masks:
        return np.zeros(Pc.shape[0])
    A = np.array([sum(cf * (1.0 if gi < 0 else float(ir[gi][2])) for gi, cf in terms[mk].items()) for mk in masks])
    return Pc @ A


def _rg_span_ok(B, F):
    if F.shape[1] == 0:
        return True
    x = np.linalg.lstsq(B, F, rcond=None)[0]
    return float(np.abs(B @ x - F).max()) <= _RG_RTOL


def _rg_target(samples, terms, masks, P):
    """Orthonormal basis of span{1, phase functions of the samples on P}; None when the samples are not redundant
    (the span of the affine family might not be captured)."""
    Pc = _rg_cols(P, masks)
    F = np.stack([_rg_fvals(s, terms, masks, Pc) for s in samples], 1)
    K = F.shape[1]
    if K > 1 and int(np.linalg.matrix_rank(F - F[:, :1], tol=1e-9)) >= K - 2:
        return None
    U, sv, _ = np.linalg.svd(np.hstack([np.ones((len(P), 1)), F]), full_matrices=False)
    return U[:, :int(np.sum(sv > 1e-9 * max(sv[0], 1.0)))]


def _rg_diff_basis(P):
    basis = []
    for x in P[1:]:
        v = x ^ P[0]
        for b in basis:
            v = min(v, v ^ b)
        if v:
            basis.append(v)
    return basis


def _rg_final_ok(final, target, P, db):
    """Final rows agree with the target rows on P: (final_i xor target_i) . d = 0 for every difference d; returns the
    constant flips or None."""
    flips = []
    for f, t in zip(final, target):
        e = f ^ t
        if any(bin(e & d).count("1") & 1 for d in db):
            return None
        flips.append(bin(e & P[0]).count("1") & 1)
    return flips


def _rg_indep(P, cands):
    one = np.ones((len(P), 1))
    sel, cur, r, seen = [], one, 1, set()
    for m, pl in cands:
        if m == 0 or m in seen:
            continue
        nc = np.hstack([cur, _rg_cols(P, [m])])
        rk = np.linalg.matrix_rank(nc, tol=1e-9)
        if rk > r:
            sel.append((m, pl))
            seen.add(m)
            cur, r = nc, rk
    return sel, cur


def _rg_from_net(n, net, P, Tsp, target, db):
    """A region's own network (('cx', a, b) | ('zz', a, b)) with phases re-placed on the parities it passes through."""
    st = [1 << i for i in range(n)]
    cands = [(st[q], ("w", q, 0)) for q in range(n)]
    for k, op in enumerate(net):
        a, b = op[1], op[2]
        if op[0] == "cx":
            st[b] ^= st[a]
            cands.append((st[b], ("w", b, k + 1)))
        else:
            cands.append((st[a] ^ st[b], ("z", k)))
    fl = _rg_final_ok(st, target, P, db)
    if fl is None:
        return None
    cands.sort(key=lambda c: c[1][0] == "z")
    sel, B = _rg_indep(P, cands)
    if not _rg_span_ok(B, Tsp):
        return None
    used_z = {pl[1]: m for m, pl in sel if pl[0] == "z"}
    pw = {}
    for m, pl in sel:
        if pl[0] == "w":
            pw.setdefault(pl[2], []).append(("p", pl[1], m))
    ops = []
    for k in range(len(net) + 1):
        ops += pw.get(k, [])
        if k < len(net):
            op = net[k]
            if op[0] == "cx":
                ops.append(("cx", op[1], op[2]))
            elif k in used_z:
                ops.append(("rzz", op[1], op[2], used_z[k]))
    return ops, sum(1 for o in ops if o[0] != "p"), fl, [m for m, _ in sel]


def _rg_prune(n, net, P, Tsp, target, db):
    """Greedy deletion of single gates (equal cost allowed) and pairs (strict gain) from the region's own network."""
    best = _rg_from_net(n, net, P, Tsp, target, db)
    if best is None:
        return None
    cur = list(net)
    changed = True
    while changed:
        changed = False
        L = len(cur)
        for k in range(L):
            t = cur[:k] + cur[k + 1:]
            r = _rg_from_net(n, t, P, Tsp, target, db)
            if r is not None and r[1] <= best[1]:
                cur, best, changed = t, r, True
                break
        if changed:
            continue
        for k1 in range(L):
            for k2 in range(k1 + 1, L):
                t = cur[:k1] + cur[k1 + 1:k2] + cur[k2 + 1:]
                r = _rg_from_net(n, t, P, Tsp, target, db)
                if r is not None and r[1] < best[1]:
                    cur, best, changed = t, r, True
                    break
            if changed:
                break
    return best


def _rg_elim(P, n, Tsp, cost, seed=0):
    """Backward elimination over the parities of n wires (one representative per column class on P, the cheapest):
    a small set S with span{1, [s.x] on P} containing Tsp."""
    pool = list(range(1, 1 << n))
    C = _rg_cols(P, pool)
    rep = {}
    for j, m in enumerate(pool):
        col = C[:, j]
        if np.all(col == col[0]):
            continue
        key = col.tobytes() if col[0] == 0 else (1.0 - col).tobytes()
        if key not in rep or cost(m) < cost(pool[rep[key]]):
            rep[key] = j
    keep = sorted(rep.values())
    one = np.ones((len(P), 1))
    if not _rg_span_ok(np.hstack([one, C[:, keep]]), Tsp):
        return None
    rng = np.random.default_rng(seed)
    pri = {j: (-cost(pool[j]), rng.random()) for j in keep}
    for j in sorted(keep, key=lambda j: pri[j]):
        t = [i for i in keep if i != j]
        if _rg_span_ok(np.hstack([one, C[:, t]]), Tsp):
            keep = t
    return [pool[j] for j in keep]


def _rg_rows_mat(rows, n):
    return np.array([[(r >> j) & 1 for j in range(n)] for r in rows], np.uint8)


def _rg_gauss(A):
    n = A.shape[0]
    M = A.copy()
    ops = []
    for c in range(n):
        if not M[c, c]:
            r = next((r for r in range(c + 1, n) if M[r, c]), None)
            if r is None:
                return None
            M[c] ^= M[r]
            ops.append((r, c))
        for r in range(n):
            if r != c and M[r, c]:
                M[r] ^= M[c]
                ops.append((c, r))
    return list(reversed(ops))


def _rg_inv(A):
    n = A.shape[0]
    M = np.hstack([A.copy(), np.eye(n, dtype=np.uint8)])
    for c in range(n):
        r = next((r for r in range(c, n) if M[r, c]), None)
        if r is None:
            return None
        if r != c:
            M[[c, r]] = M[[r, c]]
        for r in range(n):
            if r != c and M[r, c]:
                M[r] ^= M[c]
    return M[:, n:]


def _rg_lin(state, target, n, depth=3):
    """CX list (c, t) taking wire rows `state` to `target`: Gaussian elimination of G = T S^-1 or of G^T, or a
    meet-in-the-middle search up to 2 * depth gates."""
    if list(state) == list(target):
        return []
    G = (_rg_rows_mat(target, n).astype(np.int64) @ _rg_inv(_rg_rows_mat(state, n)).astype(np.int64)) % 2
    G = G.astype(np.uint8)
    cands = [c for c in (_rg_gauss(G),) if c is not None]
    g2 = _rg_gauss(G.T.copy())
    if g2 is not None:
        cands.append([(t, c) for c, t in reversed(g2)])
    best = min(cands, key=len)
    if len(best) <= 1:
        return best
    moves = [(c, t) for c in range(n) for t in range(n) if c != t]

    def step(rows, c, t):
        r = list(rows)
        r[t] ^= r[c]
        return tuple(r)
    start, goal = tuple(state), tuple(target)
    fw, fr = {start: []}, [start]
    for _ in range(depth):
        nf = []
        for s in fr:
            for c, t in moves:
                u = step(s, c, t)
                if u not in fw:
                    fw[u] = fw[s] + [(c, t)]
                    nf.append(u)
        fr = nf
    bw, fr = {goal: []}, [goal]
    for _ in range(depth):
        nf = []
        for s in fr:
            for c, t in moves:
                u = step(s, c, t)
                if u not in bw:
                    bw[u] = [(c, t)] + bw[s]
                    nf.append(u)
        fr = nf
    for s, path in bw.items():
        if s in fw and len(fw[s]) + len(path) < len(best):
            best = fw[s] + path
    return best


def _rg_gray(n, parities, order):
    """Gray-synth (Amy, Azimzadeh, Mosca, arXiv:1712.01859, Algorithm 1) with wire priority `order`."""
    state = [1 << i for i in range(n)]
    todo = set(parities)
    place = {}
    cx = []

    def check(q):
        if state[q] in todo:
            todo.discard(state[q])
            place[state[q]] = (q, len(cx))
    for q in range(n):
        check(q)
    stack = [[[p for p in parities if p in todo], list(order), None]]
    while stack:
        item = stack.pop()
        if not item[0]:
            continue
        qubit = item[2]
        if qubit is not None:
            cond = True
            while cond:
                cond = False
                for j in order:
                    if j != qubit and all((c >> j) & 1 for c in item[0]):
                        cond = True
                        cx.append((j, qubit))
                        state[qubit] ^= state[j]
                        check(qubit)
                        for it in [item] + stack:
                            it[0] = [c ^ (((c >> qubit) & 1) << j) for c in it[0]]
                        break
        cols, ilist = item[0], item[1]
        if not ilist:
            continue
        bj = max(ilist, key=lambda j: (max(sum((c >> j) & 1 for c in cols), len(cols) - sum((c >> j) & 1 for c in cols)),
                                       -ilist.index(j)))
        rest = [j for j in ilist if j != bj]
        stack.append([[c for c in cols if (c >> bj) & 1], rest, bj if qubit is None else qubit])
        stack.append([[c for c in cols if not (c >> bj) & 1], rest, qubit])
    if todo:
        return None
    return cx, place, state


def _rg_gs(n, S, P, target, db, tries=12, seed=0):
    rng = np.random.default_rng(seed)
    orders = [list(range(n)), list(range(n))[::-1]] + [[int(v) for v in rng.permutation(n)] for _ in range(tries)]
    best = None
    for od in orders:
        r = _rg_gray(n, S, od)
        if r is None:
            continue
        cx, place, state = r
        fin = _rg_lin(state, target, n)
        if best is not None and len(cx) + len(fin) >= best[1]:
            continue
        byk = {}
        for s, (q, k) in place.items():
            byk.setdefault(k, []).append(("p", q, s))
        ops = []
        for k in range(len(cx) + 1):
            ops += byk.get(k, [])
            if k < len(cx):
                ops.append(("cx", cx[k][0], cx[k][1]))
        st = list(state)
        for a, b in fin:
            st[b] ^= st[a]
        ops += [("cx", a, b) for a, b in fin]
        fl = _rg_final_ok(st, target, P, db)
        if fl is None:
            continue
        best = (ops, len(cx) + len(fin), fl, list(S))
    return best


def _rg_tsp(terms, restarts=24, seed=0):
    """Closed walk from the empty set through the term sets (one CX q -> t per step), 2-opt / or-opt, then a term
    whose detour costs >= 2 becomes one rzz(q, t) at a kept neighbour at distance 1 (a node that anchors such a
    term is never removed itself).  Ops: ('cx', q), ('rz', S), ('rzz', q, S)."""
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
                if x in rz_at:
                    continue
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


def _rg_walk(n, S, t, P, target, db):
    """Parities containing wire t as a closed CX walk into t (rz-type phase on t at each visited set); parities
    without t must be single wires (a p gate there)."""
    other = [s for s in S if not (s >> t) & 1]
    if any(bin(s).count("1") != 1 for s in other):
        return None
    terms = [frozenset(q for q in range(n) if ((s ^ (1 << t)) >> q) & 1) for s in S if (s >> t) & 1]
    ops = [("p", s.bit_length() - 1, s) for s in other]
    if terms:
        for o in _rg_tsp(terms):
            if o[0] == "cx":
                ops.append(("cx", o[1], t))
            elif o[0] == "rz":
                ops.append(("p", t, (1 << t) | sum(1 << q for q in o[1])))
            else:
                ops.append(("rzz", o[1], t, (1 << t) | sum(1 << q for q in o[2])))
    st = [1 << i for i in range(n)]
    for o in ops:
        if o[0] == "cx":
            st[o[2]] ^= st[o[1]]
    for a, b in _rg_lin(st, target, n):
        ops.append(("cx", a, b))
        st[b] ^= st[a]
    fl = _rg_final_ok(st, target, P, db)
    if fl is None:
        return None
    return ops, sum(1 for o in ops if o[0] != "p"), fl, list(S)


def _rg_ops_ok(n, ops, sel):
    """Every selected parity is placed exactly once, on a wire (pair) that holds it at that point."""
    st = [1 << i for i in range(n)]
    placed = set()
    for o in ops:
        if o[0] == "cx":
            st[o[2]] ^= st[o[1]]
            continue
        m = o[2] if o[0] == "p" else o[3]
        have = st[o[1]] if o[0] == "p" else st[o[1]] ^ st[o[2]]
        if have != m or m in placed:
            return False
        placed.add(m)
    return placed == set(sel)


def _rg_best(n, net, P, Tsp, terms, target):
    db = _rg_diff_basis(P)
    cands = []
    r = _rg_prune(n, net, P, Tsp, target, db)
    if r is not None:
        cands.append(r)
    costs = [lambda m: bin(m).count("1"), lambda m: (0 if m in terms else 10) + bin(m).count("1")]
    for t in range(n):
        costs.append(lambda m, t=t: (0 if bin(m).count("1") == 1 else
                                     (1 + bin(m ^ (1 << t)).count("1") if (m >> t) & 1 else 50)))
    seen = set()
    for cf in costs:
        S = _rg_elim(P, n, Tsp, cf)
        if S is None or tuple(S) in seen:
            continue
        seen.add(tuple(S))
        r = _rg_gs(n, S, P, target, db)
        if r is not None:
            cands.append(r)
        for t in range(n):
            r = _rg_walk(n, S, t, P, target, db)
            if r is not None:
                cands.append(r)
    cands = [c for c in cands if _rg_ops_ok(n, c[0], c[3])]
    if not cands:
        return None
    return min(cands, key=lambda c: (c[1], len(c[0])))


def _rg_present(sup, Q):
    v = np.zeros(len(sup), np.int64)
    for bi, q in enumerate(Q):
        v |= ((sup >> np.int64(q)) & 1) << bi
    return np.unique(v)


def _rg_plans(cur, nref):
    """{region start: plan} for circuits `cur` of one gate list (the first nref are the support references)."""
    sups = [_sim_supports(r) for r in cur[:nref]]
    ir = cur[0]
    plans = {}
    for idx, Q in _rg_regions(ir):
        old = sum(1 for k in idx if ir[k][0] in TWO_Q)
        if old < 2:
            continue
        terms, par = _rg_terms(ir, idx, Q)
        masks = sorted(terms)
        P = np.unique(np.concatenate([_rg_present(S[idx[0]], Q) for S in sups]))
        Tsp = _rg_target(cur, terms, masks, P)
        if Tsp is None:
            continue
        n = len(Q)
        loc = {q: i for i, q in enumerate(Q)}
        net = []
        for k in idx:
            nm = ir[k][0]
            if nm in TWO_Q:
                net.append(("cx" if nm == "cx" else "zz", loc[int(ir[k][1][0])], loc[int(ir[k][1][1])]))
        target = [pm for pm, _ in par]
        Pl = [int(x) for x in P]
        mk = (n, tuple(Pl), tuple(net), tuple(target), tuple(sorted(terms)), np.round(Tsp @ Tsp.T, 9).tobytes())
        if mk not in _RG_MEMO:
            _RG_MEMO[mk] = _rg_best(n, net, Pl, Tsp, terms, target)
        best = _RG_MEMO[mk]
        if best is None or best[1] >= old:
            continue
        ops, cost, fl, sel = best
        B = np.hstack([np.ones((len(P), 1)), _rg_cols(P, sel)])
        Pc = _rg_cols(P, masks)
        W = np.linalg.pinv(B)
        # parities whose coefficient vanishes at every sample (hence at every angle set) get no gate
        Wf = np.stack([W @ _rg_fvals(s, terms, masks, Pc) for s in cur], 1)
        zero = {s for s, row in zip(sel, Wf[1:]) if np.abs(row).max() <= 1e-13}
        plans[idx[0]] = {"idx": idx, "Q": Q, "masks": masks, "terms": terms, "ops": ops, "sel": sel, "zero": zero,
                         "xs": [f ^ c for f, c in zip(fl, (pc for _, pc in par))], "W": W, "B": B, "Pc": Pc}
    return plans


def _rg_apply(ir, plans):
    out = []
    skip = set()
    for p in plans.values():
        skip |= set(p["idx"])
    for i, g in enumerate(ir):
        p = plans.get(i)
        if p is None:
            if i not in skip:
                out.append((g[0], list(g[1]), g[2]))
            continue
        f = _rg_fvals(ir, p["terms"], p["masks"], p["Pc"])
        w = p["W"] @ f
        if float(np.abs(p["B"] @ w - f).max(initial=0.0)) > 1e-8:
            raise ValueError("region phase function left its fitted span")
        coef = dict(zip(p["sel"], w[1:]))
        Q = p["Q"]
        for o in p["ops"]:
            if o[0] == "cx":
                out.append(("cx", [Q[o[1]], Q[o[2]]], None))
            elif o[0] == "p":
                if o[2] not in p["zero"]:
                    out.append(("p", [Q[o[1]]], float(coef[o[2]])))
                elif abs(coef[o[2]]) > 1e-9:
                    raise ValueError("a dropped parity carries a phase at this angle set")
            elif o[3] in p["zero"]:
                raise ValueError("a kept rzz carries a vanishing parity")
            else:
                out.append(("rzz", [Q[o[1]], Q[o[2]]], float(coef[o[3]])))
        for qi, xb in enumerate(p["xs"]):
            if xb:
                out.append(("x", [Q[qi]], None))
    return out


def _pp2(ctx, g):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(g))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g


def _state_err(a, b):
    """Distance of the states a|0> and b|0> after one global phase (sparse simulation)."""
    i1, a1 = _sim_state(a, np.zeros(1, np.int64), np.ones(1, complex))
    i2, a2 = _sim_state(b, np.zeros(1, np.int64), np.ones(1, complex))
    d1 = {}
    for k, v in zip(i1.tolist(), a1):
        d1[k] = d1.get(k, 0.0) + v
    d2 = {}
    for k, v in zip(i2.tolist(), a2):
        d2[k] = d2.get(k, 0.0) + v
    ks = set(d1) | set(d2)
    ov = sum(np.conj(d1.get(k, 0.0)) * d2.get(k, 0.0) for k in ks)
    if abs(ov) < 0.5:
        return 1.0
    ph = ov / abs(ov)
    return math.sqrt(sum(abs(d2.get(k, 0.0) - ph * d1.get(k, 0.0)) ** 2 for k in ks))


def _rg_extra(ctx, plan):
    sps = _sign_patterns(ctx)
    out = []
    for j, x in enumerate(_RG_EXTRA):
        th = [math.fmod(x * (k + 2.3) * 1.1892071150, math.pi) + 0.07 for k in range(len(ctx.factors))]
        out.append(_assemble(ctx, plan, th, x * 0.61 + 0.2, sps[j % len(sps)]))
    return out


def _rg_stages(ctx, plan, refs, dec):
    """Region passes to a fixed point on the reference and extra sample circuits; every stage is kept only if the
    final states at all samples equal the unoptimised ones (one global phase each, 1e-9) and the key drops."""
    nref = len(refs)
    raw = refs + _rg_extra(ctx, plan)
    cur = [_finish(ctx, r, dec) for r in raw]
    if any(_skel(r) != _skel(cur[0]) for r in cur):
        raise ValueError("finished sample gate lists differ")
    nsp = len(_sign_patterns(ctx))
    k0 = max(_key(r) for r in cur[:nsp])
    stages = []
    for _ in range(_RG_ITERS):
        plans = _rg_plans(cur, nref)
        if not plans:
            break
        nxt = [_pp2(ctx, _rg_apply(r, plans)) for r in cur]
        if any(_skel(r) != _skel(nxt[0]) for r in nxt):
            break
        d2 = _decide(nxt[:nref])
        nxt = [_pp2(ctx, _reduce(r, d2)) for r in nxt]
        if any(_skel(r) != _skel(nxt[0]) for r in nxt):
            break
        k1 = max(_key(r) for r in nxt[:nsp])
        if not k1 < k0 or max(_state_err(a, b) for a, b in zip(raw, nxt)) > 1e-9:
            break
        stages.append((plans, d2, _skel(cur[0]), _skel(nxt[0])))
        cur, k0 = nxt, k1
    return stages


def build(ctx):
    if not ctx.factors:
        return _start(ctx, ctx.a, ctx.signs)
    plan = _plan(ctx)
    ir = _assemble(ctx, plan, [f["theta"] for f in ctx.factors], ctx.a, ctx.signs)
    key = (ctx.Lx, ctx.sector, tuple(f["name"] for f in ctx.factors))
    if key not in _RED:
        refs, sk = _ref_circuits(ctx, plan)
        dec = _decide(refs)
        _RED[key] = (sk, dec, _rg_stages(ctx, plan, refs, dec))
    sk, dec, stages = _RED[key]
    if _skel(ir) != sk:
        raise ValueError("case gate list differs from the reference skeleton")
    ir = _finish(ctx, ir, dec)
    for plans, d2, sk0, skn in stages:
        if _skel(ir) != sk0:
            raise ValueError("case gate list differs from the sample skeleton before a region stage")
        ir = _pp2(ctx, _reduce(_pp2(ctx, _rg_apply(ir, plans)), d2))
        if _skel(ir) != skn:
            raise ValueError("case gate list differs from the sample skeleton after a region stage")
    return ir
