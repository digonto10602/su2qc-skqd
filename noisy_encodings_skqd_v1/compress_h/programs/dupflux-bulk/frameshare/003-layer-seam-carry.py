"""F3 frameshare, third move: the two-layer HPD unit with the coupling-basis carry across the layer seam.

SUMMARY: two HPD layers, each built as frameshare 002's carried hop run followed by termresynth 002's plaquette group with the diag blocks in its frames (diagfold 003's layer construction, copied verbatim), except that the last closing edge block of every interior vertex in layer 1's plaquette group is pushed by exact pass-through to the end of layer 1, removed there, and handed to layer 2's frameshare carry as a pending raw-frame single-label block, which merges it with the first opening block at that vertex in layer 2's hop run; then pp2.
WHY: the pushed block crosses only gates it commutes with exactly on every state (CX among its controls relabel its label, CX from a control to another wire, X on a control, diagonal gates and gates off its wires), and from the seam on it is frameshare 001/002's pending block (whole terms crossed only when they commute with it by simulation, merged blocks re-synthesised and checked as single-label operators), so the circuit is the ordered product of the two layers' factors on every valid state; every choice reads gate counts at fixed reference angles, so the gate list is one skeleton.
DISCOVERY: the last plaquette's closing edge blocks pass every later gate of their layer's tail structurally (2x3: plaq1 at (6,7,8|9) and (10,11,12|13), raw label 111, Ry(-+2pi/3)) and merge with layer 2's first openings (2x3: hop0 at v0, hop2 at v1, across the diag and the non-touching hop0/hop1); the seam saves 27 two-qubit gates at 2x3 (two concatenated diagfold-003 layers + pp2 1588 -> 1561, best 1627) and 54 at 2x4 (2658 -> 2604, best 2725).
DISCOVERY: inside a layer no hop closing block reaches the plaquettes: the terms that touch a vertex without an edge block and do not commute with its label-111 operator are 2x3 hop4 at v0, hop5 at v1 and 2x4 hop3, hop4 at v0, hop5 at v1, hop7 at v2, hop8 at v3 (plaq0 at v1 and plaq1 at v3 too), so the layer seam is the only carry left for one- and two-layer units.
DISCOVERY: CX-run re-synthesis on the valid affine hull (the 7 duplicated-flux copy equalities, propagated through CX/X and reset at every term seam) gains only 2 on the 2x3 HD layer after frameshare 002's 4-wire regrouping (652 -> 650): the copy relations are spent at hop seams.
"""
FAMILY = "frameshare"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["layer2:HPD"]
RULES = ["exp_conj_frame", "exp_xt_diag", "relphase_cancel", "ucr_comm_ctrl_phase", "perm_conj_diagonal",
         "zz_on_parity_wire", "exp_sum_commuting", "exp_agree_mulVec", "cx_involutive", "xorLinear_conj_flip",
         "compose_exact_on_invariant", "ccz_phase", "cx_comm_cx", "cx_comm_diagonal_of_indep", "kron_disjoint_comm",
         "perm_eq_of_fun_eq", "exact_on_span", "conj_merge", "conj_merge_through", "exp_comm_indep_angles",
         "cx_comm_flip_target", "diag_cx_invariant", "rzz_as_cx_rz_cx", "comm_on_invariant", "xt_comm_zd"]

import itertools

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


# ================================================================================================ termresynth 002
# compress_h/programs/dupflux-bulk/termresynth/002-plaq-junction.py, copied verbatim from its imports to its end
# (its build() is not used; the plaquettes, the edge-block merge, the CX cancel, gather and hull re-synthesis are).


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


# ================================================================================================ diagfold 002
# compress_h/programs/dupflux-bulk/diagfold/002-diag-in-plaq-frames.py, the diag section copied verbatim (block model,
# whole-term crossing, slides with commuting windows, optimal phase-polynomial synthesis, placement descent); only
# d_term is changed: its plaquettes are termresynth 002's (with the spare-copy preference of the plaquette group).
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
    """Term circuit of the tail: a plaquette is termresynth 002's plaq_ir with the group's spare-copy
    preference (so the diag blocks are placed in the frames that the junction steps keep)."""
    if name.startswith("plaq"):
        return plaq_ir(ctx, name, theta, _prefer(ctx).get(name, ()))
    return ctx.term_ir(name, theta)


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



