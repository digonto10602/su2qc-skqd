"""Round 3, family startreach: support-aware CNOT-block resynthesis and diagonal terms folded back onto parity wires.

SUMMARY: the round-2 startreach circuit (002: one-hot B=1 start, layer-1 terms synthesised on the reachable set, support-constant reduction, pp2) with two passes that use the structural support of the state (union over two reference points and every sign pattern): (1) every block of CX/X gates that can be gathered across commuting gates (forward or backward, up to 6 wires) is replaced by the shortest CNOT list (bidirectional BFS) that equals the block's GF(2) map only on the span of the support values of its wires before (forward) or after (backward) the block; (2) the diagonal group is held back and each of its parities exp(-i theta x Z_S) is tracked backward through CX, X and diagonal gates, switched to a parity equal to it up to a fixed sign on the support when a gate blocks it, and inserted where one wire (or a pair) carries it; terms with x = 0 or constant on the end support are dropped and one-wire terms equal on the end support (duplicated-flux copies) share one rz; then pp2 again.
WHY: a CNOT list that agrees with the block's linear map on the span of the support values maps every basis state that carries amplitude exactly as the block does (cx_xorLinear, perm_eq_of_fun_eq restricted to the support, kron_agree_of_support), and exp(-i phi Z_P) at the end equals exp(-+i phi Z_Q) inserted earlier because between the two points Z_P is conjugated exactly by CX and X (perm_conj_diagonal), commutes with diagonal gates and with gates off its wires (cx_comm_diagonal_of_indep, kron_disjoint_comm), and is replaced only by parities equal to it up to a fixed sign on the support at that point (a constant one is a global phase, diagonal_mulVec_single); with 002's per-factor argument (circuit_exact_on_reachable, agree_on_reachable_n) the state stays exact for every angle, sign pattern and start angle.
DISCOVERY: after 002's reduction and pp2 the CNOT frames of the restricted hops still hold removable CX: blocks gathered across commuting gates on 3-7 wires whose structural support spans fewer dimensions than the block has wires, resynthesised to the BFS optimum on that span, save 12 (2x3 B0 HD, 215 -> 203 before the diag) and 18 (2x3 B1 HD, 266 -> 248) two-qubit gates; 10 of the 14 B1 replacements need the backward gather (support after the block).
DISCOVERY: the diagonal group folds back poorly: in 2x3 B1 HD only 1 of 4 two-wire parities ((10,11), onto wire 8 inside hop5) and in 2x3 B0 HD none reach a single carrier wire before a hop's Y-basis walk blocks the backward track, even with parity switching on the support; but on the end support 7 pairs of one-wire terms are equal (duplicated-flux copies 0~6, 1~3, 4~10, 7~14, 8~11, 12~17, 15~18) and 3 terms have x = 0, so the diag's rz count falls from 20 to 11.
DISCOVERY: at every closed CX/ry walk input of the 2x3 B1 HD circuit all 2^m control labels occur on the structural support, so refitting the multiplexors with don't-care labels saves nothing; the slack left after round 2 is in the CNOT frames, not in the walks.
"""
FAMILY = "startreach"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["start", "start+layer:*"]
RULES = ["agree_on_reachable_n", "circuit_exact_on_reachable", "exp_step_maps", "exp_mulVec_supported",
         "kron_agree_of_support", "projOn_mulVec_of_support", "cry_as_rzz", "cx_xorLinear", "rzz_as_cx_rz_cx",
         "zz_on_parity_wire", "exp_sum_commuting", "diagonal_mulVec_single", "phase_invariance",
         "exp_conj_frame", "exp_xt_diag", "relphase_cancel", "ucr_comm_ctrl_phase", "perm_conj_diagonal",
         "ccz_phase", "walk_factors_comm", "exp_conj_cx_yt", "kron_disjoint_comm", "cx_comm_diagonal_of_indep",
         "cx_comm_cx", "cx_comm_flip_target", "cx_involutive", "perm_eq_of_fun_eq"]

import cmath
import itertools
import math

import numpy as np
import scipy.linalg as sla
import scipy.sparse as sp
import scipy.sparse.csgraph as csg
from scipy.optimize import Bounds, LinearConstraint, milp

REF = 0.37                      # fixed reference angle of the per-term choice (never the case's angle)
TWO_Q = ("cx", "cz", "cp", "rzz")
Q4 = np.pi / 4
TOL = 1e-12
MILP_M = 5
MILP_T = 20.0
U_TWOB = {"B0": 0, "B1": 2}
_ID2 = np.eye(2, dtype=complex)
# Roles of the one-hot qubits of the B=1 start (H3 start circuit h_circuits.sparse_prep_ir, measured layout):
# pivot = the sin(a) string (q13), c1 / c2 = the cos(a) pair (c2 carries sign s1), s2 = second sin string (sign s2).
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




# ------------------------------------------------------------------ plaquettes: termresynth-001 construction with the
# multiplexor table fixed only on the slots that the frame image of the reachable strings occupies (state contract)
def _eq(a, b):
    if a[0] != b[0] or list(a[1]) != list(b[1]):
        return False
    if a[2] is None or b[2] is None:
        return a[2] is None and b[2] is None
    return bool(np.allclose(np.asarray(a[2], complex), np.asarray(b[2], complex), atol=1e-12, rtol=0))


def _inv1(g):
    nm, qs, p = g
    if nm in ("cx", "x", "h", "cz"):
        return (nm, list(qs), None)
    if nm in ("ry", "rz", "rx", "p", "cp"):
        return (nm, list(qs), -float(p))
    if nm == "unitary":
        return (nm, list(qs), np.asarray(p, complex).conj().T)
    raise ValueError(f"cannot invert {nm}")


def _invert(gates):
    return [_inv1(g) for g in reversed(gates)]


def _rtof(c1, c2, t):
    """Margolus relative-phase Toffoli (3 CX), the gate list of c2x4 plaqfactor.rtof."""
    return [("ry", [t], Q4), ("cx", [c2, t], None), ("ry", [t], Q4), ("cx", [c1, t], None),
            ("ry", [t], -Q4), ("cx", [c2, t], None), ("ry", [t], -Q4)]


def _rc3x(c1, c2, c3, t):
    """Relative-phase 3-control Toffoli (6 CX; qiskit RC3X)."""
    T, Td = Q4, -Q4
    return [("h", [t], None), ("p", [t], T), ("cx", [c3, t], None), ("p", [t], Td), ("h", [t], None),
            ("cx", [c1, t], None), ("p", [t], T), ("cx", [c2, t], None), ("p", [t], Td),
            ("cx", [c1, t], None), ("p", [t], T), ("cx", [c2, t], None), ("p", [t], Td),
            ("h", [t], None), ("p", [t], T), ("cx", [c3, t], None), ("p", [t], Td), ("h", [t], None)]


def _or_into(ins, w):
    """w ^= OR(ins) up to a phase diagonal in the computational basis (2 or 3 inputs)."""
    neg = [("x", [a], None) for a in ins]
    core = _rtof(ins[0], ins[1], w) if len(ins) == 2 else _rc3x(ins[0], ins[1], ins[2], w)
    return neg + core + neg + [("x", [w], None)]


def _is_rtof(blk):
    if len(blk) != 7:
        return None
    t = blk[0][1][0]
    pat = [("ry", Q4), ("cx", None), ("ry", Q4), ("cx", None), ("ry", -Q4), ("cx", None), ("ry", -Q4)]
    for g, (nm, p) in zip(blk, pat):
        if g[0] != nm:
            return None
        if nm == "ry" and (list(g[1]) != [t] or abs(float(g[2]) - p) > 1e-14):
            return None
        if nm == "cx" and g[1][1] != t:
            return None
    c2, c1 = blk[1][1][0], blk[3][1][0]
    if blk[5][1][0] != c2:
        return None
    return c1, c2, t


