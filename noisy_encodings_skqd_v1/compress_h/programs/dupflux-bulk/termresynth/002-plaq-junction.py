"""F5 termresynth, second move: the 001 plaquettes joined at their boundaries (edge-block merge, shared spare wires, boundary CX re-synthesis on the valid hull).

SUMMARY: every plaquette is the 001 construction (exact dark flags OR'd into one flag, CCZ signs moved into the rotation), emitted per factor with term-boundary markers; then (i) each interior-vertex edge block (a constant single-label 3-control Ry on an intertwiner wire, 8 CX) is carried forward through the gates it commutes with exactly (CX inside its control set relabel the label, CX from a control to another wire, diagonal gates, gates on other wires) and merged with the next block on the same wire and controls into one 8-CX block (none if the product is the identity); (ii) neighbouring plaquettes take each other's duplicated-link spare copies first, so the restore/clear CX pairs at the boundary meet; (iii) CX pairs that meet across gates on other wires cancel; (iv) the CX gates next to each boundary are gathered and re-synthesised by a deterministic IDA* on the affine hull of the codewords (a wire crossed by a moved block is a free variable of that hull); hops and the diagonal are the H3 term circuits.
WHY: the plaquettes are 001's exact circuits and each later step is an exact identity on the states that can occur there: the merged block equals the product of the two blocks label by label (matrix-checked at build) and only passes gates that commute with it, a cancelled CX pair passes only gates on other wires, and a re-synthesised CX run maps every point of the boundary's affine hull (which contains the support, because each term circuit maps the valid states into their span) to the same point as the original run (checked at build); no term is reordered.
DISCOVERY: between consecutive duplicated-flux plaquettes, the closing edge block of one and the opening edge block of the next at a shared interior vertex act on the same raw flux label once carried through the frames' fold CX (2x4 plaq0>plaq1 at site 2: Ry(-2pi/3) and Ry(+2pi/3) in different intertwiner bases); they merge into one Ry(4pi/3)-type block (8 two-qubit gates saved per junction) but never cancel, and a free Z/Rz on the intertwiner wire at a frame end (allowed because it does not touch the pivot) cannot make them cancel.
DISCOVERY: adjacent plaquettes do not commute in the truncated encoding (max |[plaq0, plaq1]| = 0.047 at 2x3 and 2x4; plaq0 and plaq2 commute at 2x4), so the group must keep its order; the 2x4 middle plaquette shares 2 of its 4 spare link copies with its neighbours ((15,22) with plaq0, (6,0) with plaq2), and each shared spare saves its restore/clear pair (2 gates).
DISCOVERY: the CX runs around plaquette boundaries sit 0-3 above the changed-row lower bound on the valid hull (2x4 plaq0>plaq1: 16 CX, bound 13, IDA* optimum 15), so linear re-synthesis gains only 1-2 per boundary; the cp(pi) sign gate in the middle plaquettes' frames maps to a sign on a non-control wire (x10 at 2x4 plaq1), so moving it into the walk costs the same 2 gates.
"""
FAMILY = "termresynth"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["group:plaqs", "pair:*"]
RULES = ["exp_conj_frame", "exp_xt_diag", "relphase_cancel", "ucr_comm_ctrl_phase", "perm_conj_diagonal",
         "zz_on_parity_wire", "exp_sum_commuting", "exp_agree_mulVec", "cx_involutive", "xorLinear_conj_flip",
         "compose_exact_on_invariant", "ccz_phase", "cx_comm_cx", "cx_comm_diagonal_of_indep", "kron_disjoint_comm",
         "perm_eq_of_fun_eq", "exact_on_span"]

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
_MUX = {}
FORCE = None              # diagnostics only: restrict the variant choice ("G" or "D")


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
    """theta-free Walsh coefficients a (a[0] free of CX) and mask order with a short walk (memoised on the table)."""
    mk = (m, tuple(int(i) for i in fidx), tuple(round(float(v), 13) for v in fval))
    if mk not in _MUX:
        _MUX[mk] = _mux_plan0(ctx, m, fidx, fval)
    return _MUX[mk]


def _mux_plan0(ctx, m, fidx, fval):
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
def _twins(ctx, sup, keep, n_need, prefer=()):
    """n_need pairs (a, b): wire b outside the plaquette equals wire a on every basis state, and a is not changed
    by the term; CX(a -> b) clears b."""
    codes = np.asarray(ctx.codes, np.int64)
    n = ctx.n_data
    bits = [(codes >> w) & 1 for w in range(n)]
    out, used = [], set()
    for a, b in prefer:                            # pairs a neighbouring plaquette clears too (restore/clear cancel)
        if len(out) == n_need:
            break
        if b in sup or a == b or {a, b} & used or (a in sup and a not in keep):
            continue
        if np.array_equal(bits[a], bits[b]):
            out.append((a, b))
            used |= {a, b}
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