# ================================================================================================ frameshare 002
def _frameshare():
    """compress_h/programs/dupflux-bulk/frameshare/002-diag-in-frames.py copied verbatim into a closure (it reuses
    module-level names of the code above); returns its functions."""

    # interior vertices: (flux wires, intertwiner wire) of the duplicated-flux register (src/h_circuits.py layout)
    VERT = {3: [([6, 7, 8], 9), ([10, 11, 12], 13)],
            4: [([6, 7, 8], 9), ([10, 11, 12], 13), ([14, 15, 16], 17), ([18, 19, 20], 21)]}
    REF_ANGLES = (0.37, 1.91)          # fixed reference angles for the structural commutation test (never the case's)
    TOL = 1e-9
    _CACHE = {}


    # ------------------------------------------------------------------ small dense simulator on a sub-register
    def _gmat(nm, p):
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


    def _apply(psi, wires, gates):
        ax = {w: i for i, w in enumerate(wires)}
        for nm, qs, p in gates:
            if nm == "gphase":
                psi = psi * np.exp(1j * p)
                continue
            if len(qs) == 1:
                a = ax[int(qs[0])]
                psi = np.moveaxis(np.tensordot(_gmat(nm, p), psi, axes=([1], [a])), 0, a)
                continue
            a, b = ax[int(qs[0])], ax[int(qs[1])]
            if nm == "cx":
                idx = [slice(None)] * psi.ndim
                idx[a] = 1
                sub = psi[tuple(idx)]
                psi = psi.copy()
                psi[tuple(idx)] = np.flip(sub, axis=b if b < a else b - 1)
            elif nm in ("cp", "cz"):
                ang = np.pi if nm == "cz" else p
                idx = [slice(None)] * psi.ndim
                idx[a] = 1
                idx[b] = 1
                psi = psi.copy()
                psi[tuple(idx)] = psi[tuple(idx)] * np.exp(1j * ang)
            elif nm == "rzz":
                psi = psi.copy()
                for x in (0, 1):
                    for y in (0, 1):
                        idx = [slice(None)] * psi.ndim
                        idx[a] = x
                        idx[b] = y
                        psi[tuple(idx)] = psi[tuple(idx)] * np.exp((-0.5j if x == y else 0.5j) * p)
            else:
                raise KeyError(nm)
        return psi


    def _wires(g):
        return [int(q) for q in g[1]]


    def _matrix(gates, wires):
        d = 2 ** len(wires)
        psi = np.eye(d, dtype=complex).reshape((2,) * len(wires) + (d,))
        return _apply(psi, wires, gates).reshape(d, d)


    def _apply_local(psi, W, V, G):
        ax = [W.index(w) for w in V]
        t = np.moveaxis(psi, ax, list(range(len(V))))
        sh = t.shape
        t = (G @ t.reshape(2 ** len(V), -1)).reshape(sh)
        return np.moveaxis(t, list(range(len(V))), ax)


    def _component(gates, V):
        """Gates of the wire-connected components that touch V (the other components commute with anything on V)."""
        par = {}

        def f(x):
            while par.setdefault(x, x) != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        for g in gates:
            qs = _wires(g)
            for q in qs:
                f(q)
            for q in qs[1:]:
                a, b = f(qs[0]), f(q)
                if a != b:
                    par[a] = b
        roots = {f(w) for w in V if w in par}
        sel = [g for g in gates if g[1] and f(int(g[1][0])) in roots]
        W = sorted({q for g in sel for q in _wires(g)} | set(V))
        return sel, W


    # ------------------------------------------------------------------ edge blocks
    def _find_edge_blocks(ir, flux, iw):
        """(so, eo, sc, ec): first and last block 'unitary iw, {ry iw | cx flux->iw}*, unitary iw', with only CX among the
        flux wires (folds) on flux+iw before the first / after the last one.  None if the term has no such pair."""
        V = set(flux) | {iw}

        def fold(g):
            return g[0] == "cx" and _wires(g)[0] in flux and _wires(g)[1] in flux

        def inner(g):
            q = _wires(g)
            if g[0] == "ry" and q == [iw]:
                return True
            if g[0] == "cx" and q[1] == iw and q[0] in flux:
                return True
            return not (set(q) & V)
        n = len(ir)
        i = 0
        while i < n:
            g = ir[i]
            if g[0] == "unitary" and _wires(g) == [iw]:
                break
            if set(_wires(g)) & V and not fold(g):
                return None
            i += 1
        if i >= n:
            return None
        j = i + 1
        while j < n and not (ir[j][0] == "unitary" and _wires(ir[j]) == [iw]):
            if not inner(ir[j]):
                return None
            j += 1
        if j >= n:
            return None
        k = n - 1
        while k >= 0:
            g = ir[k]
            if g[0] == "unitary" and _wires(g) == [iw]:
                break
            if set(_wires(g)) & V and not fold(g):
                return None
            k -= 1
        m = k - 1
        while m >= 0 and not (ir[m][0] == "unitary" and _wires(ir[m]) == [iw]):
            if not inner(ir[m]):
                return None
            m -= 1
        if m <= j:
            return None
        return i, j, m, k


    def _single_label(G, nflux):
        """G (2^(nflux+1) square, wires flux..., iw big-endian) -> (label bits, 2x2) if G is the identity except on one
        label of the flux bits, ('id', None) if G is the identity, else None."""
        d = 2 ** nflux
        blocks = []
        for L in range(d):
            rows = [2 * L, 2 * L + 1]
            blocks.append(G[np.ix_(rows, rows)])
        off = G.copy()
        for L in range(d):
            off[2 * L:2 * L + 2, 2 * L:2 * L + 2] = 0
        if np.abs(off).max() > TOL:
            return None
        nz = [L for L in range(d) if np.abs(blocks[L] - np.eye(2)).max() > TOL]
        if not nz:
            return ("id", None)
        if len(nz) > 1:
            return None
        L = nz[0]
        bits = [(L >> (nflux - 1 - k)) & 1 for k in range(nflux)]   # big-endian: flux[0] is the most significant
        return (tuple(bits), blocks[L])


    def _term_info(ctx, name):
        key = (ctx.Lx, name)
        if key in _CACHE:
            return _CACHE[key]
        ref = [ctx.term_ir(name, a) for a in REF_ANGLES]
        ir = ref[0]
        out = {}
        for vi, (flux, iw) in enumerate(VERT[ctx.Lx]):
            V = flux + [iw]
            touch = any(set(_wires(g)) & set(V) for g in ir)
            if not touch:
                continue
            eb = _find_edge_blocks(ir, flux, iw)
            rec = {"touch": True, "strip": None}
            if eb is not None:
                so, eo, sc, ec = eb
                on = [g for g in ir[:eo + 1] if set(_wires(g)) <= set(V)]
                fo = [g for g in ir[:so] if set(_wires(g)) <= set(V)]
                Go = _matrix(fo, V).conj().T @ _matrix(on, V)
                cl = [g for g in ir[sc:] if set(_wires(g)) <= set(V)]
                fc = [g for g in ir[ec + 1:] if set(_wires(g)) <= set(V)]
                Gc = _matrix(cl, V) @ _matrix(fc, V).conj().T
                so_, sc_ = _single_label(Go, len(flux)), _single_label(Gc, len(flux))
                if so_ is not None and sc_ is not None and so_[0] != "id" and sc_[0] != "id" and so_[0] == sc_[0]:
                    oi = [i for i in range(so, eo + 1) if set(_wires(ir[i])) & set(V)]
                    ci = [i for i in range(sc, ec + 1) if set(_wires(ir[i])) & set(V)]
                    rec["strip"] = {"open_idx": oi, "close_idx": ci, "label": so_[0], "Go": so_[1], "Gc": sc_[1],
                                    "Fo": _matrix(fo, V)}
            out[vi] = rec
        res = {"ref": ref, "v": out}
        _CACHE[key] = res
        return res


    def _commutes(ctx, name, vi, bits, U2):
        """Does the whole term commute with the single-label operator (bits, U2) on vertex vi, on every state?  Checked by
        simulation at the fixed reference angles on the wire components that touch the vertex."""
        key = ("comm", ctx.Lx, name, vi, bits, tuple(np.round(U2, 12).ravel()))
        if key in _CACHE:
            return _CACHE[key]
        flux, iw = VERT[ctx.Lx][vi]
        V = flux + [iw]
        G = _label_op(bits, U2, len(flux))
        ok = True
        rng = np.random.default_rng(20261203)
        for ir in _term_info(ctx, name)["ref"]:
            sel, W = _component(ir, V)
            if len(W) > 22:
                ok = False
                break
            psi = rng.normal(size=(2,) * len(W) + (2,)) + 1j * rng.normal(size=(2,) * len(W) + (2,))
            a1 = _apply(_apply_local(psi, W, V, G), W, sel)
            a2 = _apply_local(_apply(psi, W, sel), W, V, G)
            if np.abs(a1 - a2).max() > 1e-9:
                ok = False
                break
        _CACHE[key] = ok
        return ok


    def _label_op(bits, U2, nflux):
        G = np.eye(2 ** (nflux + 1), dtype=complex)
        L = 0
        for b in bits:
            L = 2 * L + b
        G[2 * L:2 * L + 2, 2 * L:2 * L + 2] = U2
        return G


    # ------------------------------------------------------------------ synthesis of one single-label operator
    def _ry(a):
        c, s = np.cos(a / 2), np.sin(a / 2)
        return np.array([[c, -s], [s, c]], complex)


    def _synth(flux, iw, bits, U2):
        """Gate list for 'U2 on iw when the flux bits equal `bits`, identity otherwise' (constant gates only)."""
        if np.abs(U2 - np.eye(2)).max() < TOL:
            return []
        out = []
        flips = [("x", [w], None) for w, b in zip(flux, bits) if b == 0]
        out += flips
        det = np.linalg.det(U2)
        ph = np.angle(det) / 2
        R = U2 * np.exp(-1j * ph)                      # SU(2) part
        if abs(np.angle(det)) > TOL:
            raise ValueError("non-SU(2) label operator")
        if np.abs(R + np.eye(2)).max() < TOL:
            # -1 on the label: phase pi * x0 x1 x2 (exact CCZ with 3 cp + 2 cx, Lean ccz_phase)
            a, b, c = flux[0], flux[1], flux[2]
            out += [("cp", [b, c], np.pi / 2), ("cx", [a, b], None), ("cp", [b, c], -np.pi / 2),
                    ("cx", [a, b], None), ("cp", [a, c], np.pi / 2)]
            return out + flips
        # R = Vm Ry(g) Vm^dag
        g = 2 * np.arctan2(R[1, 0].real, R[0, 0].real)
        Vm = None
        if np.abs(R - _ry(g)).max() < TOL:
            Vm = None
        else:
            w, Q = np.linalg.eig(R)
            o = np.argsort(np.angle(w))                # e^{-i g/2} first for g in (0, 2pi)
            Q = Q[:, o]
            g = -2 * np.angle(w[o[0]])
            S = np.array([[1, 1], [1j, -1j]], complex) / np.sqrt(2)
            Vm = Q @ S.conj().T
            if np.abs(Vm @ _ry(g) @ Vm.conj().T - R).max() > 1e-9:
                raise ValueError("conjugation failed")
        n = len(flux)
        th = {}
        Lsel = 0
        for b in [1] * n:
            Lsel = 2 * Lsel + b
        # multiplexed Ry, angle g on the all-ones label (after the X flips), 0 elsewhere; Walsh coefficients
        # alpha_m = (1/2^n) sum_L (-1)^{m.L} theta_L ; gray walk with one CX per step
        if Vm is not None:
            out.append(("unitary", [iw], Vm.conj().T))
        gray = [i ^ (i >> 1) for i in range(2 ** n)]
        for i, m in enumerate(gray):
            alpha = g * ((-1) ** bin(m & Lsel).count("1")) / 2 ** n
            out.append(("ry", [iw], float(alpha)))
            nxt = gray[(i + 1) % len(gray)]
            diff = m ^ nxt
            k = diff.bit_length() - 1                  # bit k of the mask, big-endian over flux
            out.append(("cx", [flux[n - 1 - k], iw], None))
        if Vm is not None:
            out.append(("unitary", [iw], Vm))
        return out + flips


    def _check_synth(flux, iw, bits, U2, gl):
        V = flux + [iw]
        M = _matrix(gl, V)
        return np.abs(M - _label_op(bits, U2, len(flux))).max() < 1e-9


    def _emit(flux, iw, bits, U2):
        gl = _synth(flux, iw, bits, U2)
        if not _check_synth(flux, iw, bits, U2, gl):
            raise ValueError("label-operator synthesis check failed")
        return gl


    # ------------------------------------------------------------------ build
    def _build(ctx, raw_kinds):
        """One placement.  For a term of kind in `raw_kinds` its edge blocks are re-emitted in the raw flux frame (the
        opening block just before the term, the closing block in its own chunk just after it); for the other kinds the
        blocks stay where the H3 circuit has them (folded frame).  A closing block's chunk is emptied when the next term
        at that vertex opens a block on the same label with only exactly commuting terms in between; that term's opening
        block then becomes one block for the product (raw: Go P before the term; folded: F (Go P) F^dag in place)."""
        verts = VERT[ctx.Lx]
        pend = [None] * len(verts)                     # (bits, 2x2 raw-frame Gc, chunk index) per vertex
        chunks = []
        for vi in sorted(_SEED):                       # frameshare 003: blocks carried in from the previous layer
            lab, Gs = _SEED[vi]
            chunks.append(_emit(verts[vi][0], verts[vi][1], lab, Gs))
            pend[vi] = (lab, Gs, len(chunks) - 1)
        for f in ctx.factors:
            name = f["name"]
            raw = f["kind"] in raw_kinds
            ir = ctx.term_ir(name, f["theta"])
            info = _term_info(ctx, name)
            role, newopen, before = {}, {}, []
            for vi, rec in info["v"].items():
                st = rec["strip"]
                if st is None:
                    if pend[vi] is not None and not _commutes(ctx, name, vi, pend[vi][0], pend[vi][1]):
                        pend[vi] = None                # the closing block stays where it is
                    continue
                flux, iw = verts[vi]
                for i in st["open_idx"]:
                    role[i] = ("o", vi)
                for i in st["close_idx"]:
                    role[i] = ("c", vi)
                P = None
                if pend[vi] is not None and pend[vi][0] == st["label"]:
                    P = pend[vi][1]
                    chunks[pend[vi][2]] = []
                pend[vi] = None
                if raw:
                    before.extend(_emit(flux, iw, st["label"], st["Go"] if P is None else st["Go"] @ P))
                    newopen[vi] = []
                elif P is not None:
                    W = _label_op(st["label"], st["Go"] @ P, len(flux))
                    Fm = st["Fo"]
                    sl = _single_label(Fm @ W @ Fm.conj().T, len(flux))
                    if sl is None:
                        raise ValueError("merged block is not single-label")
                    newopen[vi] = [] if sl[0] == "id" else _emit(flux, iw, sl[0], sl[1])
            chunks.append(before)
            cur, done_o, cidx = [], set(), {}
            for i, g in enumerate(ir):
                r = role.get(i)
                if r is None:
                    cur.append(g)
                elif r[0] == "o":
                    vi = r[1]
                    if vi in newopen:
                        if vi not in done_o:
                            cur.extend(newopen[vi])
                            done_o.add(vi)
                    else:
                        cur.append(g)
                elif raw:
                    cidx.setdefault(r[1], None)
                else:
                    vi = r[1]
                    if vi not in cidx:
                        chunks.append(cur)
                        chunks.append([])
                        cidx[vi] = len(chunks) - 1
                        cur = []
                    chunks[cidx[vi]].append(g)
            if name == "diag":
                cur = [("dbeg", [], None)] + cur + [("dend", [], None)]
            chunks.append(cur)
            for vi in sorted(cidx):
                st = info["v"][vi]["strip"]
                if raw:
                    flux, iw = verts[vi]
                    chunks.append(_emit(flux, iw, st["label"], st["Gc"]))
                    cidx[vi] = len(chunks) - 1
                pend[vi] = (st["label"], st["Gc"], cidx[vi])
        return [(nm, list(qs), p) for ch in chunks for nm, qs, p in ch]


    # ------------------------------------------------------------------ diag terms placed in the neighbours' parity frames
    _DIAGG = {"p", "rz", "cp", "cz", "rzz", "s", "sdg"}


    def _is_diag(g):
        if g[0] in _DIAGG:
            return True
        if g[0] == "unitary":
            M = np.asarray(g[2])
            return abs(M[0, 1]) < 1e-14 and abs(M[1, 0]) < 1e-14
        return False


    def _bits(m):
        return [i for i in range(m.bit_length()) if (m >> i) & 1]


    def _diag_terms(gates):
        """Phase polynomial of a CX/X/diagonal gate list: ({mask: angle}, global phase) with
        U |x> = e^{i gph} prod_m e^{i angle_m [m.x]} |x>; None if the list is not diagonal overall."""
        mask, const = {}, {}
        terms, gph = {}, 0.0

        def wm(w):
            return mask.setdefault(w, 1 << w), const.setdefault(w, 0)

        def add(m, k, a):
            nonlocal gph
            if k:                                       # [m.x xor 1] = 1 - [m.x]
                gph += a
                a = -a
            terms[m] = terms.get(m, 0.0) + a
        for nm, qs, p in gates:
            qs = [int(q) for q in qs]
            if nm == "gphase":
                gph += p
            elif nm == "cx":
                (mc, kc), (mt, kt) = wm(qs[0]), wm(qs[1])
                mask[qs[1]], const[qs[1]] = mt ^ mc, kt ^ kc
            elif nm == "x":
                m, k = wm(qs[0])
                const[qs[0]] = k ^ 1
            elif nm == "p":
                m, k = wm(qs[0])
                add(m, k, p)
            elif nm == "rz":
                m, k = wm(qs[0])
                gph -= p / 2
                add(m, k, p)
            elif nm in ("cp", "cz"):
                a = np.pi if nm == "cz" else p
                (ma, ka), (mb, kb) = wm(qs[0]), wm(qs[1])
                add(ma, ka, a / 2)
                add(mb, kb, a / 2)
                add(ma ^ mb, ka ^ kb, -a / 2)
            elif nm == "rzz":
                (ma, ka), (mb, kb) = wm(qs[0]), wm(qs[1])
                gph -= p / 2
                add(ma ^ mb, ka ^ kb, p)
            else:
                return None
        for w in mask:
            if mask[w] != 1 << w or const[w]:
                return None
        return terms, gph


    def _cross(g, m, k):
        """Move the phase e^{i a [m.x xor k]} across gate g (either direction): new (m, k), or None if it cannot."""
        nm, qs = g[0], [int(q) for q in g[1]]
        if not qs or nm == "gphase":
            return m, k
        if not any((m >> q) & 1 for q in qs):
            return m, k
        if nm == "cx":
            c, t = qs
            return (m ^ (1 << c), k) if (m >> t) & 1 else (m, k)
        if nm == "x":
            return m, k ^ 1
        if _is_diag(g):
            return m, k
        return None


    def _term_cost(m):
        n = bin(m).count("1")
        return 0 if n == 1 else (1 if n == 2 else 2 * (n - 1))


    def _term_gates(m, k, a):
        out = []
        if k:
            out.append(("gphase", [], a))
            a = -a
        ws = _bits(m)
        if len(ws) == 1:
            out.append(("p", [ws[0]], a))
        elif len(ws) == 2:
            out += [("rzz", [ws[0], ws[1]], a), ("gphase", [], a / 2)]      # e^{i a [x0 xor x1]} = e^{i a/2} rzz(a)
        else:
            t = ws[-1]
            fold = [("cx", [w, t], None) for w in ws[:-1]]
            out += fold + [("p", [t], a)] + fold[::-1]
        return out


    def _scan(plain, pos, m, step):
        """Candidates (cost, distance, position, mask, const) reachable from `pos` in direction step (-1 / +1)."""
        out = []
        mm, kk = m, 0
        g = pos - 1 if step < 0 else pos
        while 0 <= g < len(plain):
            r = _cross(plain[g], mm, kk)
            if r is None:
                break
            mm, kk = r
            at = g if step < 0 else g + 1
            out.append((_term_cost(mm), abs(at - pos), at, mm, kk))
            g += step
        return out


    def _place_diag(gl, use):
        """gl: gate list with ('dbeg'/'dend') markers around each diag factor.  For every diag factor, the terms of its
        phase polynomial whose component (wire-connected 2q part of the H3 diag) is in `use` are moved to the cheapest
        point reachable by exact crossings (CX relabels the mask, X flips its constant, diagonal gates and gates off the
        mask's wires commute), searching backward and forward from the diag's position; the other components keep their
        H3 gates.  Returns (new gate list, number of diag factors)."""
        plain, diags, i = [], [], 0
        while i < len(gl):
            if gl[i][0] == "dbeg":
                j = i + 1
                while gl[j][0] != "dend":
                    j += 1
                diags.append((len(plain), gl[i + 1:j]))
                i = j + 1
                continue
            plain.append(gl[i])
            i += 1
        ins = {}
        for di, (pos, dg) in enumerate(diags):
            comps = _components2q(dg)
            keep = []
            moved = []
            for ci, cg in enumerate(comps):
                if (di, ci) in use:
                    moved.append(cg)
                else:
                    keep += cg
            res = _diag_terms([g for cg in moved for g in cg]) if moved else ({}, 0.0)
            if res is None:
                raise ValueError("diag component is not a phase polynomial")
            terms, gph = res
            here = list(keep) + [("gphase", [], gph)]
            for m in sorted(terms):
                a = terms[m]
                if bin(m).count("1") == 1:
                    here += _term_gates(m, 0, a)
                    continue
                cands = [(_term_cost(m), 0, pos, m, 0)] + _scan(plain, pos, m, -1) + _scan(plain, pos, m, 1)
                _, _, at, mm, kk = min(cands)
                if at == pos:
                    here += _term_gates(mm, kk, a)
                else:
                    ins.setdefault(at, []).extend(_term_gates(mm, kk, a))
            ins.setdefault(pos, []).extend(here)
        out = []
        for g in range(len(plain) + 1):
            out += ins.get(g, [])
            if g < len(plain):
                out.append(plain[g])
        return out, [len(_components2q(dg)) for _, dg in diags]


    def _components2q(dg):
        """Wire-connected components of a diag gate list (one-qubit-only wires form their own components)."""
        par = {}

        def f(x):
            while par.setdefault(x, x) != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        for nm, qs, _ in dg:
            qs = [int(q) for q in qs]
            for q in qs:
                f(q)
            for q in qs[1:]:
                a, b = f(qs[0]), f(q)
                if a != b:
                    par[a] = b
        groups, order = {}, []
        for g in dg:
            qs = [int(q) for q in g[1]]
            r = f(qs[0]) if qs else None
            if r not in groups:
                groups[r] = []
                order.append(r)
            groups[r].append(g)
        return [groups[r] for r in order]


    # ------------------------------------------------------------------ CX blocks regrouped across commuting gates
    _DIAG_CX = {"rz", "p", "cp", "cz", "rzz", "gphase", "s", "sdg"}


    def _comm_cx(g, c, t):
        nm, qs = g[0], [int(q) for q in g[1]]
        if c not in qs and t not in qs:
            return True                                      # disjoint
        if nm in _DIAG_CX and t not in qs:
            return True                                      # diagonal off the target
        if nm == "cx":
            return qs[0] != t and qs[1] != c                 # shared control / shared target / disjoint
        if nm in ("x", "rx") and qs == [t]:
            return True                                      # X-type on the target
        return False


    def _comm(g, h):
        if h[0] == "cx":
            return _comm_cx(g, int(h[1][0]), int(h[1][1]))
        if g[0] == "cx":
            return _comm_cx(h, int(g[1][0]), int(g[1][1]))
        if not {int(q) for q in g[1]} & {int(q) for q in h[1]}:
            return True
        return g[0] in _DIAG_CX and h[0] in _DIAG_CX


    _GL = {}


    def _gl_table(n):
        """Breadth-first table of GL(n, 2) under CX generators (optimal CNOT count), n <= 4."""
        if n in _GL:
            return _GL[n]
        start = tuple(1 << i for i in range(n))
        prev = {start: None}
        frontier = [start]
        while frontier:
            nxt = []
            for s in frontier:
                for c in range(n):
                    for t in range(n):
                        if c != t:
                            r = list(s)
                            r[t] ^= r[c]
                            r = tuple(r)
                            if r not in prev:
                                prev[r] = (s, (c, t))
                                nxt.append(r)
            frontier = nxt
        _GL[n] = prev
        return prev


    def _cx_opt(run, qs):
        n = len(qs)
        pos = {q: i for i, q in enumerate(qs)}
        s = [1 << i for i in range(n)]
        for _nm, (c, t), _p in run:
            s[pos[int(t)]] ^= s[pos[int(c)]]
        s = tuple(s)
        tab = _gl_table(n)
        ops = []
        while tab[s] is not None:
            s0, op = tab[s]
            ops.append(op)
            s = s0
        new = [("cx", [qs[c], qs[t]], None) for c, t in reversed(ops)]
        # exhaustive check that both lists are the same relabelling of the 2^n labels (perm_eq_of_fun_eq)
        for x in range(1 << n):
            a = b = x
            for _nm, (c, t), _p in run:
                a ^= ((a >> pos[int(c)]) & 1) << pos[int(t)]
            for _nm, (c, t), _p in new:
                b ^= ((b >> pos[c]) & 1) << pos[t]
            if a != b:
                raise AssertionError("CX block resynthesis changed the permutation")
        return new


    def _regroup_cx(gates, maxw=4):
        """Collect CX gates into blocks of at most `maxw` wires, moving every other gate that commutes with the whole
        block (pp2's rules) in front of it and keeping the rest behind it; each block is replaced by an optimal CNOT
        circuit for its linear map when that is shorter."""
        out, B, before, after = [], [], [], []

        def flush():
            nonlocal B, before, after
            if len(B) >= 2:
                qs = sorted({int(q) for g in B for q in g[1]})
                nb = _cx_opt(B, qs)
                if len(nb) < len(B):
                    B = nb
            out.extend(before)
            out.extend(B)
            out.extend(after)
            B, before, after = [], [], []
        for g in gates:
            if g[0] == "cx":
                wq = {int(q) for q in g[1]} | {int(q) for h in B for q in h[1]}
                if all(_comm(g, a) for a in after) and len(wq) <= maxw:
                    B.append(g)
                else:
                    flush()
                    B = [g]
                continue
            if B and all(_comm(g, h) for h in B) and all(_comm(g, a) for a in after):
                before.append(g)
            elif B:
                after.append(g)
            else:
                out.append(g)
        flush()
        return out


    # ------------------------------------------------------------------ finish and choice
    VARIANTS = ((), ("hop",), ("plaq",), ("hop", "plaq"))
    _ONE_Q = {"x", "h", "s", "sdg", "p", "rz", "ry", "rx", "unitary"}
    _TWO_Q = {"cx", "cz", "cp", "rzz"}


    def _key(ir):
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


    def _finish(ctx, g):
        pp = ctx.c2x4.peephole
        g, _ = pp.optimise(g)
        g, _ = pp.resynth_cx_runs(g)
        g, _ = pp.optimise(g)
        for _ in range(3):
            h = _regroup_cx(g)
            h, _ = pp.optimise(h)
            h, _ = pp.resynth_cx_runs(h)
            h, _ = pp.optimise(h)
            if _key(h) >= _key(g):
                break
            g = h
        return g


    def _strip(gl):
        return [g for g in gl if g[0] not in ("dbeg", "dend")]


    def _comps_2q(gl):
        """(diag index, component index) of every diag component that holds a two-qubit gate."""
        out, di, i = [], 0, 0
        while i < len(gl):
            if gl[i][0] == "dbeg":
                j = i + 1
                while gl[j][0] != "dend":
                    j += 1
                for ci, cg in enumerate(_components2q(gl[i + 1:j])):
                    if any(g[0] in _TWO_Q for g in cg):
                        out.append((di, ci))
                di += 1
                i = j
            i += 1
        return out


    def _pp2(ctx, g):
        pp = ctx.c2x4.peephole
        g, _ = pp.optimise(g)
        g, _ = pp.resynth_cx_runs(g)
        g, _ = pp.optimise(g)
        return g


    def build(ctx):
        """Every carry placement of 001, each with the diag components moved into the neighbours' frames (all of them,
        then one coordinate-descent sweep per component on the pp2 key); the best few are finished with pp2 + CX-block
        regrouping and the lowest (n_2q, 2q depth, n_1q) wins.  Gate counts do not depend on the angles, so every choice
        and therefore the gate list are the same at every angle set."""
        cands = []
        for raw_kinds in VARIANTS:
            gl = _build(ctx, raw_kinds)
            cands.append((_key(_pp2(ctx, _strip(gl))), _strip(gl)))
            comps = _comps_2q(gl)
            if comps:
                use = set(comps)
                g = _place_diag(gl, use)[0]
                cur = (_key(_pp2(ctx, g)), g)
                for dc in comps:
                    trial = use ^ {dc}
                    g2 = _place_diag(gl, trial)[0]
                    k2 = _key(_pp2(ctx, g2))
                    if k2 < cur[0]:
                        cur, use = (k2, g2), trial
                cands.append(cur)
        cands.sort(key=lambda c: c[0])
        best = None
        for _k, g in cands[:3]:
            g = _finish(ctx, g)
            k = _key(g)
            if best is None or k < best[0]:
                best = (k, g)
        return best[1]

    return {"build": build, "_build": _build, "_strip": _strip, "_finish": _finish, "_pp2": _pp2,
            "_key": _key, "VARIANTS": VARIANTS}


