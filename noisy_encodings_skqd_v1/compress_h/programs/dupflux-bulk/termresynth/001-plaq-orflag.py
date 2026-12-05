"""F5 termresynth, first move: plaquettes with exact dark indicators, one OR'd dark flag and the CCZ signs moved into the rotation.

SUMMARY: re-synthesise every plaquette term from the H3 circuit's corner frames and ladder: replace the per-corner flags g = third AND q by exact dark indicators d = (third XOR x) AND q (one in-place CX + one Margolus relative-phase Toffoli per interior corner), either OR them into one flag G (relative-phase OR tree; spare wires obtained by clearing a duplicated link copy outside the plaquette with one CX, also used instead of 2-CX in-frame clears) and rotate with a multiplexor over (x, G), or rotate with a multiplexor over (x, d); move each CCZ sign correction of the frame into the rotation as a relative-phase Toffoli flip of the target around the parity walk (3 CX instead of 5); Walsh support and walk re-solved on the theta-free table (exhaustive for 4 controls, MILP for 5, LP above); the variant with the lowest (n_2q, 2q depth, n_1q) is kept.
WHY: the frame F (H3's without its flags and CCZ blocks) maps the plaquette generator to X_t (x) diag(s Phi) on the occupied strings, where the sign s = (-1)^((NOT x) AND third) of each removed CCZ is restored exactly by flipping t with that bit inside the diagonal walk, Phi is a function of the multiplexor's controls on every occupied string (checked at build), the flag computation C and the flips are permutations times phases diagonal on wires other than t, so they cancel against their inverses and F^-1 C^-1 M C F = exp(-i theta h) on every valid state; a cleared link copy is restored by the same CX because the plaquette never changes that link.
DISCOVERY: in the duplicated-flux plaquette frame every interior corner has its dark state at (x, third, q) = (0, 1, 1) and never occupies (1, 0, 1), so the dark indicator is the 2-literal AND (third XOR x) AND q, and the frame table is Phi = Phi_nd(x) [no corner dark] with Phi_nd a function of the 3 independent x bits only (2x4 plaq1: 1/4, +-1/8, -1/16); dark corners co-occur (2x4 plaq1: 432 / 90 / 12 / 1 of 1183 occupied pairs have 1 / 2 / 3 / 4 dark corners), so the flag must be an OR, not a parity.
DISCOVERY: with one OR'd dark flag the 2x4 plaq1 multiplexor needs 4 controls and a 16-CX walk instead of 7 controls and a 92-CX walk; the flag costs 25 CX per side (4 folds, 4 Margolus, OR tree 3 + 6) plus 1 CX per spare wire; together with the CCZ move below, 2x4 plaq1 goes from 201 to 146 two-qubit gates.
DISCOVERY: a CCZ sign correction in a plaquette frame, (-1)^(p_a (NOT x) third) conjugating the generator, equals flipping the multiplexor target by (NOT x) AND third around the diagonal parity walk, which a relative-phase Toffoli does with 3 CX per side instead of 5.
"""
FAMILY = "termresynth"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:*", "group:plaqs"]
RULES = ["exp_conj_frame", "exp_xt_diag", "relphase_cancel", "ucr_comm_ctrl_phase", "perm_conj_diagonal",
         "zz_on_parity_wire", "exp_sum_commuting", "exp_agree_mulVec", "cx_involutive", "xorLinear_conj_flip",
         "compose_exact_on_invariant", "ccz_phase"]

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


def build(ctx):
    ir = []
    for f in ctx.factors:
        if f["name"].startswith("plaq"):
            ir += plaq_ir(ctx, f["name"], f["theta"])
        else:
            ir += ctx.term_ir(f["name"], f["theta"])
    return ir