def _key(ir):
    """(n_2q, two-qubit depth, n_1q), the evaluator's cost key."""
    level, d2, n1 = {}, 0, 0
    for nm, qs, _p in ir:
        if nm in TWO_Q:
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d2 = max(d2, lv)
        elif nm != "gphase":
            n1 += 1
    return (_n2q(ir), d2, n1)


def _bit(s, w):
    return (int(s) >> w) & 1


def _parse(base):
    """H3 plaquette = frame + core + inverse(frame); returns frame without its trailing flag blocks, the flags
    [(c1, c2, a)], the multiplexor target t and the core's control wires."""
    L = 0
    while L < len(base) // 2 and _eq(base[-L - 1], _inv1(base[L])):
        L += 1
    while L > 0 and base[L - 1][0] != "unitary":
        L -= 1
    if L < 1:
        raise ValueError("no frame/core split")
    t = base[L - 1][1][0]
    frame = [(nm, list(qs), p) for nm, qs, p in base[:L - 1]]
    core = base[L - 1:len(base) - L + 1]
    if any(g[0] in TWO_Q and not (g[0] == "cx" and g[1][1] == t) for g in core):
        raise ValueError("core has two-qubit gates off the target")
    ctrl = sorted({g[1][0] for g in core if g[0] == "cx"})
    flags = []
    while len(frame) >= 7:
        f = _is_rtof(frame[-7:])
        if f is None:
            break
        flags.insert(0, f)
        frame = frame[:-7]
    return frame, flags, t, ctrl


def _table(ctx, name, frame, t):
    """Phi on every pair of the frame image of all local codewords: {s0 (bit t = 0): Phi}, and that image."""
    P = ctx.c2x4.P
    sup = P.local(name)[0]
    tl = sup.index(t)
    H2, omega = ctx.c2x4.plaqfactor.frame_generator(P, name, frame, None)
    coo = H2.tocoo()
    if np.any((coo.row ^ coo.col) != (1 << tl)):
        raise ValueError("frame generator is not X_t (x) diagonal")
    F = {(int(r), int(c)): complex(v) for r, c, v in zip(coo.row, coo.col, coo.data)}
    phi = {}
    for s in omega:
        s0 = int(s) & ~(1 << tl)
        s1 = s0 | (1 << tl)
        v, w = F.get((s1, s0), 0.0), F.get((s0, s1), 0.0)
        if abs(v - np.conj(w)) > TOL or abs(np.imag(v)) > TOL:
            raise ValueError("frame generator is not real symmetric on a pair")
        phi[s0] = float(np.real(v))
    return phi, np.asarray(omega, np.int64)


def _need(ctx, name, frame, t, occ):
    """Slots (s0, bit t = 0) holding a string of the frame image of the reachable local strings `occ`."""
    P = ctx.c2x4.P
    sup = P.local(name)[0]
    tl = sup.index(t)
    _H, om = ctx.c2x4.plaqfactor.frame_generator(P, name, frame, list(occ))
    return {int(s) & ~(1 << tl) for s in om}
def _walsh(m):
    c = np.arange(1 << m)
    W = np.empty((1 << m, 1 << m))
    for i in c:
        for S in c:
            W[i, S] = -1.0 if bin(int(i) & int(S)).count("1") & 1 else 1.0
    return W


def _solve_on(A, b, cols):
    x, *_ = np.linalg.lstsq(A[:, cols], b, rcond=None)
    return x, (float(np.abs(A[:, cols] @ x - b).max()) if len(b) else 0.0)


def _walk_cost(order):
    path = [0] + list(order) + [0]
    return sum(bin(path[i] ^ path[i + 1]).count("1") for i in range(len(path) - 1))


def _mux_plan(ctx, m, fidx, fval):
    """theta-free Walsh coefficients a (a[0] free of CX) and mask order with a short walk."""
    sm = ctx.c2x4.sparsemux
    N = 1 << m
    W = _walsh(m)
    A, b = W[np.asarray(fidx, int)], np.asarray(fval, float)
    cands = []
    a, sup_ = sm.sparse_walsh(m, np.asarray(fidx, np.int64), b)
    cands.append(a)
    if m <= MILP_M:
        a2 = _milp_support(A, b, N)
        if a2 is not None:
            cands.append(a2)
    best = None
    for a in cands:
        masks = [S for S in range(1, N) if abs(a[S]) > 1e-15]
        order = sm.mask_walk(masks)
        key = (_walk_cost(order), len(masks))
        if best is None or key < best[0]:
            best = (key, a, order)
    if m <= 4:                                     # exhaustive: every exact support up to the best walk
        nz = list(range(1, N))
        for k in range(1, N):
            if k + 1 > best[0][0]:
                break
            for T in itertools.combinations(nz, k):
                cols = [0] + list(T)
                x, r = _solve_on(A, b, cols)
                if r > TOL:
                    continue
                masks = [S for S, v in zip(T, x[1:]) if abs(v) > 1e-15]
                order = sm.mask_walk(masks)
                key = (_walk_cost(order), len(masks))
                if key < best[0]:
                    a = np.zeros(N)
                    a[cols] = x
                    best = (key, a, order)
    key, a, order = best
    if float(np.abs(A @ a - b).max()) > TOL:
        raise ValueError("Walsh solution not exact")
    return a, order


def _milp_support(A, b, N):
    M = 8.0
    c = np.r_[np.zeros(N), 0.0, np.ones(N - 1)]
    I = np.eye(N)
    cons = [LinearConstraint(np.hstack([A, np.zeros((A.shape[0], N))]), b, b),
            LinearConstraint(np.hstack([I, -M * I]), -np.inf, 0.0),
            LinearConstraint(np.hstack([-I, -M * I]), -np.inf, 0.0)]
    r = milp(c, constraints=cons, integrality=np.r_[np.zeros(N), np.ones(N)],
             bounds=Bounds(np.r_[-M * np.ones(N), np.zeros(N)], np.r_[M * np.ones(N), np.ones(N)]),
             options={"time_limit": MILP_T})
    if r.x is None or r.status != 0:              # only a proven optimum (deterministic), never a time-limited one
        return None
    z = r.x[N:] > 0.5
    z[0] = True
    cols = [S for S in range(N) if z[S]]
    x, res = _solve_on(A, b, cols)
    if res > TOL:
        return None
    a = np.zeros(N)
    a[cols] = x
    return a


def _flip_gates(flips, t):
    """t ^= XOR of (NOT b) AND c over flips (relative-phase Toffolis; the phase is diagonal on b, c)."""
    g = []
    for b, c in flips:
        g += [("x", [b], None)] + _rtof(b, c, t) + [("x", [b], None)]
    return g


def _walk_gates(ctrl, t, a, order, theta, flips=()):
    """exp(-i theta s(c) Phi(c) X_t) = H_t F prod_S exp(-i theta a_S Z_S Z_t) F^-1 H_t, the Z_S Z_t factors by a CX
    walk; F flips t by the sign bit u (the H3 frame's CCZ sign corrections, moved here)."""
    fl = _flip_gates(flips, t)
    g = [("h", [t], None)] + fl
    if abs(a[0]) > 1e-15:
        g.append(("rz", [t], float(2.0 * theta * a[0])))
    cur = 0
    for S in order:
        for i in range(len(ctrl)):
            if ((S ^ cur) >> i) & 1:
                g.append(("cx", [ctrl[i], t], None))
        cur = S
        g.append(("rz", [t], float(2.0 * theta * a[S])))
    for i in range(len(ctrl)):
        if (cur >> i) & 1:
            g.append(("cx", [ctrl[i], t], None))
    g += _invert(fl) + [("h", [t], None)]
    return g