# ================================================================================================ the HPD layer
class _Sub:
    """The case context restricted to a contiguous sub-run of its factors (same lattice, codes, term circuits)."""

    def __init__(self, ctx, idx, tag):
        self._ctx = ctx
        self.Lx, self.n_data, self.codes, self.c2x4 = ctx.Lx, ctx.n_data, ctx.codes, ctx.c2x4
        self.factors = [dict(ctx.factors[i]) for i in idx]
        self.segment = (str(ctx.segment), tag)

    def term_ir(self, name, theta):
        return self._ctx.term_ir(name, theta)

    def term_matrix(self, name, twoB):
        return self._ctx.term_matrix(name, twoB)

    def valid_codes(self, twoB):
        return self._ctx.valid_codes(twoB)


_PREF = {}
_FS = {}


def _prefer(ctx):
    """termresynth 002's spare-copy preference of the plaquette group (its build(), verbatim logic)."""
    plaqs = [f["name"] for f in ctx.factors if f["name"].startswith("plaq")]
    key = (ctx.Lx, tuple(plaqs))
    if key in _PREF:
        return _PREF[key]
    prefer = {}
    if len(set(plaqs)) >= 2:
        dflt = {nm: (_plan(ctx, nm) or (None,) * 9)[4] or [] for nm in sorted(set(plaqs))}
        for nm in sorted(set(plaqs)):
            others = sorted((o for o in set(plaqs) if o != nm), key=lambda o: (-len(dflt[o]), o))
            prefer[nm] = tuple(p for o in others for p in dflt[o])
    _PREF[key] = prefer
    return prefer


