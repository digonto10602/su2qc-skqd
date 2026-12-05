"""F2 diagfold, second move: the diag's per-vertex blocks slide into the termresynth plaquette frames.

SUMMARY: the diag factor becomes one diagonal block per vertex (corner: phase on its flux parity; interior: phases on P, P*iw and iw together) plus single-wire phases; every block crosses whole terms whose generator commutes with it on both sectors, may swap any wire for a duplicated-flux copy at a term boundary, and then slides into a neighbouring term circuit (plaquettes = termresynth 001's construction, verbatim; hops = H3) by exact moves only: CX and X relabel its phase function, diagonal gates and gates off its wires commute, any other gate is crossed only inside a window that commutes with the block as a whole (dense check on at most 9 wires at three reference angles); at the reached point the block is synthesised by a breadth-first optimal CX/rzz phase-polynomial circuit, the cheapest points are kept and a coordinate descent on the pp2-finished key at fixed reference angles picks among them.
WHY: each block equals its part of exp(-i theta H_diag) on every valid code (checked), it crosses whole terms only where it commutes with their generator on both sectors and swaps duplicated wires only at term boundaries where the state is valid, and inside a term every move is an exact operator identity on the whole register (relabelling through CX/X, commuting gates, commuting windows), so the segment equals the ordered product on the valid states up to one global phase; all choices read gate counts at fixed angles, so the gate list is one skeleton with angles -theta a_m (affine).
DISCOVERY: in the termresynth 001 plaquette frame the interior diag block (P, P*iw and iw phases together) commutes with the closing edge block as a whole, so it slides to the frame's middle, where the fold has put P on one flux wire (2x3 plaq1: wire 6 for vertex 0, wire 10 for vertex 1), and costs one two-qubit gate; corners (14,15) and (17,18) are free (the frame's cx(14,15), cx(17,18) hold their parity on wires 15, 18) and corners (0,1), (3,4) stay one rzz: 2x3 plaq1>diag 104 -> 86, 2x4 plaq2>diag 114 -> 96.
DISCOVERY: since the mass blocks commute with every plaquette, in an HPD layer every diag block reaches a plaquette frame and the diag costs 2 (2x3) / 4 (2x4) two-qubit gates intrinsically; with H3 hops the layer is 827 at 2x3 (best 835), 1383 at 2x4 (1440) and the 2x4 two-layer case 2766 (2826), but the 2x3 two-layer case is 1654 = 2 x 827 against the carried 1643: without the coupling-basis carry the layer seam gains nothing.
DISCOVERY: a block of a vertex that no term of the segment touches stays at 5 (interior) or 1 (corner) two-qubit gates, so diag|hop0 gains only 1 (2x3 135, 2x4 145) and hop6>diag / hop9>diag gain nothing (62 / 72); the remaining diag cost at the layer-2 start is therefore set by which terms touch the vertex, not by the frames.
"""
FAMILY = "diagfold"
PARENT = None
KIND = "segment"
SEGMENTS = ["pair:*", "layer:HPD", "layer2:HPD"]
RULES = ["exp_sum_commuting", "perm_conj_diagonal", "zz_on_parity_wire", "diag_cx_invariant", "cx_involutive",
         "kron_disjoint_comm", "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target", "perm_eq_of_fun_eq",
         "rzz_as_cx_rz_cx", "comm_on_invariant", "compose_exact_on_invariant", "xt_comm_zd",
         "exp_conj_frame", "exp_xt_diag", "relphase_cancel", "ucr_comm_ctrl_phase", "exp_agree_mulVec",
         "xorLinear_conj_flip", "ccz_phase"]

import itertools

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

REF_THETA = 0.37          # fixed reference angle for the structural parse of the H3 plaquette circuit (never the case's)
Q4 = np.pi / 4
TWOQ = ("cx", "cz", "cp", "rzz")
TOL = 1e-12
MILP_M = 5                # MILP Walsh support for tables with at most this many controls
MILP_T = 20.0             # its time limit (s); the result is cached per (lattice, term)
_PLANS = {}
FORCE = None              # diagnostics only: restrict the variant choice ("G" or "D")


# ================================================================================================ termresynth 001
# The plaquette construction of compress_h/programs/dupflux-bulk/termresynth/001-plaq-orflag.py, copied verbatim
# (plaq_ir and its helpers; that program's build() is not used).