# ------------------------------------------------------------------ the plan of one plaquette (theta-free)
def _twins(ctx, sup, keep, n_need):
    """n_need pairs (a, b): wire b outside the plaquette equals wire a on every basis state, and a is not changed
    by the term; CX(a -> b) clears b."""
    codes = np.asarray(ctx.codes, np.int64)
    n = ctx.n_data
    bits = [(codes >> w) & 1 for w in range(n)]
    out, used = [], set()
    for b in range(n):
        if len(out) == n_need:
            break
        if b in sup or b in used:
            continue
        for a in range(n):
            if a == b or a in used or (a in sup and a not in keep):
                continue
            if np.array_equal(bits[a], bits[b]):
                out.append((a, b))
                used |= {a, b}
                break
    if len(out) < n_need:
        raise ValueError("not enough duplicated link copies")
    return out


def _drop_clear(frame, w, t):
    """The frame without the clear gates of wire w: the CX into w (control not t) and X on w after the last other
    gate that touches w (nothing after them reads w)."""
    drop = set()
    for j in range(len(frame) - 1, -1, -1):
        nm, qs, _p = frame[j]
        if w not in qs:
            continue
        if (nm == "cx" and qs[1] == w and qs[0] != t) or (nm == "x" and qs == [w]):
            drop.add(j)
            continue
        break
    return [g for j, g in enumerate(frame) if j not in drop]


def _u(s, flips, gp):
    return sum((1 - _bit(s, gp[b])) & _bit(s, gp[c]) for b, c in flips) & 1


def _strip_ccz(frame):
    """Remove the CCZ sign blocks x(b) CCZ(a, b, c) x(b) (c2x4 plaqfactor.ccz) from the frame; the generator element
    of a plaquette pair (a flipped) then changes by (-1)^((NOT b) AND c).  Returns (frame, [(b, c)])."""
    h = np.pi / 2
    out, flips, i = [], [], 0
    while i < len(frame):
        blk = frame[i:i + 7]
        if len(blk) == 7 and blk[0][0] == "x" and blk[6][0] == "x" and blk[0][1] == blk[6][1]:
            b = blk[0][1][0]
            ok = (blk[1][0] == "cp" and blk[1][1][0] == b and abs(blk[1][2] - h) < 1e-14 and
                  blk[2][0] == "cx" and blk[2][1][1] == b and
                  blk[3][0] == "cp" and blk[3][1] == blk[1][1] and abs(blk[3][2] + h) < 1e-14 and
                  blk[4][0] == "cx" and blk[4][1] == blk[2][1] and
                  blk[5][0] == "cp" and blk[5][1] == [blk[2][1][0], blk[1][1][1]] and abs(blk[5][2] - h) < 1e-14)
            if ok:
                flips.append((b, blk[1][1][1]))
                i += 7
                continue
        out.append(frame[i])
        i += 1
    return out, flips




def _tr_plan(ctx, name, occ):
    """termresynth-001 plan of one plaquette (theta-free), Walsh tables fixed on the slots of `occ` only."""
    P = ctx.c2x4.P
    pf = ctx.c2x4.plaqfactor
    frame, flags, t, ctrl0 = _parse(ctx.term_ir(name, REF))
    if not flags:
        raise ValueError("no flags")
    sup, states, h, _pos = P.local(name)
    gp = {q: i for i, q in enumerate(sup)}
    corners = pf.corners_of(P, int(name[4:]))
    flagw = [a for _, _, a in flags]
    xctrl = [w for w in ctrl0 if w not in flagw]
    fc = []
    for c1, c2, _a in flags:
        cs = [c for c in corners if c["third"] is not None and {c["third"], c["q"]} == {c1, c2}]
        if len(cs) != 1:
            raise ValueError("flag corner not found")
        fc.append(cs[0])
    _phi, om = _table(ctx, name, frame, t)
    for c in fc:
        w = c["plinks"][1]
        if np.all(((om >> gp[w]) & 1) == 0):
            frame = _drop_clear(frame, w, t)
    st = np.asarray(states, np.int64)
    flipped = 0
    for i, j in np.argwhere(np.abs(np.asarray(h)) > 1e-14):
        flipped |= int(st[i]) ^ int(st[j])
    keep = [q for q in sup if not (flipped >> gp[q]) & 1]
    _phi, om = _table(ctx, name, frame, t)
    clean0 = [q for q in sup if q != t and np.all(((om >> gp[q]) & 1) == 0)]
    alt = frame
    for w in clean0:
        if len(frame) - len(_drop_clear(frame, w, t)) >= 2:
            alt = _drop_clear(alt, w, t)
    options = []
    for fr in [frame] + ([alt] if len(alt) != len(frame) else []):
        options.append((fr, []))
        fs, flips = _strip_ccz(fr)
        if flips:
            pf_, _o = _table(ctx, name, fr, t)
            ps_, _o = _table(ctx, name, fs, t)
            if set(pf_) == set(ps_) and all(abs(pf_[s] - (-1) ** _u(s, flips, gp) * ps_[s]) <= TOL for s in pf_):
                options.append((fs, flips))
    best = None
    for fr, flips in options:
        need = None if occ is None else _need(ctx, name, fr, t, occ)
        for pl in _variants(ctx, name, fr, t, fc, xctrl, sup, gp, keep, flips, need):
            ir = _tr_emit(fr, t, flips, *pl[1:], REF)
            k = _key(ir)
            if best is None or k < best[0]:
                best = (k, (pl[0], fr, t, flips) + tuple(pl[1:]))
    return None if best is None else best[1]


def _variants(ctx, name, frame, t, fc, xctrl, sup, gp, keep, flips, need):
    phi, om = _table(ctx, name, frame, t)
    phi = {s: (-1) ** _u(s, flips, gp) * v for s, v in phi.items()}
    if need is not None:
        if not need <= set(phi):
            raise ValueError("reachable frame image outside the frame image of the codewords")
        phi = {s: v for s, v in phi.items() if s in need}
    for c in fc:
        x, th, q = ((om >> gp[c["plinks"][1]]) & 1, (om >> gp[c["third"]]) & 1, (om >> gp[c["q"]]) & 1)
        if np.any((x == 1) & (th == 0) & (q == 1)):
            raise ValueError("corner label (x, third, q) = (1, 0, 1) is occupied")
    clean_in = [q for q in sup if q != t and np.all(((om >> gp[q]) & 1) == 0)]

    def dark(s):
        return [((_bit(s, gp[c["third"]]) ^ _bit(s, gp[c["plinks"][1]])) & _bit(s, gp[c["q"]])) for c in fc]

    fold = [("cx", [c["plinks"][1], c["third"]], None) for c in fc]

    def dflags(W):
        g = list(fold)
        for c, w in zip(fc, W):
            g += _rtof(c["third"], c["q"], w)
        return g

    nf = len(fc)
    plans = []
    # variant N: no flag at all (the reachable table may already be a function of the x wires)
    slots, ok = {}, True
    for s, v in phi.items():
        sl = sum(_bit(s, gp[w]) << i for i, w in enumerate(xctrl))
        if sl in slots and abs(slots[sl] - v) > TOL:
            ok = False
            break
        slots[sl] = v
    if ok and slots:
        fidx = sorted(slots)
        a, order = _mux_plan(ctx, len(xctrl), fidx, [slots[i] for i in fidx])
        plans.append(("N", [], [], list(xctrl), a, order))
    if nf >= 2:
        tree = []
        level = list(range(nf))
        while len(level) > 1:
            k = 3 if len(level) in (3, 5) or len(level) >= 6 else 2
            tree.append(level[:k])
            level = level[k:] + [nf + len(tree) - 1]
        need_w = nf + len(tree)
        tw = _twins(ctx, sup, keep, max(0, need_w - len(clean_in)))
        pool = list(clean_in) + [b for _a, b in tw]
        wire = {i: pool[i] for i in range(need_w)}
        comp = dflags([wire[i] for i in range(nf)])
        for j, ins in enumerate(tree):
            comp += _or_into([wire[i] for i in ins], wire[nf + j])
        G = wire[need_w - 1]
        ctrl = list(xctrl) + [G]
        slots = {}
        for s, v in phi.items():
            sl = sum(_bit(s, gp[w]) << i for i, w in enumerate(xctrl)) | (int(any(dark(s))) << len(xctrl))
            if sl in slots and abs(slots[sl] - v) > TOL:
                raise ValueError("Phi is not a function of (x, G)")
            slots[sl] = v
        fidx = sorted(slots)
        a, order = _mux_plan(ctx, len(ctrl), fidx, [slots[i] for i in fidx])
        plans.append(("G", tw, comp, ctrl, a, order))
    tw = _twins(ctx, sup, keep, max(0, nf - len(clean_in)))
    pool = list(clean_in) + [b for _a, b in tw]
    W = pool[:nf]
    comp = dflags(W)
    ctrl = list(xctrl) + W
    slots = {}
    for s, v in phi.items():
        sl = sum(_bit(s, gp[w]) << i for i, w in enumerate(xctrl))
        sl |= sum(d << (len(xctrl) + i) for i, d in enumerate(dark(s)))
        if sl in slots and abs(slots[sl] - v) > TOL:
            raise ValueError("Phi is not a function of (x, d)")
        slots[sl] = v
    fidx = sorted(slots)
    a, order = _mux_plan(ctx, len(ctrl), fidx, [slots[i] for i in fidx])
    plans.append(("D", tw, comp, ctrl, a, order))
    return plans