def _hops(sub):
    """frameshare 002's circuit of the hop run: its build() selection for a run without diag (every carry variant
    pp2-scored, the best three finished, the lowest key kept; gate counts only), done once per run and then the
    winning variant re-emitted with the same finish at the case's angles."""
    if "fs" not in _FS:
        _FS["fs"] = _frameshare()
    fs = _FS["fs"]
    if any(f["name"] == "diag" for f in sub.factors):
        raise ValueError("the hop run holds no diag")
    key = (sub.Lx, tuple(f["name"] for f in sub.factors))
    if key not in _FS:
        cands = []
        for rk in fs["VARIANTS"]:
            gl = fs["_strip"](fs["_build"](sub, rk))
            cands.append((fs["_key"](fs["_pp2"](sub, gl)), rk, gl))
        cands.sort(key=lambda c: c[0])
        best = None
        for _k, rk, gl in cands[:3]:
            k = fs["_key"](fs["_finish"](sub, gl))
            if best is None or k < best[0]:
                best = (k, rk)
        _FS[key] = best[1]
    return fs["_finish"](sub, fs["_strip"](fs["_build"](sub, _FS[key])))


def _tail(sub):
    """Plaquettes (termresynth 002) with the diag blocks placed in their frames (diagfold 002), boundary markers between
    the factors, then termresynth 002's junction steps."""
    place = d_select(sub)
    thetas = [f["theta"] for f in sub.factors]
    terms = [d_term(sub, f["name"], f["theta"]) if f["name"] != "diag" else None for f in sub.factors]
    nf = len(sub.factors)
    at, ins = {}, {}
    for (j, k), (b, pos, ws, T) in sorted(place.items()):
        g = d_emit_fn(ws, T, thetas[j])
        d_check_fn(ws, T, g, thetas[j])
        if pos < 0:
            at.setdefault(b, []).append(g)
        else:
            ins.setdefault((b, pos), []).append(g)
    hull = _hull_rows(sub.codes, sub.n_data)
    fresh = [max(int(r).bit_length() for r in hull) + 1]
    mark = ("_B", [], tuple(hull))
    ir = [mark]
    for b in range(nf + 1):
        for g in at.get(b, []):
            ir += g
        if b == nf:
            break
        if sub.factors[b]["name"] == "diag":
            ir += d_emit_singles(sub, thetas[b])
            ir.append(mark)
            continue
        tg = terms[b]
        for i in range(len(tg) + 1):
            for g in ins.get((b, i), []):
                ir += g
            if i < len(tg):
                ir.append(tg[i])
        ir.append(mark)
    ir, _n = _merge_blocks(ir, fresh)
    ir = _cx_cancel(ir)
    ir = _lin_runs(_gather(ir), sub.n_data)
    return [g for g in ir if g[0] != "_B"]