# ------------------------------------------------------------------ gate helpers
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
    """Relative-phase 3-control Toffoli (6 CX; qiskit RC3X, the 3-literal flag of c2x4 linsynth._flag_gates)."""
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


def _n2q(ir):
    return sum(1 for g in ir if g[0] in TWOQ)


def _key(ir):
    """(n_2q, two-qubit depth, n_1q), the evaluator's cost key."""
    level, d2, n1 = {}, 0, 0
    for nm, qs, _p in ir:
        if nm in TWOQ:
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d2 = max(d2, lv)
        elif nm != "gphase":
            n1 += 1
    return (_n2q(ir), d2, n1)


def _bit(s, w):
    return (int(s) >> w) & 1


# ------------------------------------------------------------------ structure of the H3 plaquette circuit
def _parse(base):
    """H3 plaquette = frame + core + inverse(frame); returns frame without its trailing flag blocks, the flags
    [(c1, c2, a)] (a ^= c1 AND c2), the multiplexor target t and the core's control wires."""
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
    if any(g[0] in TWOQ and not (g[0] == "cx" and g[1][1] == t) for g in core):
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
    """Phi on every occupied pair: {s0 (local string, bit t = 0): Phi}, and the occupied set (local strings)."""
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


# ------------------------------------------------------------------ Walsh support and walk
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


def _plan(ctx, name):
    key = (ctx.Lx, name)
    if key in _PLANS:
        return _PLANS[key]
    P = ctx.c2x4.P
    pf = ctx.c2x4.plaqfactor
    frame, flags, t, ctrl0 = _parse(ctx.term_ir(name, REF_THETA))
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
    # an x wire that the frame cleared is restored: drop its clear gates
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
    # frame options: as is, and without the clears that cost two CX or more (a link copy is cheaper)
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
            # the CCZ sign corrections leave the frame: Phi(full frame) = (-1)^u Phi(stripped frame), checked here
            pf_, _o = _table(ctx, name, fr, t)
            ps_, _o = _table(ctx, name, fs, t)
            if set(pf_) == set(ps_) and all(abs(pf_[s] - (-1) ** _u(s, flips, gp) * ps_[s]) <= TOL for s in pf_):
                options.append((fs, flips))
    best = None
    for fr, flips in options:
        for pl in _variants(ctx, name, fr, t, fc, xctrl, sup, gp, keep, flips):
            ir = _emit(fr, t, flips, *pl[1:], REF_THETA)
            k = _key(ir)
            if best is None or k < best[0]:
                best = (k, (pl[0], fr, t, flips) + tuple(pl[1:]))
    plan = best[1] if best is not None and best[0] < _key(ctx.term_ir(name, REF_THETA)) else None
    _PLANS[key] = plan
    return plan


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


def _variants(ctx, name, frame, t, fc, xctrl, sup, gp, keep, flips):
    phi, om = _table(ctx, name, frame, t)
    phi = {s: (-1) ** _u(s, flips, gp) * v for s, v in phi.items()}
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
    # variant G: one OR'd flag
    if nf >= 2 and FORCE in (None, "G"):
        tree = []                                  # OR tree: groups of 3 then 2 inputs
        level = list(range(nf))
        while len(level) > 1:
            k = 3 if len(level) in (3, 5) or len(level) >= 6 else 2
            tree.append(level[:k])
            level = level[k:] + [nf + len(tree) - 1]
        need = nf + len(tree)
        tw = _twins(ctx, sup, keep, max(0, need - len(clean_in)))
        pool = list(clean_in) + [b for _a, b in tw]
        wire = {i: pool[i] for i in range(need)}
        comp = dflags([wire[i] for i in range(nf)])
        for j, ins in enumerate(tree):
            comp += _or_into([wire[i] for i in ins], wire[nf + j])
        G = wire[need - 1]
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
    # variant D: exact dark flags as controls
    if FORCE in (None, "D"):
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


def _emit(frame, t, flips, tw, comp, ctrl, a, order, theta):
    pre = [("cx", [x, y], None) for x, y in tw]
    return (pre + frame + comp + _walk_gates(ctrl, t, a, order, theta, flips) + _invert(comp) + _invert(frame) +
            pre[::-1])