def _tr_emit(frame, t, flips, tw, comp, ctrl, a, order, theta):
    pre = [("cx", [x, y], None) for x, y in tw]
    return (pre + frame + comp + _walk_gates(ctrl, t, a, order, theta, flips) + _invert(comp) + _invert(frame) +
            pre[::-1])


def _tr_ir(plan, theta):
    _v, frame, t, flips, tw, comp, ctrl, a, order = plan
    return _tr_emit(frame, t, flips, tw, comp, ctrl, a, order, float(theta))


def _real_gauge(states, h):
    """circuits_ir._real_gauge: a bit mask f with D = diag(i^{f.z}) making D^dag h D = i A, A real (or (0, -i h))."""
    idx = np.argwhere(np.abs(h) > 1e-12)
    ds = sorted({int(states[i]) ^ int(states[j]) for i, j in idx if i != j})
    if not ds:
        return 0, np.real(np.imag(h))
    if np.abs(np.real(h)).max() < 1e-11:
        return 0, np.real(np.imag(h))
    piv = []
    for d in ds:
        v, r = d, 1
        for (p, pv, pr) in piv:
            if (v >> p) & 1:
                v ^= pv
                r ^= pr
        if v == 0:
            if r:
                return 0, -1j * h
        else:
            piv.append((v.bit_length() - 1, v, r))
    f = 0
    for (p, pv, pr) in sorted(piv):
        if pr ^ (bin(pv & f & ~(1 << p)).count("1") % 2):
            f |= 1 << p
    for d in ds:
        if bin(f & d).count("1") % 2 != 1:
            raise ValueError("gauge solve failed")
    phi = np.array([bin(f & int(z)).count("1") % 2 for z in states])
    g = (1j) ** (phi[None, :] - phi[:, None])
    h2 = h * g
    if np.abs(np.real(h2)).max() > 1e-11:
        return 0, -1j * h
    return f, np.real(np.imag(h2))


def _gauge_gates(f, k):
    """circuits_ir._gauge_gates: D = diag(i^{f.z}) (local qubit indices) and its inverse."""
    bits = [q for q in range(k) if (f >> q) & 1]
    if not bits:
        return [], []
    t = bits[0]
    cn = [("cx", [q, t], None) for q in bits[1:]]
    return cn + [("p", [t], np.pi / 2)] + cn[::-1], cn + [("p", [t], -np.pi / 2)] + cn[::-1]


# ------------------------------------------------------------------ hops: block synthesis under the state contract
def _sc_hop(ctx, nm, theta, occ):
    """c2x4 restricted_term_gates under linsynth.use_linear, with the strings that must be acted on (`valid` of every
    multiplexed two-level step) tracked round by round from the reachable local strings: a two-level op whose two
    strings are both empty is dropped, every other string that is empty at that step is a don't-care."""
    ns = ctx.c2x4
    P, ls = ns.P, ns.linsynth
    sup, states, h, pos = P.local(nm)
    k = len(sup)
    A = np.abs(h) > 1e-12
    np.fill_diagonal(A, False)
    _n, lab = csg.connected_components(sp.csr_matrix(A), directed=False)
    occ = set(int(s) for s in occ)
    touched = sorted({int(lab[pos[s]]) for s in occ})
    nontriv = [c for c in touched if (lab == c).sum() > 1]
    if not nontriv:
        return []
    f, Aop = _real_gauge(states, h)
    if np.abs(np.imag(np.asarray(Aop))).max() > 1e-11:
        raise NotImplementedError("no real gauge")
    pre, post = _gauge_gates(f, k)
    blocks = []
    for c in nontriv:
        idx = np.where(lab == c)[0]
        rounds = ls.lin_block_rounds(np.real(Aop)[np.ix_(idx, idx)], theta)
        if rounds:
            blocks.append([[(int(states[idx[i]]), int(states[idx[j]]), V) for (i, j, V) in rd] for rd in rounds])
    cur = set(occ)
    out = []
    with ls.use_linear("lp"):
        for step in range(max((len(b) for b in blocks), default=0)):
            by_diff = {}
            for b in blocks:
                if step < len(b):
                    for (a, bb, V) in b[step]:
                        if a in cur or bb in cur:
                            by_diff.setdefault(a ^ bb, []).append((a, bb, V))
            for d in sorted(by_diff):
                out += ls.two_level(d, by_diff[d], np.array(sorted(cur), np.int64), k)
                for (a, bb, V) in by_diff[d]:
                    if isinstance(V, ls.LinRot):
                        spread = float(np.linalg.norm(V.pauli()[:2])) > 1e-12
                    else:
                        Vm = np.asarray(V, complex)
                        spread = abs(Vm[0, 1]) > 1e-12 or abs(Vm[1, 0]) > 1e-12
                    if spread:
                        cur |= {a, bb}
    out = post + out + pre
    return [(n, [sup[q] for q in qs], par) for n, qs, par in out]