# ================================================================================================ frameshare 003
# The two-layer HPD unit: layer 1 and layer 2 are each the HPD layer above (frameshare 002 hops, termresynth 002
# plaquette group with the diag blocks in its frames), except that at the layer seam the last closing edge block of
# every interior vertex in layer 1's tail is not emitted there: it is pushed to the end of layer 1 (exact
# pass-through of the gates after it: CX among its controls relabel the label, CX from a control to another wire,
# X on a control and diagonal gates off its target commute), and handed to layer 2's frameshare carry as a pending
# raw-frame block, where it merges with the first opening block at that vertex (frameshare 001 carry rule).
VERTS = {3: [((6, 7, 8), 9), ((10, 11, 12), 13)],
         4: [((6, 7, 8), 9), ((10, 11, 12), 13), ((14, 15, 16), 17), ((18, 19, 20), 21)]}
_SEED = {}


def _cut_closing(ir, Lx, fresh):
    """Remove from the tail `ir` (markers included) the last edge block of every interior vertex whose target is the
    intertwiner wire and whose controls are the vertex's flux wires, if every later gate lets it pass; returns
    (new ir, {vertex: (raw label bits in flux order, 2x2)})."""
    seed = {}
    for vi, (flux, iw) in enumerate(VERTS[Lx]):
        last = None
        for i in range(len(ir)):
            b = _block_at(ir, i)
            if b is not None and b[1] == iw:
                last = (i, b)
        if last is None:
            continue
        i, (end, q, ctl, V) = last
        if tuple(ctl) != tuple(sorted(flux)):
            continue
        T = (np.eye(3, dtype=np.int64), np.zeros(3, np.int64))
        for g in ir[end:]:
            T = _pass_through(g, q, ctl, T)
            if T is None:
                break
        if T is None:
            continue
        A, b = T
        Vc = {}
        for L in range(8):
            cur = np.array([(L >> k) & 1 for k in range(3)], np.int64)
            o = (A @ cur + b) % 2
            Vc[L] = V[int(sum(int(o[k]) << k for k in range(3)))]
        bad = [L for L in range(8) if not np.allclose(Vc[L], np.eye(2), atol=1e-12)]
        if len(bad) != 1 or abs(np.linalg.det(Vc[bad[0]]) - 1.0) > 1e-12:
            continue
        L = bad[0]
        bits = tuple((L >> ctl.index(w)) & 1 for w in flux)
        mid = []
        for g in ir[end:]:
            if g[0] == "_B":
                R = list(g[2])
                R[q] = 1 << fresh[0]
                fresh[0] += 1
                g = ("_B", [], tuple(R))
            mid.append(g)
        ir = ir[:i] + mid
        seed[vi] = (bits, np.array(Vc[L], complex))
    return ir, seed


