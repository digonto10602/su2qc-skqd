"""Round 1, family startreach: one-hot B=1 start, layer 1 synthesised on the reachable set, support-constant reduction.

SUMMARY: B=1 start as a one-hot (W-type) preparation with one rzz-form controlled-ry per extra branch (3 two-qubit gates at 2x3, 5 at 2x4, against 4 and 7); every layer-1 hop (c2x4 rpkg_lin) and plaquette (cfg_t_lin) synthesised only on the blocks of its term graph touched by the sign-independent reachable set (where cheaper than the H3 term at the fixed reference angle 0.37), diagonal group as in H3; then every two-qubit gate with a qubit constant on the state's support (or a diagonal gate seeing at most 3 of its 4 pair values), read from sparse simulations at two fixed generic reference angle sets and all sign patterns, is replaced by its one-qubit reduct; then the pp2 finishing pass.
WHY: the one-hot start equals cos(a) u1 + sin(a) u on every sign pattern (cry_as_rzz, cx_xorLinear), each restricted term equals exp(-i theta H_gamma) on every string of the blocks its reachable set touches so by induction the state stays exact (agree_on_reachable_n, circuit_exact_on_reachable), each reduced gate agrees with the original on every column of the support (kron_agree_of_support, up to one global phase for the diagonal case) and the support at a generic reference point contains the support at every angle set (amplitudes are trigonometric polynomials in the angles), and pp2 only rewrites operator identities.
DISCOVERY: the dupflux B=1 start is one-hot on 3 qubits (2x3: q2, q13, q16) or 4 (2x4: q2, q13, q17, q27); ry(2a) on the sin-pivot q13, one rzz-form controlled-ry per pair and the parity fan-out q_c2 = 1 xor q_c1 xor q13 prepare it with 3 / 5 two-qubit gates (H3: 4 / 7).
DISCOVERY: no other c2x4 proposal label (milp variants, framed, bframed, jwc, cb*, cfg, cf2) beats rpkg_lin / cfg_t_lin on any layer-1 term under the reachable block contract at 2x3 (scratch/proposer/r01-startreach/p_labels_2x3.txt); hop6 and plaq1 (2x3) stay at H3.
DISCOVERY: after restriction only 15 two-qubit gates of 2x3 HPD B0 (12 of B1; plus 2 cp of the HD diagonal group seeing 3 pair values) reduce on the structural support, saving 13-21 per case at 2x3 and 14-21 at 2x4 after pp2; a second reduction round after pp2 finds nothing more at 2x3.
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

# Roles of the one-hot qubits of the B=1 start (H3 start circuit h_circuits.sparse_prep_ir, measured layout):
# pivot = the sin(a) string (q13), c1 / c2 = the cos(a) pair (c2 carries sign s1), s2 = second sin string (sign s2).
_ROLES = {3: {"pivot": 13, "c1": 2, "c2": 16, "s2": None},
          4: {"pivot": 13, "c1": 2, "c2": 27, "s2": 17}}

_PLAN = {}                      # (Lx, sector, factor names) -> per factor (label | None, contract, local reach)


def _n2q(ir):
    return sum(1 for g in ir if g[0] in TWO_Q)


def _local(P, nm, codes):
    sup = list(P.local(nm)[0])
    w = (1 << np.arange(len(sup))).astype(np.int64)
    bits = (np.asarray(codes, np.int64)[:, None] >> np.asarray(sup, np.int64)) & 1
    return sorted(set(int(v) for v in bits.dot(w)))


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
    key = (ctx.Lx, ctx.sector, tuple(f["name"] for f in ctx.factors))
    if key in _PLAN:
        return _PLAN[key]
    P = ctx.c2x4.P
    prop, reach = ctx.c2x4.proposals, ctx.c2x4.reach
    sets = ctx.reachable()
    out = []
    for k, f in enumerate(ctx.factors):
        nm = f["name"]
        if f["kind"] == "diag":
            out.append((None, None, None))
            continue
        loc = _local(P, nm, sets[k])
        con = reach.contract_states(P, nm, loc)
        lab = "rpkg_lin" if f["kind"] == "hop" else "cfg_t_lin"
        fn = prop.PROPOSALS[lab]["fn"]
        if _n2q(fn(P, nm, REF, con, loc)) < _n2q(ctx.term_ir(nm, REF)):
            out.append((lab, con, loc))
        else:
            out.append((None, None, None))
    _PLAN[key] = out
    return out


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
    P = ctx.c2x4.P
    prop = ctx.c2x4.proposals
    ir = _start(ctx, a, signs)
    for f, th, (lab, con, loc) in zip(ctx.factors, thetas, plan):
        nm = f["name"]
        if lab is None:
            ir += [(g[0], list(g[1]), g[2]) for g in ctx.term_ir(nm, th)]
        else:
            ir += [(g[0], list(g[1]), g[2]) for g in prop.PROPOSALS[lab]["fn"](P, nm, th, con, loc)]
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