# ------------------------------------------------------------------ diagonal group: phase polynomial on the reachable set
def _diag_plan(ctx, occ_codes):
    """theta-free plan of exp(-i theta H_diag) on the reachable codewords: H_diag(s) = c0 + sum_S x_S Z_S(s) on every
    reachable s, with S inside the wire blocks of the H3 diagonal circuit; the support of weight >= 2 parities is the
    exact minimum of sum (2|S| - 3) (MILP), the coefficients the exact least-squares solution on it."""
    twoB = U_TWOB[ctx.sector]
    codes = ctx.valid_codes(twoB)
    D = np.real(ctx.term_matrix("diag", twoB).diagonal())
    pos = {int(c): i for i, c in enumerate(codes)}
    occ = np.asarray(occ_codes, np.int64)
    y = np.array([D[pos[int(c)]] for c in occ])
    n = ctx.n_data
    par = list(range(n))

    def root(a):
        while par[a] != a:
            a = par[a]
        return a
    used = set()
    for g in ctx.term_ir("diag", REF):
        for q in g[1]:
            used.add(int(q))
        if len(g[1]) == 2:
            par[root(int(g[1][0]))] = root(int(g[1][1]))
    blocks = {}
    for q in sorted(used):
        blocks.setdefault(root(q), []).append(q)
    cols = set()
    for B in blocks.values():
        if len(B) > 6:
            return None
        for w in range(1, len(B) + 1):
            cols |= set(itertools.combinations(B, w))
    cols = [()] + sorted(cols, key=lambda c: (len(c), c))
    Z = 1 - 2 * ((occ[:, None] >> np.arange(n)) & 1)
    A = np.stack([np.prod(Z[:, list(c)], axis=1) if c else np.ones(len(occ)) for c in cols], 1).astype(float)
    _q, r, piv = sla.qr(A.T, pivoting=True, mode="economic")
    rk = int((np.abs(np.diag(r)) > 1e-9).sum())
    rows = np.sort(piv[:rk])
    A2, b2 = A[rows], y[rows]
    N = len(cols)
    w = np.array([len(c) for c in cols])
    cost = np.where(w <= 1, 0.0, 2.0 * w - 3.0)
    need = np.flatnonzero(cost > 0)
    nb = len(need)
    M = 50.0
    E = np.zeros((nb, N))
    E[np.arange(nb), need] = 1.0
    cons = [LinearConstraint(np.hstack([A2, np.zeros((rk, nb))]), b2, b2),
            LinearConstraint(np.hstack([E, -M * np.eye(nb)]), -np.inf, 0.0),
            LinearConstraint(np.hstack([-E, -M * np.eye(nb)]), -np.inf, 0.0)]
    res = milp(np.r_[np.zeros(N), cost[need]], constraints=cons, integrality=np.r_[np.zeros(N), np.ones(nb)],
               bounds=Bounds(np.r_[-M * np.ones(N), np.zeros(nb)], np.r_[M * np.ones(N), np.ones(nb)]))
    if res.x is None or res.status != 0:
        return None
    sel = [i for i in range(N) if w[i] <= 1] + [int(need[j]) for j in range(nb) if res.x[N + j] > 0.5]
    sel = sorted(set(sel), key=lambda i: (len(cols[i]), cols[i]))
    x, *_ = np.linalg.lstsq(A[:, sel], y, rcond=None)
    if float(np.abs(A[:, sel] @ x - y).max()) > 1e-11:
        return None
    return [(cols[i], float(v)) for i, v in zip(sel, x) if len(cols[i]) >= 1]


def _diag_ir(plan, theta):
    """exp(-i theta x_S Z_S) per parity: rz (one wire), rzz (two), CX ladder onto the last wire around an rzz (more)."""
    out = []
    for S, x in plan:
        ang = 2.0 * theta * x
        if len(S) == 1:
            out.append(("rz", [S[0]], ang))
        elif len(S) == 2:
            out.append(("rzz", [S[0], S[1]], ang))
        else:
            lad = [("cx", [q, S[-2]], None) for q in S[:-2]]
            out += lad + [("rzz", [S[-2], S[-1]], ang)] + lad[::-1]
    return out


# ------------------------------------------------------------------ edge-block merge across terms (termresynth-002)


def _g1(nm, p):
    if nm == "ry":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -s], [s, c]], complex)
    if nm == "unitary":
        return np.asarray(p, complex)
    raise ValueError(nm)


def _block_at(ir, i):
    """An edge block starting at i: unitary(q), 16 alternating {ry(q), cx(c, q)} with 3 distinct controls, unitary(q).
    Returns (end_exclusive, q, controls (sorted tuple), {label: 2x2}) with label bit k = value of controls[k]."""
    if i + 18 > len(ir) or ir[i][0] != "unitary":
        return None
    q = ir[i][1][0]
    if ir[i + 17][0] != "unitary" or ir[i + 17][1] != [q]:
        return None
    mid = ir[i + 1:i + 17]
    cs = set()
    for g in mid:
        if g[0] == "ry" and list(g[1]) == [q]:
            continue
        if g[0] == "cx" and g[1][1] == q and g[1][0] != q:
            cs.add(g[1][0])
            continue
        return None
    if len(cs) != 3 or sum(1 for g in mid if g[0] == "cx") != 8:
        return None
    ctl = tuple(sorted(cs))
    V = {}
    for L in range(8):
        val = {c: (L >> k) & 1 for k, c in enumerate(ctl)}
        M = _ID2.copy()
        for g in ir[i:i + 18]:
            if g[0] == "cx":
                if val[g[1][0]]:
                    M = np.array([[0, 1], [1, 0]], complex) @ M
            else:
                M = _g1(g[0], g[2]) @ M
        V[L] = M
    return i + 18, q, ctl, V


def _ucry(ctl, q, phis):
    """Gray-code uniformly controlled Ry on q: angle phis[L] on label L (bit k = controls[k]), 8 CX."""
    flips = [0, 1, 0, 2, 0, 1, 0, 2]
    S = np.zeros((8, 8))
    for L in range(8):
        par = 0
        for j in range(8):
            S[L, j] = -1.0 if par else 1.0
            par ^= (L >> flips[j]) & 1
    a = np.linalg.solve(S, np.asarray(phis, float))
    g = []
    for j in range(8):
        g.append(("ry", [q], float(a[j])))
        g.append(("cx", [ctl[flips[j]], q], None))
    return g


def _resynth(q, ctl, V):
    """Gate list for a multiplexed {label: V_L}; None if not a single-label SU(2) block (or identity)."""
    bad = [L for L in range(8) if not np.allclose(V[L], _ID2, atol=1e-12)]
    if not bad:
        return []
    if len(bad) != 1:
        return None
    Ls = bad[0]
    M = V[Ls]
    if abs(np.linalg.det(M) - 1.0) > 1e-12:
        return None
    w, Q = np.linalg.eig(M)
    lam1 = float(np.angle(w[0]))
    if abs(w[0] * w[1] - 1.0) > 1e-10:
        return None
    psi = -2.0 * lam1
    R = np.array([[1, 1], [1j, -1j]], complex) / np.sqrt(2)          # Ry(psi) = R diag(e^{-i psi/2}, e^{i psi/2}) R^dag
    Ry = _g1("ry", psi)
    if not np.allclose(R @ np.diag([np.exp(-0.5j * psi), np.exp(0.5j * psi)]) @ R.conj().T, Ry, atol=1e-12):
        raise ValueError("Ry eigenbasis convention")
    Qn, _r = np.linalg.qr(Q)                                       # orthonormal eigenvectors (distinct or degenerate)
    if not np.allclose(Qn @ np.diag(w) @ Qn.conj().T, M, atol=1e-10):
        return None
    W = Qn @ R.conj().T
    phis = [psi if L == Ls else 0.0 for L in range(8)]
    g = [("unitary", [q], W.conj().T)] + _ucry(ctl, q, phis) + [("unitary", [q], W)]
    # gate order: first acts first; the product is W Ry_L(psi) W^dag
    chk = _block_at(g, 0)
    if chk is None or any(not np.allclose(chk[3][L], V[L], atol=1e-10) for L in range(8)):
        raise ValueError("re-synthesised edge block mismatch")
    return g


def _pass_through(g, q, ctl, T):
    """Commute a block (q, controls ctl, label map T: current control bits -> original label) past gate g.
    Returns the new T, or None if g blocks the move.  T is (A, b): orig = A cur + b over GF(2), 3x3 / 3-vector."""
    nm, qs, _p = g
    S = set(ctl) | {q}
    if not (set(qs) & S):
        return T
    if q in qs:
        return None
    A, b = T
    if nm == "cx":
        c, t = qs
        if c in ctl and t in ctl:
            # past CX the current bits are cur' = C cur; orig = A C^-1 cur' + b, C = C^-1
            ic, it = ctl.index(c), ctl.index(t)
            A2 = A.copy()
            A2[:, ic] ^= A[:, it]
            return (A2, b)
        if c in ctl and t not in S:
            return T
        return None
    if nm == "x" and qs[0] in ctl:
        it = ctl.index(qs[0])
        return (A, b ^ A[:, it])
    if nm in ("rz", "p", "cz", "cp", "rzz") or (nm == "unitary" and _is_diag(_p)):
        return T
    return None


def _is_diag(p):
    m = np.asarray(p, complex)
    return abs(m[0, 1]) < 1e-14 and abs(m[1, 0]) < 1e-14