def plaq_ir(ctx, name, theta):
    plan = _plan(ctx, name)
    if plan is None:
        return ctx.term_ir(name, theta)
    _v, frame, t, flips, tw, comp, ctrl, a, order = plan
    return _emit(frame, t, flips, tw, comp, ctrl, a, order, float(theta))


# ================================================================================================ diagfold 002
# Everything below is this program's own code; the plaquette construction above is termresynth 001, verbatim.

# vertices of the duplicated-flux register (src/h_circuits.py layout, the H3 diag's own grouping)
CORNERS = {3: [(0, 1), (3, 4), (14, 15), (17, 18)], 4: [(0, 1), (3, 4), (22, 23), (25, 26)]}
INTERIOR = {3: [((6, 7, 8), 9), ((10, 11, 12), 13)],
            4: [((6, 7, 8), 9), ((10, 11, 12), 13), ((14, 15, 16), 17), ((18, 19, 20), 21)]}
D_REF = (0.37, 1.91, -2.47)       # fixed reference angles of the term circuits for the window test (never the case's)
D_SCALE = (0.731, -1.913)         # generic multipliers of a block's phase function in the window test
D_FIT = 1e-10
D_W = 1e-13
D_WMAX = 9                        # largest wire component of a crossed window (dense 2^9 check)
D_LMAX = 60                       # longest crossed window (gates)
D_NCAND = 160                     # candidates per block tried by the gate-count descent
_DC = {}
_DIAGG = {"p", "rz", "cp", "cz", "rzz", "gphase", "s", "sdg"}
_ONE_Q = {"x", "h", "s", "sdg", "p", "rz", "ry", "rx", "unitary"}
_TWO_Q = {"cx", "cz", "cp", "rzz"}


def d_key(ir):
    level, d2, n1, n2 = {}, 0, 0, 0
    for nm, qs, _ in ir:
        if nm in _TWO_Q:
            n2 += 1
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d2 = max(d2, lv)
        elif nm in _ONE_Q:
            n1 += 1
    return (n2, d2, n1)