def _plan(ctx, name, prefer=()):
    key = (ctx.Lx, name, tuple(prefer))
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
        for pl in _variants(ctx, name, fr, t, fc, xctrl, sup, gp, keep, flips, prefer):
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


def _variants(ctx, name, frame, t, fc, xctrl, sup, gp, keep, flips, prefer=()):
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
        tw = _twins(ctx, sup, keep, max(0, need - len(clean_in)), prefer)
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
        tw = _twins(ctx, sup, keep, max(0, nf - len(clean_in)), prefer)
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


def plaq_ir(ctx, name, theta, prefer=()):
    plan = _plan(ctx, name, prefer)
    if plan is None:
        return ctx.term_ir(name, theta)
    _v, frame, t, flips, tw, comp, ctrl, a, order = plan
    return _emit(frame, t, flips, tw, comp, ctrl, a, order, float(theta))


# ------------------------------------------------------------------ edge-block merge across commuting plaquettes
_ID2 = np.eye(2, dtype=complex)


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


def _merge_blocks(ir, fresh):
    """Merge edge blocks on one wire across gates they commute with; a boundary marker the moved block crosses
    gets its wire q marked free (a new hull variable), since the state there no longer has the block applied."""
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
            mid = []
            for g in ir[end:j]:
                if g[0] == "_B":
                    R = list(g[2])
                    R[q] = 1 << fresh[0]
                    fresh[0] += 1
                    g = ("_B", [], tuple(R))
                mid.append(g)
            ir = ir[:i] + mid + new + ir[endB:]
            nmerge += 1
            changed = True
            break
    return ir, nmerge


def _cx_cancel(ir):
    """Cancel cx(c,t) ... cx(c,t) when every gate between avoids both wires (repeat to a fixed point)."""
    ir = list(ir)
    changed = True
    while changed:
        changed = False
        for i, g in enumerate(ir):
            if g[0] != "cx":
                continue
            c, t = g[1]
            for j in range(i + 1, len(ir)):
                h = ir[j]
                if c in h[1] or t in h[1]:
                    if h[0] == "cx" and list(h[1]) == [c, t]:
                        mid = []
                        for g2 in ir[i + 1:j]:
                            if g2[0] == "_B":            # the state at a crossed marker loses this CX
                                R = list(g2[2])
                                R[t] ^= R[c]
                                g2 = ("_B", [], tuple(R))
                            mid.append(g2)
                        ir = ir[:i] + mid + ir[j + 1:]
                        changed = True
                    break
            if changed:
                break
    return ir




# ------------------------------------------------------------------ CX runs across term boundaries, re-synthesised on the valid hull
LIN_NODES = 60000          # deterministic node budget of the run search (per run)
GATHER = True
LIN_SLACK = 2              # extra CX allowed above the row-count lower bound in the search


def _hull_rows(codes, n):
    """Affine hull of the codewords: row w = the bit of wire w as an affine function on the hull (bit 0: offset)."""
    codes = [int(c) for c in codes]
    o, basis = codes[0], []
    for c in codes:
        v = c ^ o
        for b in basis:
            v = min(v, v ^ b)
        if v:
            basis.append(v)
            basis.sort(reverse=True)
    return [((o >> w) & 1) | sum((((b >> w) & 1) << (k + 1)) for k, b in enumerate(basis)) for w in range(n)]


def _lin_search(rows, target, W, nw, maxlen):
    """Shortest CX list (c, t), t in W, c any wire, of length <= maxlen with rows -> target (IDA* on the length,
    lower bound = number of wrong rows; deterministic node budget per bound)."""
    rows = list(rows)
    budget = [LIN_NODES]

    def rec(g, bound, seen):
        budget[0] -= 1
        if budget[0] < 0:
            return None
        mm = [t for t in W if rows[t] != target[t]]
        if not mm:
            return []
        if g + len(mm) > bound:
            return None
        key = tuple(rows[w] for w in W)
        if seen.get(key, bound + 1) <= g:
            return None
        seen[key] = g
        idx = {}
        for w in range(nw):
            idx.setdefault(rows[w], []).append(w)
        for t in mm:
            need = rows[t] ^ target[t]
            for c in idx.get(need, []):
                if c == t:
                    continue
                old = rows[t]
                rows[t] ^= rows[c]
                r = rec(g + 1, bound, seen)
                rows[t] = old
                if r is not None:
                    return [(c, t)] + r
        if g + len(mm) + 1 <= bound:
            for t in W:
                for c in range(nw):
                    if c == t or rows[c] == 0 or (rows[t] ^ rows[c]) == target[t]:
                        continue
                    old = rows[t]
                    rows[t] ^= rows[c]
                    r = rec(g + 1, bound, seen)
                    rows[t] = old
                    if r is not None:
                        return [(c, t)] + r
        return None

    lb = sum(1 for t in W if rows[t] != target[t])
    for bound in range(lb, min(maxlen, lb + LIN_SLACK) + 1):
        budget[0] = LIN_NODES
        r = rec(0, bound, {})
        if r is not None:
            return r
    return None