def _merge_blocks(ir):
    """termresynth-002 edge-block merge: an edge block (constant single-label 3-control Ry on an intertwiner wire) is
    carried forward across the gates it commutes with exactly and merged with the next block on the same wire and
    controls (label map tracked through CX inside the control set)."""
    ir = list(ir)
    changed = True
    nmerge = 0
    while changed:
        changed = False
        i = 0
        while i < len(ir):
            blk = _block_at(ir, i)
            if blk is None:
                i += 1
                continue
            end, q, ctl, VA = blk
            T = (np.eye(3, dtype=np.int64), np.zeros(3, np.int64))
            j = end
            hit = None
            while j < len(ir):
                bb = _block_at(ir, j)
                if bb is not None and bb[1] == q and bb[2] == ctl:
                    hit = bb
                    break
                T2 = _pass_through(ir[j], q, ctl, T)
                if T2 is None:
                    break
                T = T2
                j += 1
            if hit is None:
                i += 1
                continue
            endB, _q, _c, VB = hit
            A, b = T
            V = {}
            for L in range(8):
                cur = np.array([(L >> k) & 1 for k in range(3)], np.int64)
                o = (A @ cur + b) % 2
                Lo = int(sum(int(o[k]) << k for k in range(3)))
                V[L] = VB[L] @ VA[Lo]
            new = _resynth(q, ctl, V)
            if new is None or len(new) >= 36:
                i += 1
                continue
            ir = ir[:i] + list(ir[end:j]) + new + ir[endB:]
            nmerge += 1
            changed = True
            break
    return ir, nmerge


# ------------------------------------------------------------------ named gates only
def _zyz(M):
    """Constant 2x2 unitary M = e^{i g} rz(phi) ry(th) rz(lam): returns the named gates in circuit order (the global
    phase is dropped; it is one constant phase of the whole circuit)."""
    M = np.asarray(M, complex)
    d = np.linalg.det(M)
    V = M / np.sqrt(d)
    th = 2.0 * math.atan2(abs(V[1, 0]), abs(V[0, 0]))
    a = cmath.phase(V[1, 1]) if abs(V[1, 1]) > 1e-14 else 0.0
    b = cmath.phase(V[1, 0]) if abs(V[1, 0]) > 1e-14 else 0.0
    if abs(V[0, 0]) <= 1e-14:
        a = b
    phi, lam = a + b, a - b
    return [(nm, p) for nm, p in (("rz", lam), ("ry", th), ("rz", phi)) if abs(math.remainder(p, 4 * math.pi)) > 1e-13]


def _named(ir):
    out = []
    for nm, qs, p in ir:
        if nm == "unitary":
            M = np.asarray(p, complex)
            seq = _zyz(M)
            R = np.eye(2, dtype=complex)
            for gn, gp in seq:
                R = _mat1(gn, gp) @ R
            ph = np.vdot(R.ravel(), M.ravel())
            if abs(abs(ph) - 2.0) > 1e-9:
                raise ValueError("ZYZ decomposition failed")
            out += [(gn, [int(qs[0])], float(gp)) for gn, gp in seq]
        elif nm == "s":
            out.append(("p", [int(qs[0])], math.pi / 2))
        elif nm == "sdg":
            out.append(("p", [int(qs[0])], -math.pi / 2))
        else:
            out.append((nm, list(qs), p))
    return out


# ------------------------------------------------------------------ per-factor choice (theta-free, cached)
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
        cands = [(_key(ctx.term_ir(nm, REF)), 0, ("h3",))]
        if f["kind"] == "diag":
            dp = _diag_plan(ctx, sets[k])
            if dp is not None:
                cands.append((_key(_diag_ir(dp, REF)), 1, ("diag", dp)))
        else:
            loc = _local(P, nm, sets[k])
            con = reach.contract_states(P, nm, loc)
            if f["kind"] == "hop":
                fn = prop.PROPOSALS["rpkg_lin"]["fn"]
                cands.append((_key(fn(P, nm, REF, con, loc)), 1, ("prop", "rpkg_lin", con, loc)))
                cands.append((_key(_sc_hop(ctx, nm, REF, loc)), 2, ("sc", loc)))
            else:
                fn = prop.PROPOSALS["cfg_t_lin"]["fn"]
                cands.append((_key(fn(P, nm, REF, con, loc)), 1, ("prop", "cfg_t_lin", con, loc)))
                for rank, occ in ((2, loc), (3, None)):
                    try:
                        tp = _tr_plan(ctx, nm, occ)
                    except ValueError:
                        tp = None
                    if tp is not None:
                        cands.append((_key(_tr_ir(tp, REF)), rank, ("tr", tp)))
        cands.sort(key=lambda c: (c[0], c[1]))
        out.append(cands[0][2])
    _PLAN[key] = out
    return out


def _factor_ir(ctx, nm, th, pl):
    if pl[0] == "h3":
        return [(g[0], list(g[1]), g[2]) for g in ctx.term_ir(nm, th)]
    if pl[0] == "prop":
        fn = ctx.c2x4.proposals.PROPOSALS[pl[1]]["fn"]
        return [(g[0], list(g[1]), g[2]) for g in fn(ctx.c2x4.P, nm, th, pl[2], pl[3])]
    if pl[0] == "sc":
        return _sc_hop(ctx, nm, th, pl[1])
    if pl[0] == "tr":
        return _tr_ir(pl[1], th)
    if pl[0] == "diag":
        return _diag_ir(pl[1], th)
    raise ValueError(pl[0])


def _assemble(ctx, plan, thetas, a, signs):
    ir = _start(ctx, a, signs)
    for f, th, pl in zip(ctx.factors, thetas, plan):
        ir += _factor_ir(ctx, f["name"], th, pl)
    ir, _n = _merge_blocks(ir)
    return _named(ir)


def _sign_patterns(ctx):
    if ctx.sector == "B0":
        return [tuple(ctx.signs)]
    n = len(ctx.signs)
    return [tuple(1 - 2 * ((m >> k) & 1) for k in range(n)) for m in range(1 << n)]


def _skel(ir):
    return [(g[0], tuple(int(q) for q in g[1])) for g in ir]

# ------------------------------------------------------------------ support-aware passes (round 3)
# Both passes read only the gate skeleton and the structural support (union over the reference points and every sign
# pattern of the sparse supports, as for the support-constant reduction); every decision is recorded and replayed on
# the case's gate list, whose skeleton is checked against the references first.

_WMAX = (3, 4, 5, 6)
_HORIZON = 80
_BFS_CAP = 60000


def _role(g, q):
    nm, qs, _p = g
    if nm == "cx":
        return "Z" if q == qs[0] else "X"
    if nm in ("rz", "p", "cz", "cp", "rzz"):
        return "Z"
    if nm in ("x", "rx"):
        return "X"
    return "?"


def _comm(g, h):
    """Structural commutation: on every shared wire both gates are functions of Z (or both of X) there."""
    for q in set(g[1]) & set(h[1]):
        r1, r2 = _role(g, q), _role(h, q)
        if r1 == "?" or r1 != r2:
            return False
    return True


def _union_sups(refs):
    """Per position k (before gate k; k = len(ir) is the end) the union of the reference supports."""
    sups = [_sim_supports(list(r) + [("gphase", [], 0.0)]) for r in refs]
    out = []
    for k in range(len(refs[0]) + 1):
        u = sups[0][k]
        for S in sups[1:]:
            u = np.union1d(u, S[k])
        out.append(u)
    return out


def _gather(ir, i, wmax):
    """CX/x gates from i on that can be pulled back next to gate i (each commutes with every skipped gate it shares a
    wire with), on at most wmax wires.  Returns (indices, wires)."""
    blk, W, skipped = [i], list(ir[i][1]), []
    for j in range(i + 1, min(len(ir), i + 1 + _HORIZON)):
        g = ir[j]
        nm, qs = g[0], list(g[1])
        ok = (nm == "cx" and len(set(W) | set(qs)) <= wmax) or (nm == "x" and qs[0] in W)
        if ok:
            for k in skipped:
                if set(ir[k][1]) & set(qs) and not _comm(ir[k], g):
                    ok = False
                    break
        if ok:
            blk.append(j)
            W += [q for q in qs if q not in W]
        else:
            skipped.append(j)
    return blk, W