# ------------------------------------------------------------------ the diag generator (diagfold 001's model)
def d_model(ctx):
    key = ("model", ctx.Lx)
    if key in _DC:
        return _DC[key]
    codes, hs = [], []
    for twoB in (0, 2):
        M = ctx.term_matrix("diag", twoB).tocoo()
        if np.any(M.row != M.col):
            raise ValueError("diag generator is not diagonal")
        d = np.zeros(M.shape[0])
        d[M.row] = M.data.real
        codes.append(np.asarray(ctx.valid_codes(twoB), np.int64))
        hs.append(d)
    V = np.concatenate(codes)
    h = np.concatenate(hs)
    n = int(ctx.n_data)
    X = ((V[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
    cls = {}
    for i in range(n):
        cls[i] = [j for j in range(n) if np.array_equal(X[:, i], X[:, j])]
    rep = sorted({min(c) for c in cls.values()})
    cols, names = [np.ones(len(V))], [("const",)]
    for w in rep:
        cols.append(X[:, w])
        names.append(("z", w))
    for vi, (a, b) in enumerate(CORNERS[ctx.Lx]):
        cols.append((X[:, a] + X[:, b]) % 2)
        names.append(("corner", vi))
    for vi, (fl, iw) in enumerate(INTERIOR[ctx.Lx]):
        P = X[:, list(fl)].sum(1) % 2
        cols.append(P)
        names.append(("P", vi))
        cols.append(P * X[:, iw])
        names.append(("PI", vi))
    A = np.stack(cols, 1)
    c, *_ = np.linalg.lstsq(A, h, rcond=None)
    res = float(np.abs(A @ c - h).max())
    if res > D_FIT:
        raise ValueError(f"diag generator not represented by the vertex features (residual {res:.2e})")
    coef = {nm: float(v) for nm, v in zip(names, c)}
    out = {"cls": cls, "coef": coef, "V": V, "h": h, "X": X}
    _DC[key] = out
    return out


def d_blocks(ctx):
    """[(name, wires, table)]: the per-vertex diagonal blocks; table index bit i <-> wires[i], value = generator part."""
    key = ("blocks", ctx.Lx)
    if key in _DC:
        return _DC[key]
    coef = d_model(ctx)["coef"]
    out = []
    for vi, (a, b) in enumerate(CORNERS[ctx.Lx]):
        out.append((("c", vi), (a, b), np.array([0.0, 1.0, 1.0, 0.0]) * coef[("corner", vi)]))
    for vi, (fl, iw) in enumerate(INTERIOR[ctx.Lx]):
        T = np.zeros(16)
        for x in range(16):
            P = (x & 1) ^ ((x >> 1) & 1) ^ ((x >> 2) & 1)
            I = (x >> 3) & 1
            T[x] = coef[("P", vi)] * P + coef[("PI", vi)] * P * I + coef.get(("z", iw), 0.0) * I
        out.append((("v", vi), tuple(fl) + (iw,), T))
    _DC[key] = out
    return out


def d_singles(ctx):
    coef = d_model(ctx)["coef"]
    iws = {iw for _, iw in INTERIOR[ctx.Lx]}
    return [(nm[1], w) for nm, w in coef.items() if nm[0] == "z" and abs(w) >= D_W and nm[1] not in iws]


def d_emit_singles(ctx, theta):
    coef = d_model(ctx)["coef"]
    return [("p", [w], -theta * c) for w, c in d_singles(ctx)] + [("gphase", [], -theta * coef[("const",)])]


def d_fn_values(ws, T, V):
    """Values of the phase function on the codes V."""
    sub = np.zeros(len(V), np.int64)
    for k, w in enumerate(ws):
        sub |= ((V >> w) & 1) << k
    return T[sub]


def d_check_model(ctx):
    """Blocks + singles + constant reproduce the diag generator on every valid code of both sectors."""
    m = d_model(ctx)
    V, h, coef = m["V"], m["h"], m["coef"]
    tot = np.full(len(V), coef[("const",)])
    for w, c in d_singles(ctx):
        tot += c * ((V >> w) & 1)
    for _nm, ws, T in d_blocks(ctx):
        tot += d_fn_values(ws, T, V)
    if np.abs(tot - h).max() > D_FIT:
        raise ValueError("diag blocks do not reproduce the generator")


def d_commutes_term(ctx, blk, name):
    """Does the block's diagonal operator commute with the generator of term `name` on both sectors (exactly)?"""
    key = ("comm", ctx.Lx, blk[0], name)
    if key in _DC:
        return _DC[key]
    ok = True
    if name != "diag":
        _nm, ws, T = blk
        for twoB in (0, 2):
            V = np.asarray(ctx.valid_codes(twoB), np.int64)
            f = d_fn_values(ws, T, V)
            H = ctx.term_matrix(name, twoB).tocoo()
            nz = np.abs(H.data) > 1e-14
            if nz.any() and np.abs(f[H.row[nz]] - f[H.col[nz]]).max() > 1e-12:
                ok = False
                break
    _DC[key] = ok
    return ok


# ------------------------------------------------------------------ phase functions on a few wires
def d_reduce(ws, T):
    ws = list(ws)
    T = np.asarray(T, float)
    i = 0
    while i < len(ws):
        idx = np.arange(2 ** len(ws))
        lo = idx[((idx >> i) & 1) == 0]
        if np.abs(T[lo] - T[lo | (1 << i)]).max() < 1e-12:
            T = T[lo]
            ws.pop(i)
        else:
            i += 1
    return tuple(ws), T


def d_expand(ws, T, w):
    if w in ws:
        return tuple(ws), T
    return tuple(ws) + (w,), np.concatenate([T, T])


def d_cx_cross(ws, T, c, t):
    """f after CX(c,t) <-> f(CX x) before it (CX is its own inverse, so the same map in both directions)."""
    if t not in ws:
        return tuple(ws), T
    ws, T = d_expand(ws, T, c)
    ic, it = ws.index(c), ws.index(t)
    idx = np.arange(2 ** len(ws))
    return d_reduce(ws, T[idx ^ (((idx >> ic) & 1) << it)])


def d_x_cross(ws, T, w):
    if w not in ws:
        return tuple(ws), T
    idx = np.arange(2 ** len(ws))
    return tuple(ws), T[idx ^ (1 << ws.index(w))]


def d_is_diag(g):
    if g[0] in _DIAGG:
        return True
    if g[0] == "unitary":
        M = np.asarray(g[2])
        return abs(M[0, 1]) < 1e-14 and abs(M[1, 0]) < 1e-14
    return False


def d_gmat(nm, p):
    if nm == "x":
        return np.array([[0, 1], [1, 0]], complex)
    if nm == "h":
        return np.array([[1, 1], [1, -1]], complex) / np.sqrt(2)
    if nm == "s":
        return np.diag([1, 1j])
    if nm == "sdg":
        return np.diag([1, -1j])
    if nm == "p":
        return np.diag([1, np.exp(1j * p)])
    if nm == "rz":
        return np.diag([np.exp(-0.5j * p), np.exp(0.5j * p)])
    if nm == "ry":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -s], [s, c]], complex)
    if nm == "rx":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -1j * s], [-1j * s, c]], complex)
    if nm == "unitary":
        return np.asarray(p, complex)
    raise KeyError(nm)


