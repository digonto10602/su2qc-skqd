"""F2 diagfold, fifth move: fold one-qubit gates through their wire's frames and constant conjugations.

SUMMARY: a pass on the best circuit of each case that changes only one-qubit gates: (1) inside each wire's commuting frame (a maximal stretch of gates that all act on the wire as Z-type -- cx control, cz, cp, rzz, p, rz, s, sdg, diagonal unitary --, X-type -- cx target, x, rx, X-type unitary -- or Y-type -- ry, Y-type unitary, each recognised up to a global phase) all one-qubit members are multiplied into one rotation about the frame's axis, and (2) every maximal run of consecutive one-qubit gates on one wire is rewritten as its constant part times its rotations pulled through the constants (h p(t) h -> rx(t), x ry(t) x -> ry(-t), identity unitaries dropped), adjacent same-axis rotations merged, when every pulled-through axis is a coordinate axis and the run gets shorter; every removed gate leaves a gphase(0) in its list slot and the phases go to one closing gphase, so no other gate changes its list index.
WHY: one-qubit gates in one frame of a wire commute with every gate of that frame (kron_disjoint_comm on other wires, the frame's common axis on the wire), so their product is one rotation about that axis with the affine sum of their angles; a rotation conjugated by a constant unitary is the rotation about the conjugated axis (exp_conj_frame, ht_xt_ht / exp_xt_diag, z_ry_z, xt_zd_anticomm), so a run equals constant times rotations whose angles are signed copies of the input angles; all choices read gate names, wires and the constant unitaries only (one skeleton), and each rewritten run or frame is checked against the product of the gates it replaces before emission.
DISCOVERY: the best duplicated-flux circuits still hold one-qubit slack at unchanged n_2q and depth, mostly constant unitaries that are the identity up to phase (1-3 per hop, 37 in the 2x3 two-layer HPD case) and constant Y-type unitaries next to an ry (24 there); n_1q falls on 21 of 26 2x3 and 24 of 35 2x4 cases (2x3 two-layer HPD 1540 -> 1435, 2x4 two-layer HPD 2634 -> 2488), never on the plaquette-only cases.
DISCOVERY: the many p h p runs on the cb1-hop flag wires (5 per 2x3 hop4) are the relative-phase Toffolis' T gates; with the p angles treated as free parameters (as the no-angle-branching rule requires) the run is an Euler-type product of 3 gates and cannot be shortened; it would fold to one constant unitary only if the pass could know structurally that those angles are constant.
"""
FAMILY = "diagfold"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "exp_conj_frame", "ht_xt_ht", "ht_mul_ht", "exp_xt_diag", "z_ry_z", "xt_zd_anticomm",
         "xt_mul_xt", "zd_mul_zd", "cx_comm_lincomb_flip_target", "cx_comm_diagonal_of_indep"]

import cmath
import math

import numpy as np

TOL = 1e-12
CHECK_TOL = 1e-9
ROT = ("p", "rz", "rx", "ry")
CONST = ("h", "x", "s", "sdg", "unitary")
I2 = np.eye(2, dtype=complex)
PX = np.array([[0, 1], [1, 0]], dtype=complex)
PY = np.array([[0, -1j], [1j, 0]], dtype=complex)
PZ = np.array([[1, 0], [0, -1]], dtype=complex)
PAULI = {"x": PX, "y": PY, "z": PZ}
HM = np.array([[1, 1], [1, -1]], dtype=complex) / math.sqrt(2.0)
AXIS_OF = {"rx": "x", "ry": "y", "rz": "z", "p": "z"}
NAME_OF = {"x": "rx", "y": "ry", "z": "rz"}


def _rot(axis, t):
    return math.cos(t / 2) * I2 - 1j * math.sin(t / 2) * PAULI[axis]


def _const_matrix(g):
    nm = g[0]
    if nm == "h":
        return HM
    if nm == "x":
        return PX
    if nm == "s":
        return np.diag([1, 1j]).astype(complex)
    if nm == "sdg":
        return np.diag([1, -1j]).astype(complex)
    return np.asarray(g[2], dtype=complex).reshape(2, 2)


def _gate_matrix(g):
    nm, _, t = g
    if nm in CONST:
        return _const_matrix(g)
    if nm == "p":
        return np.diag([1, cmath.exp(1j * float(t))])
    return _rot(AXIS_OF[nm], float(t))


def _is_1q(g):
    return len(g[1]) == 1 and (g[0] in ROT or g[0] in CONST) and (g[0] != "unitary" or np.size(g[2]) == 4)