def _affine(ir, blk, W):
    pos = {q: k for k, q in enumerate(W)}
    cols = [1 << k for k in range(len(W))]
    off = 0
    for j in blk:
        nm, qs, _p = ir[j]
        if nm == "cx":
            c, t = pos[qs[0]], pos[qs[1]]
            cols = [v ^ (((v >> c) & 1) << t) for v in cols]
            off ^= ((off >> c) & 1) << t
        else:
            off ^= 1 << pos[qs[0]]
    return cols, off


def _lin(cols, v):
    r, k = 0, 0
    while v:
        if v & 1:
            r ^= cols[k]
        v >>= 1
        k += 1
    return r


def _bfs(w, S0, T, dmax):
    """Shortest CX list on w wires taking every S0[i] to T[i] (bidirectional BFS, CX is an involution); None if longer
    than dmax or the state cap is hit."""
    if S0 == T:
        return []
    moves = [(c, t) for c in range(w) for t in range(w) if c != t]

    def step(s, c, t):
        return tuple(v ^ (((v >> c) & 1) << t) for v in s)
    fa, ba = {S0: None}, {T: None}
    ff, bf = [S0], [T]
    df = db = 0

    def path(m):
        a, x = [], m
        while fa[x] is not None:
            p, mv = fa[x]
            a.append(mv)
            x = p
        a.reverse()
        x = m
        while ba[x] is not None:
            p, mv = ba[x]
            a.append(mv)
            x = p
        return a
    while df + db < dmax:
        fwd = len(ff) <= len(bf)
        src, oth, fr = (fa, ba, ff) if fwd else (ba, fa, bf)
        nf = []
        for s in fr:
            for c, t in moves:
                n = step(s, c, t)
                if n in src:
                    continue
                src[n] = (s, (c, t))
                if n in oth:
                    return path(n)
                nf.append(n)
        if fwd:
            ff, df = nf, df + 1
        else:
            bf, db = nf, db + 1
        if len(fa) + len(ba) > _BFS_CAP or not ff or not bf:
            return None
    return None


def _gather_rev(ir, j, wmax):
    """Mirror of _gather: CX/x gates before j that can be pushed forward next to gate j."""
    blk, W, skipped = [j], list(ir[j][1]), []
    for i in range(j - 1, max(-1, j - 1 - _HORIZON), -1):
        g = ir[i]
        nm, qs = g[0], list(g[1])
        ok = (nm == "cx" and len(set(W) | set(qs)) <= wmax) or (nm == "x" and qs[0] in W)
        if ok:
            for k in skipped:
                if set(ir[k][1]) & set(qs) and not _comm(ir[k], g):
                    ok = False
                    break
        if ok:
            blk.append(i)
            W += [q for q in qs if q not in W]
        else:
            skipped.append(i)
    blk.reverse()
    return blk, W


def _inv_cols(cols, w):
    inv = [0] * w
    for v in range(1 << w):
        u = _lin(cols, v)
        for k in range(w):
            if u == 1 << k:
                inv[k] = v
    return inv


def _cx_try2(ir, sups, i, shift=0):
    """Best support-aware replacement of a CX block that starts at i (support before the block, forward gather) or
    ends at i (support after the block, reverse gather: the new list inverts the block's inverse on the span of the
    support after it, the same condition read through M).  Returns (saving, 'f' | 'r', blk, new gates) or None.
    The new CNOT list equals the block's linear map on the span of the support values of its wires, so it maps every
    basis state that carries amplitude exactly as the block does (cx_xorLinear, perm_eq_of_fun_eq on the support)."""
    best = None
    seen = set()
    for mode in ("f", "r"):
        for wmax in _WMAX:
            blk, W = _gather(ir, i, wmax) if mode == "f" else _gather_rev(ir, i, wmax)
            key = (mode, tuple(blk))
            if key in seen:
                continue
            seen.add(key)
            ncx = sum(1 for j in blk if ir[j][0] == "cx")
            if ncx < 2:
                continue
            cols, off = _affine(ir, blk, W)
            sup = sups[i - shift] if mode == "f" else sups[i + 1 - shift]
            sh = np.asarray(W, np.int64)
            vals = ((sup[:, None] >> sh[None, :]) & 1).dot(np.int64(1) << np.arange(len(W), dtype=np.int64))
            if mode == "r":
                vals = vals ^ np.int64(off)            # u + c: the linear part's output values
                cl = _inv_cols(cols, len(W))
            else:
                cl = cols
            basis = _basis_np(vals)
            S0 = tuple(basis)
            T = tuple(_lin(cl, b) for b in basis)
            sol = _bfs(len(W), S0, T, ncx - 1)
            if sol is None or len(sol) >= ncx:
                continue
            if mode == "r":
                sol = sol[::-1]
            new = ([("cx", [W[c], W[t]], None) for c, t in sol] +
                   [("x", [W[k]], None) for k in range(len(W)) if off >> k & 1])
            sav = ncx - len(sol)
            if best is None or sav > best[0]:
                best = (sav, mode, blk, new)
    return best


def _apply_cx(ir, i, mode, blk, new):
    bs = set(blk)
    new = [(nm, list(qs), p) for nm, qs, p in new]
    if mode == "f":
        return ir[:i] + new + [g for j, g in enumerate(ir) if j >= i and j not in bs]
    return [g for j, g in enumerate(ir) if j <= i and j not in bs] + new + ir[i + 1:]


def _cx_pass(refs):
    """Support-aware CX block replacements on all reference circuits, in rounds; within a round the supports of the
    round's start are used past each replaced region (the state after a region is unchanged, only its indices
    shift), and scanning resumes after the region.  Returns (refs, recipe)."""
    recipe = []
    for _round in range(6):
        changed = False
        sup = _union_sups(refs)
        shift = 0
        i = 0
        while i < len(refs[0]):
            if refs[0][i][0] != "cx":
                i += 1
                continue
            r = _cx_try2(refs[0], sup, i, shift)
            if r is None:
                i += 1
                continue
            _s, mode, blk, new = r
            d = len(blk) - len(new)
            hi = max(blk) if mode == "f" else i
            refs = [_apply_cx(x, i, mode, blk, new) for x in refs]
            recipe.append((i, mode, blk, new))
            shift -= d
            i = hi + 1 - d
            changed = True
        if not changed:
            break
    return refs, recipe


# ---- diagonal terms moved back to a wire that carries their parity (phase folding on the support)
def _vec(basis, m):
    """coordinates of the parity mask m against the support's difference basis: bit i = parity(m & d_i)."""
    v = 0
    for i, d in enumerate(basis):
        v |= (bin(m & d).count("1") & 1) << i
    return v


def _basis_np(vals):
    """GF(2) basis (list of ints) of the span of an int64 array, by vectorised elimination."""
    v = np.unique(np.asarray(vals, np.int64))
    v = v[v != 0]
    out = []
    for b in range(62, -1, -1):
        if not len(v):
            break
        bit = np.int64(1) << np.int64(b)
        has = (v & bit) != 0
        if not has.any():
            continue
        p = v[np.argmax(has)]
        out.append(int(p))
        v = np.where(has, v ^ p, v)
        v = v[v != 0]
    return out


def _support_info(sup):
    s0 = int(sup[0])
    return s0, _basis_np(np.asarray(sup, np.int64) ^ np.int64(s0))