def _tail_cut(sub):
    """_tail with the seam cut: the same assembly, then _cut_closing before the junction steps."""
    place = d_select(sub)
    thetas = [f["theta"] for f in sub.factors]
    terms = [d_term(sub, f["name"], f["theta"]) if f["name"] != "diag" else None for f in sub.factors]
    nf = len(sub.factors)
    at, ins = {}, {}
    for (j, k), (b, pos, ws, T) in sorted(place.items()):
        g = d_emit_fn(ws, T, thetas[j])
        d_check_fn(ws, T, g, thetas[j])
        if pos < 0:
            at.setdefault(b, []).append(g)
        else:
            ins.setdefault((b, pos), []).append(g)
    hull = _hull_rows(sub.codes, sub.n_data)
    fresh = [max(int(r).bit_length() for r in hull) + 1]
    mark = ("_B", [], tuple(hull))
    ir = [mark]
    for b in range(nf + 1):
        for g in at.get(b, []):
            ir += g
        if b == nf:
            break
        if sub.factors[b]["name"] == "diag":
            ir += d_emit_singles(sub, thetas[b])
            ir.append(mark)
            continue
        tg = terms[b]
        for i in range(len(tg) + 1):
            for g in ins.get((b, i), []):
                ir += g
            if i < len(tg):
                ir.append(tg[i])
        ir.append(mark)
    ir, seed = _cut_closing(ir, sub.Lx, fresh)
    ir, _n = _merge_blocks(ir, fresh)
    ir = _cx_cancel(ir)
    ir = _lin_runs(_gather(ir), sub.n_data)
    return [g for g in ir if g[0] != "_B"], seed