def _as_axis_rotation(M):
    """M = e^{i d} R_a(phi) for a coordinate axis a?  -> (a, phi, d) or ('i', 0, d) or None.  M is a constant."""
    det = np.linalg.det(M)
    d = cmath.phase(det) / 2.0
    V = M * cmath.exp(-1j * d)                        # det 1
    c = (V[0, 0] + V[1, 1]) / 2.0
    comps = {a: (np.trace(PAULI[a] @ V) / 2.0) for a in "xyz"}   # V = c I + sum_a comps_a sigma_a
    if abs(c.imag) > TOL:
        return None
    nz = [a for a in "xyz" if abs(comps[a]) > TOL]
    if not nz:
        return ("i", 0.0, d + (math.pi if c.real < 0 else 0.0))
    if len(nz) > 1:
        return None
    a = nz[0]
    s = comps[a]                                      # V = cos(phi/2) - i sin(phi/2) sigma_a  ->  s = -i sin(phi/2)
    if abs(s.real) > TOL:
        return None
    phi = 2.0 * math.atan2(-s.imag, c.real)
    return (a, phi, d)


def _conj_axis(S, a):
    """S^dag sigma_a S = sign * sigma_b for a coordinate axis b?  -> (b, sign) or None (S constant)."""
    N = S.conj().T @ PAULI[a] @ S
    for b in "xyz":
        v = np.trace(PAULI[b] @ N) / 2.0
        if abs(abs(v) - 1.0) < 1e-10 and abs(v.imag) < 1e-10:
            return (b, 1 if v.real > 0 else -1)
    return None


def _emit_rot(axis, terms, const, ir):
    """named rotation about `axis` with angle sum(sign * theta_i) + const; returns (gate, phase relative to R_axis)."""
    t = const
    for i, sg in terms:
        t += sg * float(ir[i][2])
    return (NAME_OF[axis], t)


def _var_phase(g):
    """g = e^{i beta} R_axis(theta): beta (p carries theta / 2)."""
    return float(g[2]) / 2.0 if g[0] == "p" else 0.0


# ------------------------------------------------------------------ run rewrite (consecutive gates on one wire)
def _plan_run(ir, idx):
    """idx: gate indices of a run (time order).  Returns (new gate list [(name, param)], phase) or None."""
    S = I2.copy()
    rots = []                                         # [(axis, [(gate index, sign)], const)]
    phase = 0.0
    for i in idx:
        g = ir[i]
        if g[0] in CONST:
            S = _const_matrix(g) @ S
            continue
        ca = _conj_axis(S, AXIS_OF[g[0]])
        if ca is None:
            return None
        b, sg = ca
        phase += _var_phase(g)
        if rots and rots[-1][0] == b:
            rots[-1][1].append((i, sg))
        else:
            rots.append((b, [(i, sg)], 0.0))
    best = None
    for where in ("end", "start"):
        R = [(a, list(tm), c) for a, tm, c in rots]
        if where == "start":                          # S R_k..R_1 = (S R_k S^dag)..(S R_1 S^dag) S
            R2 = []
            for a, tm, c in R:
                ca = _conj_axis(S.conj().T, a)
                if ca is None:
                    R2 = None
                    break
                b, sg = ca
                R2.append((b, [(i, s * sg) for i, s in tm], c * sg))
            if R2 is None:
                continue
            R = []
            for a, tm, c in R2:
                if R and R[-1][0] == a:
                    R[-1] = (a, R[-1][1] + tm, R[-1][2] + c)
                else:
                    R.append((a, tm, c))
        info = _as_axis_rotation(S)
        const_gate, ph = None, 0.0
        if info is not None and info[0] == "i":
            ph = info[2]
        elif info is not None and R and ((where == "end" and R[-1][0] == info[0]) or
                                         (where == "start" and R[0][0] == info[0])):
            k = -1 if where == "end" else 0
            a, tm, c = R[k]
            R[k] = (a, tm, c + info[1])
            ph = info[2]
        else:
            const_gate = S
        n = len(R) + (1 if const_gate is not None else 0)
        if best is None or n < best[0]:
            best = (n, where, R, const_gate, ph)
    if best is None or best[0] >= len(idx):
        return None
    n, where, R, C, ph = best
    gates = []
    for a, tm, c in R:
        nm, t = _emit_rot(a, tm, c, ir)
        gates.append((nm, t))
    if C is not None:
        cg = ("unitary", C.copy())
        gates = gates + [cg] if where == "end" else [cg] + gates
    return gates, phase + ph