def _equiv_small(cur, n, s0, basis, avoid=0, pairs=True):
    """Representatives of the parity class of `cur` on the support (masks Q with Q xor cur constant there), weight 1
    first then 2, avoiding the wires in `avoid`; returns list of (Q, sign)."""
    vc = _vec(basis, cur)
    vw = [_vec(basis, 1 << w) for w in range(n)]
    out = []
    for w in range(n):
        if not (avoid >> w) & 1 and vw[w] == vc:
            Q = 1 << w
            out.append((Q, bin((Q ^ cur) & s0).count("1") & 1))
    if out or not pairs:
        return out
    for a in range(n):
        if (avoid >> a) & 1:
            continue
        for b in range(a + 1, n):
            if not (avoid >> b) & 1 and vw[a] ^ vw[b] == vc:
                Q = (1 << a) | (1 << b)
                out.append((Q, bin((Q ^ cur) & s0).count("1") & 1))
    return out


def _avoid_rep(cur, n, s0, basis, avoid):
    """A representative avoiding the wires in `avoid` (elimination over the allowed wires), or None."""
    vc = _vec(basis, cur)
    if not (cur & avoid):
        return cur, 0
    sm = _equiv_small(cur, n, s0, basis, avoid)
    if sm:
        return sm[0]
    piv = []                                       # (vector, mask) reduced
    for w in range(n):
        if (avoid >> w) & 1:
            continue
        v, m = _vec(basis, 1 << w), 1 << w
        for pv, pm in piv:
            if v ^ pv < v:
                v, m = v ^ pv, m ^ pm
        if v:
            piv.append((v, m))
            piv.sort(reverse=True)
    v, m = vc, 0
    for pv, pm in piv:
        if v ^ pv < v:
            v, m = v ^ pv, m ^ pm
    if v:
        return None
    return m, bin((m ^ cur) & s0).count("1") & 1


def _wcost(m):
    w = bin(m).count("1")
    return 0 if w <= 1 else (1 if w == 2 else 2 * w - 3)


def _place_term(ir, sup, S, n, cache):
    """Track the parity Z_S of the end of ir backward; returns (cost, position, mask, sign) of the cheapest placement
    found (position = insert before that index; the end itself is len(ir))."""
    m = sum(1 << q for q in S)
    cur, sign = m, 0
    pairs = _wcost(m) > 1

    def info(k):
        if k not in cache:
            cache[k] = _support_info(sup[k])
        return cache[k]
    best = (_wcost(cur), len(ir), cur, 0)
    k = len(ir)
    while k > 0:
        s0, basis = info(k)
        if _wcost(cur) > 0:
            for Q, sg in _equiv_small(cur, n, s0, basis, 0, pairs):
                c = _wcost(Q)
                if c < best[0]:
                    best = (c, k, Q, sign ^ sg)
                break
        if best[0] == 0:
            break
        g = ir[k - 1]
        qs = [int(q) for q in g[1]]
        touch = sum(1 << q for q in qs) & cur
        if touch:
            nm = g[0]
            if nm == "cx" and (cur >> qs[1]) & 1:
                cur ^= 1 << qs[0]
            elif nm == "cx" or nm in ("rz", "p", "cz", "cp", "rzz"):
                pass
            elif nm == "x":
                sign ^= 1
            else:
                r = _avoid_rep(cur, n, s0, basis, sum(1 << q for q in qs))
                if r is None:
                    break
                cur, sg = r
                sign ^= sg
        k -= 1
    return best


# ------------------------------------------------------------------ round 3 assembly: diag held back, two passes
def _assemble_parts(ctx, plan, thetas, a, signs):
    """start + every factor except a final diagonal group (returned as (plan, theta) and emitted by _emit_diag)."""
    ir = _start(ctx, a, signs)
    dg = None
    last = len(ctx.factors) - 1
    for k, (f, th, pl) in enumerate(zip(ctx.factors, thetas, plan)):
        if k == last and pl[0] == "diag":
            dg = (pl[1], float(th))
            continue
        ir += _factor_ir(ctx, f["name"], th, pl)
    ir, _n = _merge_blocks(ir)
    return _named(ir), dg


def _pp2(ctx, ir):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return [(nm, list(qs), p) for nm, qs, p in g]


def _diag_layout(refs, dplan, n):
    """Emission items (k, mask, [(term index, sign)]): insert exp(-i theta sum (-1)^sign x_term Z_mask) before gate k
    (k = len = the end).  A term with x = 0 or with a parity that is constant on the support at the end (a global
    phase) is dropped; one-wire parities equal on the end support (duplicated-flux copies) share one rz; a parity of
    weight >= 2 moves back to the cheapest place where a wire (or pair) carries it (_place_term)."""
    sup = _union_sups(refs)
    cache = {}
    end = len(refs[0])
    s0, basis = _support_info(sup[end])
    cache[end] = (s0, basis)
    vw = [_vec(basis, 1 << w) for w in range(n)]

    def canon(m):
        v = _vec(basis, m)
        w = min(q for q in range(n) if vw[q] == v)
        return 1 << w, bin((m ^ (1 << w)) & s0).count("1") & 1
    items = {}
    for idx, (S, x) in enumerate(dplan):
        if abs(x) <= 1e-12:
            continue
        m = sum(1 << q for q in S)
        if _vec(basis, m) == 0:
            continue
        c0 = _wcost(m)
        best = _place_term(refs[0], sup, S, n, cache) if c0 > 0 else (c0, end, m, 0)
        if best[0] < c0:
            k, Q, sg = best[1], best[2], best[3]
        else:
            k, Q, sg = end, m, 0
        if k == end and bin(Q).count("1") == 1:
            Q, s2 = canon(Q)
            sg ^= s2
        items.setdefault((k, Q), []).append((idx, sg))
    return sorted((k, Q, t) for (k, Q), t in items.items())


def _emit_diag(ir, dplan, layout, theta):
    ins = []
    for k, m, terms in layout:
        coef = sum(-dplan[i][1] if sg else dplan[i][1] for i, sg in terms)
        if abs(coef) <= 1e-12:
            continue
        wires = tuple(q for q in range(64) if (m >> q) & 1)
        ins.append((k, _diag_ir([(wires, coef)], theta)))
    out, j = [], 0
    for k, gs in ins:
        out += ir[j:k]
        out += gs
        j = k
    return out + ir[j:]


def build(ctx):
    if not ctx.factors:
        return _start(ctx, ctx.a, ctx.signs)
    plan = _plan(ctx)
    key = (ctx.Lx, ctx.sector, tuple(f["name"] for f in ctx.factors))
    if key not in _RED:
        raw = []
        for j in range(len(_REF_POINTS)):
            th = _ref_thetas(len(ctx.factors), j)
            for sg in _sign_patterns(ctx):
                raw.append((_assemble_parts(ctx, plan, th, _REF_POINTS[j] * 0.77 + 0.1, sg), th[-1]))
        sk0 = _skel(raw[0][0][0])
        if any(_skel(r[0][0]) != sk0 for r in raw):
            raise ValueError("reference gate lists differ in skeleton")
        dec = _decide([r[0][0] for r in raw])
        refs = [_pp2(ctx, _reduce(r[0][0], dec)) for r in raw]
        sk1 = _skel(refs[0])
        if any(_skel(r) != sk1 for r in refs):
            raise ValueError("reduced reference gate lists differ in skeleton")
        refs, recipe = _cx_pass(refs)
        dg = raw[0][0][1]
        layout = None if dg is None else _diag_layout(refs, dg[0], ctx.n_wires)
        _RED[key] = (sk0, dec, sk1, recipe, layout)
    sk0, dec, sk1, recipe, layout = _RED[key]
    ir, dg = _assemble_parts(ctx, plan, [f["theta"] for f in ctx.factors], ctx.a, ctx.signs)
    if _skel(ir) != sk0:
        raise ValueError("case gate list differs from the reference skeleton")
    ir = _pp2(ctx, _reduce(ir, dec))
    if _skel(ir) != sk1:
        raise ValueError("reduced case gate list differs from the reference skeleton")
    for i, mode, blk, new in recipe:
        ir = _apply_cx(ir, i, mode, blk, new)
    if dg is not None:
        ir = _emit_diag(ir, dg[0], layout, dg[1])
    return _pp2(ctx, ir)