def _hops_seeded(sub, seed):
    """frameshare 002's hop run (variant chosen by gate counts as in _hops) with the carried-in blocks pending."""
    if "fs" not in _FS:
        _FS["fs"] = _frameshare()
    fs = _FS["fs"]
    key = ("seed", sub.Lx, tuple(f["name"] for f in sub.factors), tuple(sorted(seed)))
    _SEED.clear()
    _SEED.update(seed)
    try:
        if key not in _FS:
            cands = []
            for rk in fs["VARIANTS"]:
                gl = fs["_strip"](fs["_build"](sub, rk))
                cands.append((fs["_key"](fs["_pp2"](sub, gl)), rk, gl))
            cands.sort(key=lambda c: c[0])
            best = None
            for _k, rk, gl in cands[:3]:
                k = fs["_key"](fs["_finish"](sub, gl))
                if best is None or k < best[0]:
                    best = (k, rk)
            _FS[key] = best[1]
        out = fs["_finish"](sub, fs["_strip"](fs["_build"](sub, _FS[key])))
    finally:
        _SEED.clear()
    return out


def _nhops(F, lo, hi):
    nh = lo
    while nh < hi and F[nh]["name"].startswith("hop"):
        nh += 1
    return nh


def build(ctx):
    F = ctx.factors
    n = len(F) // 2
    names = [f["name"] for f in F]
    if len(F) != 2 * n or names[:n] != names[n:] or names[n - 1] != "diag" or not any(
            nm.startswith("plaq") for nm in names[:n]):
        raise ValueError(f"segment {ctx.segment!r} is not two HPD layers")
    h1 = _nhops(F, 0, n)
    h2 = _nhops(F, n, 2 * n)
    if h1 == 0 or h2 - n != h1 or any(F[i]["name"].startswith("hop") for i in range(h1, n)):
        raise ValueError(f"segment {ctx.segment!r} is not two HPD layers")
    hops1 = _hops(_Sub(ctx, list(range(h1)), "hops"))
    tail1, seed = _tail_cut(_Sub(ctx, list(range(h1, n)), "tail"))
    hops2 = _hops_seeded(_Sub(ctx, list(range(n, h2)), "hops"), seed)
    tail2 = _tail(_Sub(ctx, list(range(h2, 2 * n)), "tail"))
    return d_finish(ctx, hops1 + tail1 + hops2 + tail2)