# ------------------------------------------------------------------ frame merge (one-qubit members of one frame)
def _wtype(g, w):
    nm, qs = g[0], g[1]
    if nm == "cx" and len(qs) == 2:
        return "Z" if qs[0] == w else "X"
    if nm in ("cz", "cp", "rzz") and len(qs) == 2:
        return "Z"
    if _is_1q(g):
        if nm in ("p", "rz", "s", "sdg"):
            return "Z"
        if nm in ("x", "rx"):
            return "X"
        if nm == "ry":
            return "Y"
        if nm == "unitary":
            info = _as_axis_rotation(_const_matrix(g))
            if info is not None:
                return "Z" if info[0] in ("i", "z") else info[0].upper()
    return "O"


def _plan_frame(ir, idx, T):
    """one-qubit members idx (time order) of a frame of type T -> (gate (name, param), phase) or ([], phase)."""
    axis = T.lower()
    terms, const, phase, nvar = [], 0.0, 0.0, 0
    for i in idx:
        g = ir[i]
        if g[0] in ROT:
            if AXIS_OF[g[0]] != axis:
                return None
            terms.append((i, 1))
            phase += _var_phase(g)
            nvar += 1
        else:
            info = _as_axis_rotation(_const_matrix(g))
            if info is None or info[0] not in ("i", axis):
                return None
            if info[0] == axis:
                const += info[1]
            phase += info[2]
    if nvar == 0:
        M = I2.copy()
        for i in idx:
            M = _const_matrix(ir[i]) @ M
        info = _as_axis_rotation(M)
        if info is not None and info[0] == "i":
            return [], info[2]
        return [("unitary", M)], 0.0
    nm, t = _emit_rot(axis, terms, const, ir)
    return [(nm, t)], phase


# ------------------------------------------------------------------ driver
def _product(gates):
    M = I2.copy()
    for g in gates:
        M = _gate_matrix(g) @ M
    return M


def _close(old, new, phase):
    A = _product(old)
    B = _product(new) * cmath.exp(1j * phase)
    return float(np.max(np.abs(A - B))) < CHECK_TOL


def _apply(ir, plans):
    """plans: [(member indices, 'first' | 'last', wire, new gates, phase)] on disjoint members.  The new gates take
    the first (frame) or last (run) len(new) member slots in order; every other member slot becomes gphase(0), so
    the list keeps its length and every untouched gate its index."""
    out = list(ir)
    extra = 0.0
    for idx, where, w, new, ph in plans:
        old = [ir[i] for i in idx]
        newg = [(nm, [w], p) for nm, p in new]
        if len(newg) > len(idx) or not _close(old, newg, ph):
            continue
        slots = idx[:len(newg)] if where == "first" else idx[len(idx) - len(newg):]
        for i in idx:
            out[i] = ("gphase", [], 0.0)
        for i, g in zip(slots, newg):
            out[i] = g
        extra += ph
    return out, extra


def _frame_pass(ir):
    seqs = {}
    for i, g in enumerate(ir):
        for w in g[1]:
            seqs.setdefault(int(w), []).append(i)
    plans = []
    for w, s in seqs.items():
        cur, curT = [], None
        for i in s + [None]:
            T = None if i is None else _wtype(ir[i], w)
            if i is not None and T == curT and T != "O":
                cur.append(i)
                continue
            if curT not in (None, "O"):
                one = [j for j in cur if len(ir[j][1]) == 1]
                if len(one) >= 2:
                    r = _plan_frame(ir, one, curT)
                    if r is not None and len(r[0]) < len(one):
                        plans.append((one, "first", w, r[0], r[1]))
            cur, curT = ([i], T) if i is not None else ([], None)
    return plans


def _run_pass(ir):
    seqs = {}
    for i, g in enumerate(ir):
        for w in g[1]:
            seqs.setdefault(int(w), []).append(i)
    plans = []
    for w, s in seqs.items():
        cur = []
        for i in s + [None]:
            if i is not None and _is_1q(ir[i]):
                cur.append(i)
                continue
            if len(cur) >= 1:
                r = _plan_run(ir, cur)
                if r is not None:
                    plans.append((cur, "last", w, r[0], r[1]))
            cur = []
    return plans


def rewrite(ir, ctx):
    ir = [(g[0], list(g[1]), g[2]) for g in ir]
    total = 0.0
    for _ in range(4):
        changed = False
        for fn in (_frame_pass, _run_pass):
            plans = fn(ir)
            if plans:
                ir, ph = _apply(ir, plans)
                total += ph
                changed = True
        if not changed:
            break
    ir.append(("gphase", [], total))
    return ir