def _lin_runs(ir, nw):
    """Replace every maximal run of cx gates (markers inside) that contains a boundary marker by a shorter CX list
    with the same action on R1^-1(marker hull), R1 = the run's gates before its first marker."""
    out, i = [], 0
    while i < len(ir):
        if ir[i][0] not in ("cx", "_B"):
            out.append(ir[i])
            i += 1
            continue
        j = i
        while j < len(ir) and ir[j][0] in ("cx", "_B"):
            j += 1
        run = ir[i:j]
        cxs = [g for g in run if g[0] == "cx"]
        bpos = [k for k, g in enumerate(run) if g[0] == "_B"]
        new = None
        if bpos and len(cxs) >= 2:
            R = list(run[bpos[0]][2])
            for g in reversed(run[:bpos[0]]):
                if g[0] == "cx":
                    R[g[1][1]] ^= R[g[1][0]]
            R0 = list(R)
            for g in cxs:
                R[g[1][1]] ^= R[g[1][0]]
            W = sorted({q for g in cxs for q in g[1]})
            sol = _lin_search(R0, R, W, nw, len(cxs) - 1)
            if sol is not None and len(sol) < len(cxs):
                chk = list(R0)
                for c, t in sol:
                    chk[t] ^= chk[c]
                if chk != R:
                    raise ValueError("linear run re-synthesis mismatch")
                new = [("cx", [c, t], None) for c, t in sol]
        out += (new if new is not None else cxs)
        i = j
    return out


# ------------------------------------------------------------------ the segment
def build(ctx):
    plaqs = [f["name"] for f in ctx.factors if f["name"].startswith("plaq")]
    prefer = {}
    if len(set(plaqs)) >= 2:
        dflt = {nm: (_plan(ctx, nm) or (None,) * 9)[4] or [] for nm in set(plaqs)}
        for nm in set(plaqs):
            others = sorted((o for o in set(plaqs) if o != nm), key=lambda o: (-len(dflt[o]), o))
            prefer[nm] = tuple(p for o in others for p in dflt[o])
    hull = _hull_rows(ctx.codes, ctx.n_data)
    fresh = [max(int(r).bit_length() for r in hull) + 1]
    mark = ("_B", [], tuple(hull))
    ir = [mark]
    for f in ctx.factors:
        nm = f["name"]
        if nm.startswith("plaq"):
            ir += plaq_ir(ctx, nm, f["theta"], prefer.get(nm, ()))
        else:
            ir += ctx.term_ir(nm, f["theta"])
        ir.append(mark)
    ir, _n = _merge_blocks(ir, fresh)
    ir = _cx_cancel(ir)
    ir = _lin_runs(_gather(ir), ctx.n_data) if GATHER else _lin_runs(ir, ctx.n_data)
    return [g for g in ir if g[0] != "_B"]


def _gather(ir):
    """Move every CX that commutes (shares no wire with the gates it passes) up to a boundary marker next to it, so
    that the CX gates around each boundary form one run; a gate never crosses a marker."""
    marks = [i for i, g in enumerate(ir) if g[0] == "_B"]
    take = {}
    for n_, mi in enumerate(marks):
        lo = marks[n_ - 1] if n_ > 0 else -1
        hi = marks[n_ + 1] if n_ + 1 < len(marks) else len(ir)
        back, blocked = [], set()
        for k in range(mi - 1, lo, -1):
            g = ir[k]
            if g[0] == "cx" and not (set(g[1]) & blocked) and k not in take:
                back.append(k)
            else:
                blocked |= set(g[1])
        fwd, blocked = [], set()
        for k in range(mi + 1, hi):
            g = ir[k]
            if g[0] == "cx" and not (set(g[1]) & blocked) and k not in take:
                fwd.append(k)
            else:
                blocked |= set(g[1])
        for k in back:
            take[k] = (mi, 0)
        for k in fwd:
            take[k] = (mi, 1)
    out = []
    for i, g in enumerate(ir):
        if i in take:
            continue
        if g[0] == "_B":
            out += [ir[k] for k in sorted(k for k, v in take.items() if v == (i, 0))]
            out.append(g)
            out += [ir[k] for k in sorted(k for k, v in take.items() if v == (i, 1))]
        else:
            out.append(g)
    return out