def d_matrix(gates, W):
    """Dense matrix of a gate list on the wires W (index bit i <-> W[i])."""
    n = len(W)
    d = 2 ** n
    psi = np.eye(d, dtype=complex).reshape((2,) * n + (d,))
    ax = {w: n - 1 - i for i, w in enumerate(W)}
    for nm, qs, p in gates:
        qs = [int(q) for q in qs]
        if nm == "gphase":
            psi = psi * np.exp(1j * p)
            continue
        if len(qs) == 1:
            a = ax[qs[0]]
            psi = np.moveaxis(np.tensordot(d_gmat(nm, p), psi, axes=([1], [a])), 0, a)
            continue
        a, b = ax[qs[0]], ax[qs[1]]
        psi = psi.copy()
        if nm == "cx":
            i1 = [slice(None)] * psi.ndim
            i1[a] = 1
            psi[tuple(i1)] = np.flip(psi[tuple(i1)], axis=b if b < a else b - 1)
        elif nm in ("cp", "cz"):
            ang = np.pi if nm == "cz" else p
            i1 = [slice(None)] * psi.ndim
            i1[a] = 1
            i1[b] = 1
            psi[tuple(i1)] *= np.exp(1j * ang)
        elif nm == "rzz":
            for x in (0, 1):
                for y in (0, 1):
                    i1 = [slice(None)] * psi.ndim
                    i1[a] = x
                    i1[b] = y
                    psi[tuple(i1)] *= np.exp((-0.5j if x == y else 0.5j) * p)
        else:
            raise KeyError(nm)
    return psi.reshape(d, d)


