"""Round 1, family startreach (spin network): one-hot B=1 start, layer-1 hops/plaquettes synthesised on the reachable blocks, support-constant reduction.

SUMMARY: B=1 start as a one-hot preparation (ry(2a) on the sin pivot, one rzz-form controlled-ry per extra branch, parity fan-out; 3 two-qubit gates at 2x3, 5 at 2x4 against 4 and 7); every layer-1 hop and plaquette either as the continued H3 term or, where cheaper at the fixed reference angle 0.37, as the c2x4 block synthesis (reach.synth_on, LP linear-reversible stage) on the sector strings of the components that the reachable set touches only; diagonal group as in H3; then every two-qubit gate with a qubit constant on the structural support (sparse simulations at two fixed generic reference angle sets, every sign pattern) is replaced by its one-qubit reduct, then the pp2 finishing pass.
WHY: the one-hot start equals cos(a) u1 + sin(a) u on every sign pattern (cry_as_rzz, cx_xorLinear), each restricted term equals exp(-i theta H_gamma) on every codeword of the components its reachable set touches so by induction the state stays exact (agree_on_reachable_n, circuit_exact_on_reachable), each reduced gate agrees with the original on every column of the support (kron_agree_of_support, one global phase for the diagonal case), whose generic-point value contains the support at every angle set, and pp2 only rewrites operator identities.
DISCOVERY: the spin-network B=1 start is one-hot on 3 qubits at 2x3 (sin pivot q10, cos pair q7 / q11 with s1 on q11) and on 4 at 2x4 (sin pivot q13 and q14 with s2, cos pair q10 / q17 with s1); ry(2a) on the pivot, one rzz-form controlled-ry per pair and the parity fan-out prepare it with 3 / 5 two-qubit gates (H3: 4 / 7), the same construction as for duplicated flux.
DISCOVERY: the term graphs of every layer-1 term split into components of at most 9 strings (3 for hops), but the reachable set touches 600-10500 strings from hop7 on at 2x4 (plaq0 4216 / 4739 against 437 / 317 at 2x3); the block synthesis is tried only up to 500 touched strings (larger sets lose to H3 and cost minutes), and given only the touched strings and their submatrix (never the dense sector matrix).
DISCOVERY: the linsynth (LinRot) restricted synthesis is exactly affine in theta on a fixed gate list (fitted at 0.37 / 1.37, verified at -0.91 and 2.6 to 1e-12), so it is synthesised once per (lattice, sector, prefix, term) and every further build only evaluates the law; trial 2x3 builds 32 core-s, counts at both lattices 433 core-s.
"""
FAMILY = "startreach"
PARENT = None
KIND = "segment"
SEGMENTS = ["start", "start+layer:*"]
RULES = ["agree_on_reachable_n", "circuit_exact_on_reachable", "exp_step_maps", "exp_mulVec_supported",
         "kron_agree_of_support", "cry_as_rzz", "cx_xorLinear",
         "kron_disjoint_comm", "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target", "cx_involutive",
         "perm_eq_of_fun_eq"]

import math

import numpy as np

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
    """Per factor: None (continued H3 term) or (states, h) = the sector strings of the components of the term graph
    that the reachable set before the factor touches, and the term's submatrix on them."""
    key = (ctx.Lx, ctx.sector, tuple(f["name"] for f in ctx.factors))
    if key in _PLAN:
        return _PLAN[key]
    import scipy.sparse as sp
    from scipy.sparse import csgraph
    reach, lin = ctx.c2x4.reach, ctx.c2x4.linsynth
    twoB = 0 if ctx.sector == "B0" else 2
    codes = np.asarray(ctx.valid_codes(twoB), np.int64)
    pos = {int(c): i for i, c in enumerate(codes)}
    sets = ctx.reachable()
    out = []
    for k, f in enumerate(ctx.factors):
        nm = f["name"]
        if f["kind"] == "diag":
            out.append(None)
            continue
        H = ctx.term_matrix(nm, twoB).tocsr()
        A = (abs(H) > 1e-12).astype(np.int8).tocsr()
        A.setdiag(0)
        A.eliminate_zeros()
        _, lab = csgraph.connected_components(A, directed=False)
        touched = np.unique(lab[[pos[int(c)] for c in sets[k]]])
        idx = np.flatnonzero(np.isin(lab, touched))
        if len(idx) > _MAX_TOUCH:
            out.append(None)
            continue
        h = H[idx][:, idx].toarray()
        states = [int(c) for c in codes[idx]]

        def syn(t, states=states, h=h):
            with lin.use_linear("lp"):
                return [(g[0], [int(q) for q in g[1]], g[2]) for g in reach.synth_on(states, h, ctx.n_data, t)]
        base = syn(REF)
        out.append(_fit_law(syn, base) if _n2q(base) < _n2q(ctx.term_ir(nm, REF)) else None)
    _PLAN[key] = out
    return out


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
    for f, th, law in zip(ctx.factors, thetas, plan):
        if law is None:
            ir += [(g[0], list(g[1]), g[2]) for g in ctx.term_ir(f["name"], th)]
        else:
            ir += _at(law, th)
    return ir


def _sign_patterns(ctx):
    if ctx.sector == "B0":
        return [tuple(ctx.signs)]
    n = len(ctx.signs)
    return [tuple(1 - 2 * ((m >> k) & 1) for k in range(n)) for m in range(1 << n)]


def _skel(ir):
    return [(g[0], tuple(int(q) for q in g[1])) for g in ir]


def build(ctx):
    if not ctx.factors:
        return _start(ctx, ctx.a, ctx.signs)
    plan = _plan(ctx)
    ir = _assemble(ctx, plan, [f["theta"] for f in ctx.factors], ctx.a, ctx.signs)
    key = (ctx.Lx, ctx.sector, tuple(f["name"] for f in ctx.factors))
    if key not in _RED:
        refs = []
        for j in range(len(_REF_POINTS)):
            th = _ref_thetas(len(ctx.factors), j)
            for sg in _sign_patterns(ctx):
                refs.append(_assemble(ctx, plan, th, _REF_POINTS[j] * 0.77 + 0.1, sg))
        sk = _skel(refs[0])
        if any(_skel(r) != sk for r in refs):
            raise ValueError("reference gate lists differ in skeleton")
        _RED[key] = (sk, _decide(refs))
    sk, dec = _RED[key]
    if _skel(ir) != sk:
        raise ValueError("case gate list differs from the reference skeleton")
    ir = _reduce(ir, dec)
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g