def d_component(gates, V):
    """Gates of the wire-connected components (of this gate list) that touch V, and their wires."""
    par = {}

    def f(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for g in gates:
        qs = [int(q) for q in g[1]]
        for q in qs:
            f(q)
        for q in qs[1:]:
            a, b = f(qs[0]), f(q)
            if a != b:
                par[a] = b
    roots = {f(w) for w in V if w in par}
    sel = [g for g in gates if g[1] and f(int(g[1][0])) in roots]
    W = sorted({int(q) for g in sel for q in g[1]} | set(V))
    return sel, W


def d_window_commutes(wins, ws, T):
    """wins: the same window of one term at the reference angles.  True iff diag(e^{i s f}) commutes with the window
    at every reference angle and multiplier s (the window's other components act on other wires); None if too wide."""
    sel0, W = d_component(wins[0], ws)
    if len(W) > D_WMAX:
        return None
    n = len(W)
    idx = np.arange(2 ** n)
    sub = np.zeros(2 ** n, np.int64)
    for k, w in enumerate(ws):
        sub |= ((idx >> W.index(w)) & 1) << k
    fv = T[sub]
    for gs in wins:
        sel, _ = d_component(gs, ws)
        U = d_matrix(sel, W)
        for s in D_SCALE:
            d = np.exp(1j * s * fv)
            if np.abs(U * d[None, :] - d[:, None] * U).max() > 1e-9:
                return False
    return True


def d_slide(ref, name, ws, T, pos, step):
    """Positions inside term `name` (gate lists at the reference angles: ref) reachable from insertion point pos by
    exact moves in direction step: gates off the function's wires and diagonal gates commute, CX and X relabel the
    function, any other gate is crossed only inside a window that commutes with the function as a whole."""
    key = ("slide", name, pos, step, tuple(ws), np.round(T, 12).tobytes())
    if key in _DC:
        return _DC[key]
    gl = ref[0]
    n = len(gl)
    out = [(pos, tuple(ws), T)]
    while True:
        g = pos - 1 if step < 0 else pos
        if not (0 <= g < n):
            break
        nm, qs = gl[g][0], [int(q) for q in gl[g][1]]
        if not qs or nm == "gphase" or not (set(qs) & set(ws)) or d_is_diag(gl[g]):
            pos += step
        elif nm == "cx":
            ws, T = d_cx_cross(ws, T, qs[0], qs[1])
            pos += step
        elif nm == "x":
            ws, T = d_x_cross(ws, T, qs[0])
            pos += step
        else:
            ok = False
            for L in range(2, D_LMAX + 1):
                a, b = (g - L + 1, g + 1) if step < 0 else (g, g + L)
                if a < 0 or b > n:
                    break
                r = d_window_commutes([gs[a:b] for gs in ref], ws, T)
                if r is None:
                    break
                if r:
                    ok = True
                    pos = a if step < 0 else b
                    break
            if not ok:
                break
        out.append((pos, tuple(ws), T))
    _DC[key] = out
    return out


# ------------------------------------------------------------------ phase-polynomial synthesis (breadth-first, <= 4 wires)
def d_masks(ws, T):
    """f(x) = c0 + sum_m a_m [m.x]  ->  ({m: a_m}, c0), m a bit mask over the positions of ws."""
    n = len(ws)
    N = 2 ** n
    idx = np.arange(N)
    out = {}
    for m in range(1, N):
        par = np.array([bin(m & x).count("1") & 1 for x in idx])
        a = -2.0 * float(np.mean(T * (1 - 2 * par)))
        if abs(a) > 1e-12:
            out[m] = a
    return out, float(T[0])


def d_bfs(n, masks):
    """Fewest two-qubit gates (CX moves; rzz on a pair of wires marks the XOR of their contents) that visit every mask
    and return the wires to the identity map; a wire holding a mask marks it for free (one p)."""
    key = ("bfs", n, masks)
    if key in _DC:
        return _DC[key]
    ml = sorted(masks)
    mi = {m: i for i, m in enumerate(ml)}
    full = (1 << len(ml)) - 1
    rows0 = tuple(1 << i for i in range(n))

    def mark(rows, done):
        for r in rows:
            if r in mi:
                done |= 1 << mi[r]
        return done
    s0 = (rows0, mark(rows0, 0))
    prev = {s0: None}
    frontier = [s0]
    goal = s0 if s0[1] == full else None
    depth = 0
    while goal is None and frontier and depth < 12:
        depth += 1
        nxt = []
        for st in frontier:
            rows, done = st
            for a in range(n):
                for b in range(n):
                    if a == b:
                        continue
                    r = list(rows)
                    r[b] ^= r[a]
                    r = tuple(r)
                    ns = (r, mark(r, done))
                    if ns not in prev:
                        prev[ns] = (st, ("cx", a, b))
                        nxt.append(ns)
                    if a < b:
                        m = rows[a] ^ rows[b]
                        if m in mi and not (done >> mi[m]) & 1:
                            ns = (rows, done | (1 << mi[m]))
                            if ns not in prev:
                                prev[ns] = (st, ("rzz", a, b))
                                nxt.append(ns)
        for ns in nxt:
            if ns[1] == full and ns[0] == rows0:
                goal = ns
                break
        frontier = nxt
    if goal is None:
        _DC[key] = None
        return None
    ops = []
    s = goal
    while prev[s] is not None:
        s, op = prev[s]
        ops.append(op)
    _DC[key] = (depth, ops[::-1])
    return _DC[key]


def d_fn_cost(ws, T):
    masks, _ = d_masks(ws, T)
    if not masks:
        return 0
    if len(ws) <= 4:
        r = d_bfs(len(ws), frozenset(masks))
        if r is not None:
            return r[0]
    c = 0
    for m in masks:
        k = bin(m).count("1")
        c += 0 if k == 1 else (1 if k == 2 else 2 * (k - 1))
    return c


def d_emit_fn(ws, T, theta):
    """Gate list for exp(-i theta f(x)) exactly (global phase included)."""
    masks, c0 = d_masks(ws, T)
    n = len(ws)
    out = [("gphase", [], -theta * c0)]
    if not masks:
        return out
    r = d_bfs(n, frozenset(masks)) if n <= 4 else None
    if r is None:
        for m, a in sorted(masks.items()):
            bits = [ws[i] for i in range(n) if (m >> i) & 1]
            lam = -theta * a
            if len(bits) == 1:
                out.append(("p", [bits[0]], lam))
            elif len(bits) == 2:
                out += [("rzz", bits, lam), ("gphase", [], lam / 2)]
            else:
                t = bits[-1]
                fold = [("cx", [w, t], None) for w in bits[:-1]]
                out += fold + [("p", [t], lam)] + fold[::-1]
        return out
    rows = [1 << i for i in range(n)]
    done = set()

    def marks():
        o = []
        for i, rw in enumerate(rows):
            if rw in masks and rw not in done:
                done.add(rw)
                o.append(("p", [ws[i]], -theta * masks[rw]))
        return o
    out += marks()
    for op in r[1]:
        _, a, b = op
        if op[0] == "cx":
            out.append(("cx", [ws[a], ws[b]], None))
            rows[b] ^= rows[a]
            out += marks()
        else:
            m = rows[a] ^ rows[b]
            lam = -theta * masks[m]
            done.add(m)
            out += [("rzz", [ws[a], ws[b]], lam), ("gphase", [], lam / 2)]
    return out


def d_check_fn(ws, T, gl, theta):
    """Classical phase simulation of an emitted block on all 2^n labels of its wires."""
    n = len(ws)
    pos = {w: i for i, w in enumerate(ws)}
    for x0 in range(2 ** n):
        x, ph = x0, 0.0
        for nm, qs, p in gl:
            if nm == "gphase":
                ph += p
            elif nm == "cx":
                a, b = pos[qs[0]], pos[qs[1]]
                x ^= ((x >> a) & 1) << b
            elif nm == "p":
                ph += p * ((x >> pos[qs[0]]) & 1)
            elif nm == "rzz":
                par = ((x >> pos[qs[0]]) ^ (x >> pos[qs[1]])) & 1
                ph += p / 2 if par else -p / 2
            else:
                raise ValueError(nm)
        d = np.angle(np.exp(1j * (ph + theta * T[x0])))
        if x != x0 or abs(d) > 1e-11:
            raise ValueError("block synthesis is not exp(-i theta f)")


# ------------------------------------------------------------------ placement
def d_term(ctx, name, theta):
    return plaq_ir(ctx, name, theta) if name.startswith("plaq") else ctx.term_ir(name, theta)


def d_ref(ctx, name):
    key = ("ref", ctx.Lx, name)
    if key not in _DC:
        _DC[key] = [d_term(ctx, name, a) for a in D_REF]
    return _DC[key]


def d_candidates(ctx, j, blk):
    """Every placement of block blk of the diag factor j: (cost, factor b, position, wires, table); position -1 = at
    the boundary before factor b.  The block crosses whole terms whose generator commutes with it on both sectors; at
    a term boundary (valid states) a wire may be replaced by any duplicated-flux copy; inside a term it moves by
    d_slide only."""
    name, ws0, T0 = blk
    cls = d_model(ctx)["cls"]
    F = ctx.factors
    nf = len(F)
    lo = j
    while lo > 0 and F[lo - 1]["name"] != "diag" and d_commutes_term(ctx, blk, F[lo - 1]["name"]):
        lo -= 1
    hi = j + 1
    while hi < nf and F[hi]["name"] != "diag" and d_commutes_term(ctx, blk, F[hi]["name"]):
        hi += 1
    clos = set()
    for w in ws0:
        clos |= set(cls[w])

    def touches(b):
        return any(set(int(q) for q in g[1]) & clos for g in d_ref(ctx, F[b]["name"])[0])
    alts = [a for a in itertools.product(*[cls[w] for w in ws0]) if len(set(a)) == len(a)]
    out = []
    for bnd in range(lo, hi + 1):
        for alt in alts:
            w2, T2 = d_reduce(alt, T0)
            out.append((d_fn_cost(w2, T2), bnd, -1, w2, T2))
            b = bnd - 1
            if b >= 0 and F[b]["name"] != "diag" and touches(b):
                ref = d_ref(ctx, F[b]["name"])
                for pos, w3, T3 in d_slide(ref, F[b]["name"], w2, T2, len(ref[0]), -1)[1:]:
                    out.append((d_fn_cost(w3, T3), b, pos, w3, T3))
            b = bnd
            if b < nf and F[b]["name"] != "diag" and touches(b):
                ref = d_ref(ctx, F[b]["name"])
                for pos, w3, T3 in d_slide(ref, F[b]["name"], w2, T2, 0, +1)[1:]:
                    out.append((d_fn_cost(w3, T3), b, pos, w3, T3))
    return out


def d_assemble(ctx, terms, place, thetas, check=False):
    """terms: gate list of every non-diag factor; place: {(j, k): (b, pos, wires, table)}."""
    nf = len(ctx.factors)
    at, ins = {}, {}
    for (j, k), (b, pos, ws, T) in sorted(place.items()):
        g = d_emit_fn(ws, T, thetas[j])
        if check:
            d_check_fn(ws, T, g, thetas[j])
        if pos < 0:
            at.setdefault(b, []).append(g)
        else:
            ins.setdefault((b, pos), []).append(g)
    ir = []
    for b in range(nf + 1):
        for g in at.get(b, []):
            ir += g
        if b == nf:
            break
        if ctx.factors[b]["name"] == "diag":
            ir += d_emit_singles(ctx, thetas[b])
            continue
        tg = terms[b]
        for i in range(len(tg) + 1):
            for g in ins.get((b, i), []):
                ir += g
            if i < len(tg):
                ir.append(tg[i])
    return ir


def d_finish(ctx, ir):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g


def d_select(ctx):
    """Placement of every block of every diag factor, chosen at fixed reference angles by gate counts only: the
    cheapest intrinsic cost first, then a coordinate descent over the cheapest placements on the pp2-finished key."""
    key = ("sel", ctx.Lx, ctx.segment)
    if key in _DC:
        return _DC[key]
    F = ctx.factors
    djs = [j for j, f in enumerate(F) if f["name"] == "diag"]
    if not djs:
        _DC[key] = None
        return None
    d_check_model(ctx)
    labels, thetas = {}, []
    for f in F:
        lab = (f["layer"], f["kind"])
        if lab not in labels:
            labels[lab] = 0.731 + 0.113 * len(labels)
        thetas.append(labels[lab])
    terms = [d_term(ctx, f["name"], th) if f["name"] != "diag" else None for f, th in zip(F, thetas)]
    blks = d_blocks(ctx)
    opts, place = {}, {}
    for j in djs:
        for k, blk in enumerate(blks):
            c = d_candidates(ctx, j, blk)
            mc = min(x[0] for x in c)
            seen, uo = set(), []
            for x in sorted(c, key=lambda r: (r[0], abs(r[1] - j), r[1], r[2], r[3])):
                if x[0] != mc:
                    continue
                kk = (x[1], x[2], x[3], np.round(x[4], 12).tobytes())
                if kk not in seen:
                    seen.add(kk)
                    uo.append(x[1:])
            opts[(j, k)] = uo[:D_NCAND]
            place[(j, k)] = uo[0]

    def cost(pl):
        return d_key(d_finish(ctx, d_assemble(ctx, terms, pl, thetas)))
    cur = cost(place)
    for _ in range(3):
        improved = False
        for jk in sorted(opts):
            for x in opts[jk]:
                if x is place[jk]:
                    continue
                trial = dict(place)
                trial[jk] = x
                c = cost(trial)
                if c < cur:
                    cur, place, improved = c, trial, True
        if not improved:
            break
    d_assemble(ctx, terms, place, thetas, check=True)
    _DC[key] = place
    return place


def build(ctx):
    thetas = [f["theta"] for f in ctx.factors]
    place = d_select(ctx)
    if place is None:                    # no diag in the segment: the plain H3 terms, finished (no claim)
        ir = []
        for f in ctx.factors:
            ir += ctx.term_ir(f["name"], f["theta"])
        return d_finish(ctx, ir)
    terms = [d_term(ctx, f["name"], f["theta"]) if f["name"] != "diag" else None for f in ctx.factors]
    return d_finish(ctx, d_assemble(ctx, terms, place, thetas))
