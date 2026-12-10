"""F1 finish, round 4: the round-3 support-safe finish, then a commutation-aware list schedule for two-qubit depth.

SUMMARY: a pass on the best circuit of each case that runs spinnet finish-003 unchanged (known-ancilla sweeps alternating with the support-neutral pp2 / zy-fuse / native2q fusion / diagonal-merge / cx-cancellation steps, s / sdg as p(+-pi/2)) and then re-orders the gate list by a list schedule on its commutation DAG (an edge only between two gates that share a wire on which one acts through {I, Z} and the other through {I, X}, or either acts with another one-qubit operator: rz / p / cz / cp / rzz and a cx control are Z-type, x / rx and a cx target X-type, h / ry / unitary other; per-wire runs of one type give the exact transitive reduction) plus a chain that keeps the relative order of all non-monomial one-qubit gates (h, ry, rx, unitary), choosing among the ready two-qubit gates the lowest start level (ties: longest remaining two-qubit chain), forward and on the reversed list in two priority orders, iterated while the two-qubit depth falls; zero-qubit gphase gates are taken out first and one gphase with their sum is appended, and free gphase(0) pads keep the matched non-monomial gates at their parent list index.
WHY: finish-003's rewrites are exact (operator identities for all angles; known-ancilla edits exact on every valid input because the parent returns every ancilla to |0>), and the schedule only exchanges gates that commute as operators (on every shared wire both generators lie in {I, Z} or both in {I, X}: kron_disjoint_comm, cx_comm_cx, cx_comm_diagonal_of_indep, cx_comm_flip_target, diag_comm_xt, xt_comm_zd, RZZ_comm), so the output is a topological order of the commutation DAG and equals the input for all angles; decisions read gate names and wires only, so the gate list is one list for all angle sets and every parameter is the parent's (or finish-003's signed sum of the parent's).
DISCOVERY: a free commutation schedule of the round-3 best spinnet circuits lowers the two-qubit depth far more (2x4 plaq1 90 -> 70, 2x4 HPD layer 449 -> 400, two-layer HPD 891 -> 786) but runs the rccx flag computes of a plaquette (h ... h on the flag) in parallel, and each open flag doubles the simulated support (2x3 HPD layer 0.17M -> 1.5M, two-layer HPD 0.26M -> 4.4M; with pruning after every gate 0.10M -> 1.5M, so it is real superposition, not rounding residue); keeping only the rccx intervals disjoint is as good as the chain below and no better.
DISCOVERY: if the non-monomial one-qubit gates keep their relative order, the state after each of them differs from the parent's only by a monomial (permutation times phase) operator, so the exact support profile is the parent's (pruning after every gate: 2x3 HPD layer 100784 = 100784, HD two-layer 76856 = 76856); the remaining spread at the evaluator's 32-gate prune points is rounding residue (2x3 HPD layer 0.17M -> 0.26M, two-layer 0.26M -> 0.39M, 2x4 HPD layer 9.0M -> 8.0M); with this chain the depth still falls in 50 of 61 cases (2x3 HPD layer 275 -> 264, two-layer HPD 548 -> 523, 2x4 HPD layer 449 -> 431, two-layer 891 -> 849, hop runs 181 -> 171 / 292 -> 273).
"""
FAMILY = "finish"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "cx_comm_diagonal_of_indep", "cx_comm_flip_target", "cx_comm_cx", "diag_comm_xt", "xt_comm_zd", "cx_involutive", "perm_eq_of_fun_eq", "xt_mul_xt", "ht_diag_ht", "z_ry_z", "exp_conj_frame", "rzz_as_cx_rz_cx", "exp_conj_cx_yt", "cx_conj_yt", "cry_as_rzz", "RZZ_mul_RZZ", "RZZ_comm", "CZ_mul_CZ", "diagonal_mulVec_single", "kron_agree_of_support", "agree_on_reachable_n", "compose_exact_on_invariant"]

import cmath
import heapq
import math
from fractions import Fraction

import numpy as np


PI = math.pi
TOL = 1e-9
I2 = np.eye(2, dtype=complex)
PX = np.array([[0, 1], [1, 0]], dtype=complex)
PY = np.array([[0, -1j], [1j, 0]], dtype=complex)
PZ = np.array([[1, 0], [0, -1]], dtype=complex)
PAULI = {"X": PX, "Y": PY, "Z": PZ}
HM = (PX + PZ) / math.sqrt(2)
SM = np.diag([1, 1j])
SDM = np.diag([1, -1j])
CONST_1Q = {"h": HM, "x": PX, "s": SM, "sdg": SDM}
DIAG_PHASE = {"s": PI / 2, "sdg": -PI / 2}           # named diagonal constants as p(lambda)
TWO_Q = ("cx", "cz", "cp", "rzz")
ROT_AXIS = {"rz": "Z", "ry": "Y", "rx": "X"}
# V with V P V^dag = Z (frame of the rotation axis P)
VFRAME = {"Z": I2, "X": HM, "Y": np.array([[1, -1j], [-1j, 1]], dtype=complex) / math.sqrt(2)}   # Y: rx(pi/2)



# ================================================================================================ zy-fuse (r01-finish-001)
ZY_DIAG = ("rz", "p", "s", "sdg", "cp", "cz", "rzz", "gphase")
ZROT = ("rz", "p", "s", "sdg")
YROT = ("ry",)
WINDOW = 400


def _axis(nm):
    if nm in ZROT:
        return "Z"
    if nm in YROT:
        return "Y"
    return None


def _middle_ok(g, c, t):
    """A non-rotation middle gate: must avoid t, and on c be diagonal or a CX with control c."""
    nm, qs, _ = g
    if t in qs:
        return False
    if c not in qs:
        return True
    if nm in ZY_DIAG:
        return True
    if nm == "cx" and qs[0] == c:
        return True
    return False


def _find(g, i):
    """For the CX at i, return (j, rot indices, axis) of a fusible partner, or None."""
    c, t = g[i][1]
    rots, axis = [], None
    for j in range(i + 1, min(len(g), i + 1 + WINDOW)):
        nm, qs, _ = g[j]
        if nm == "cx" and list(qs) == [c, t]:
            if not rots:
                return None                 # plain CX CX: left to pp2
            return j, rots, axis
        if t in qs:
            if len(qs) != 1:
                return None
            a = _axis(nm)
            if a is None or (axis is not None and a != axis):
                return None
            axis = a
            rots.append(j)
            continue
        if not _middle_ok(g[j], c, t):
            return None
    return None


def _fused(c, t, axis, rot_gates):
    if axis == "Y":
        th = 0.0
        for _, _, p in rot_gates:
            th = th + p
        return [("rx", [t], math.pi / 2), ("rzz", [c, t], th), ("rx", [t], -math.pi / 2)]
    th, ph, has_ph = 0.0, 0.0, False
    for nm, _, p in rot_gates:
        if nm == "rz":
            th = th + p
        elif nm == "p":
            th, ph, has_ph = th + p, ph + p / 2, True
        elif nm == "s":
            th, ph, has_ph = th + math.pi / 2, ph + math.pi / 4, True
        else:                                   # sdg
            th, ph, has_ph = th - math.pi / 2, ph - math.pi / 4, True
    out = [("rzz", [c, t], th)]
    if has_ph:
        out.append(("gphase", [], ph))
    return out


def zy_fuse(gates):
    g = [(nm, list(qs), p) for nm, qs, p in gates]
    n_fused = 0
    i = 0
    while i < len(g):
        if g[i][0] == "cx":
            hit = _find(g, i)
            if hit is not None:
                j, rots, axis = hit
                c, t = g[i][1]
                new = _fused(c, t, axis, [g[k] for k in rots])
                drop = set(rots) | {i, j}
                first = rots[0]
                out = []
                for k, x in enumerate(g):
                    if k == first:
                        out.extend(new)
                    elif k not in drop:
                        out.append(x)
                g = out
                n_fused += 1
                continue                         # re-examine position i in the new list
        i += 1
    return g, n_fused



# ================================================================================================ native2q fusion
# Copied without change from compress_h/programs/spinnet-bulk/native2q/001-ctrl-block-fuse.py (r01-native2q-001):
# every parameter is an independent symbol, decisions are structural, every replaced 4x4 block is checked.
class Ex:
    """sum_j coef_j * var_j + const; coefficients are exact fractions (structural zero test), const a float."""
    __slots__ = ("c", "k")

    def __init__(self, c=None, k=0.0):
        self.c = {j: v for j, v in (c or {}).items() if v != 0}
        self.k = float(k)

    @staticmethod
    def var(j):
        return Ex({j: Fraction(1)}, 0.0)

    def __add__(self, o):
        c = dict(self.c)
        for j, v in o.c.items():
            c[j] = c.get(j, Fraction(0)) + v
        return Ex(c, self.k + o.k)

    def scale(self, f):
        f = Fraction(f)
        return Ex({j: v * f for j, v in self.c.items()}, self.k * float(f))

    def __neg__(self):
        return self.scale(-1)

    def __sub__(self, o):
        return self + (-o)

    def plus(self, k):
        return Ex(self.c, self.k + k)

    def const(self):
        return not self.c

    def val(self, vals):
        return sum(float(v) * vals[j] for j, v in self.c.items()) + self.k
def _wrapped_zero(x, per):
    return abs(math.remainder(x, per)) < TOL


# ------------------------------------------------------------------------------------------------ branch normal form
class Branch:
    """e^{i g} R_{a_m}(e_m) ... R_{a_1}(e_1) C, axes in {X, Y, Z} (signs folded into e), C a constant 2x2 matrix."""

    def __init__(self):
        self.g = Ex()
        self.rots = []
        self.C = I2.copy()
        self.ok = True

    def const(self, G):
        new = []
        for ax, e in self.rots:
            M = G @ PAULI[ax] @ G.conj().T
            hit = None
            for ax2, P2 in PAULI.items():
                for sg in (1, -1):
                    if np.abs(M - sg * P2).max() < TOL:
                        hit = (ax2, sg)
            if hit is None:
                self.ok = False
                return
            new.append((hit[0], e if hit[1] > 0 else -e))
        self.rots = new
        self.C = G @ self.C
        self._merge()

    def rot(self, ax, e):
        self.rots.append((ax, e))
        self._merge()

    def phase(self, e):
        self.g = self.g + e

    def _merge(self):
        out = []
        for ax, e in self.rots:
            if out and out[-1][0] == ax:
                out[-1] = (ax, out[-1][1] + e)
            else:
                out.append((ax, e))
        self.rots = out


def _matrix_1q(nm, p):
    if nm in CONST_1Q:
        return CONST_1Q[nm]
    if nm == "unitary":
        return np.asarray(p, dtype=complex)
    if nm == "p":
        return np.diag([1, cmath.exp(1j * float(p))])
    a = float(p) / 2
    if nm == "rz":
        return np.diag([cmath.exp(-1j * a), cmath.exp(1j * a)])
    if nm == "ry":
        return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]], dtype=complex)
    if nm == "rx":
        return np.array([[math.cos(a), -1j * math.sin(a)], [-1j * math.sin(a), math.cos(a)]], dtype=complex)
    raise ValueError(nm)


def _matrix_2q(nm, qs, p, a, b):
    """4x4 matrix on (a, b), basis index 2 * bit(a) + bit(b)."""
    U = np.zeros((4, 4), dtype=complex)
    for i in range(4):
        bits = {a: (i >> 1) & 1, b: i & 1}
        q0, q1 = qs
        if nm == "cx":
            o = dict(bits)
            o[q1] ^= bits[q0]
            U[2 * o[a] + o[b], i] = 1
        elif nm == "cz":
            U[i, i] = -1 if bits[q0] and bits[q1] else 1
        elif nm == "cp":
            U[i, i] = cmath.exp(1j * float(p)) if bits[q0] and bits[q1] else 1
        elif nm == "rzz":
            s = 1 if bits[q0] == bits[q1] else -1
            U[i, i] = cmath.exp(-1j * s * float(p) / 2)
        else:
            raise ValueError(nm)
    return U


def _block_matrix(gates, a, b):
    U = np.eye(4, dtype=complex)
    for nm, qs, p in gates:
        if len(qs) == 2:
            G = _matrix_2q(nm, qs, p, a, b)
        elif qs[0] == a:
            G = np.kron(_matrix_1q(nm, p), I2)
        else:
            G = np.kron(I2, _matrix_1q(nm, p))
        U = G @ U
    return U


# ------------------------------------------------------------------------------------------------ window analysis
def _analyse(win, c, t):
    """Normal forms (B0, B1) of the window with control c, or None.  win: list of (nm, qs, p, var_id or None)."""
    B = [Branch(), Branch()]
    for nm, qs, p, j in win:
        if len(qs) == 2:
            if nm == "cx":
                if qs[0] != c:
                    return None
                B[1].const(PX)
            elif nm == "cz":
                B[1].const(PZ)
            elif nm == "cp":
                e = Ex.var(j)
                B[1].rot("Z", e)
                B[1].phase(e.scale(Fraction(1, 2)))
            elif nm == "rzz":
                e = Ex.var(j)
                B[0].rot("Z", e)
                B[1].rot("Z", -e)
            else:
                return None
        elif qs[0] == c:
            if nm == "p":
                B[1].phase(Ex.var(j))
            elif nm == "rz":
                e = Ex.var(j).scale(Fraction(1, 2))
                B[0].phase(-e)
                B[1].phase(e)
            elif nm in DIAG_PHASE:
                B[1].phase(Ex({}, DIAG_PHASE[nm]))
            else:
                return None
        else:
            if nm == "p":
                e = Ex.var(j)
                for br in B:
                    br.rot("Z", e)
                    br.phase(e.scale(Fraction(1, 2)))
            elif nm in ROT_AXIS:
                for br in B:
                    br.rot(ROT_AXIS[nm], Ex.var(j))
            elif nm in CONST_1Q or nm == "unitary":
                G = _matrix_1q(nm, p)
                for br in B:
                    br.const(G)
            else:
                return None
        if not (B[0].ok and B[1].ok):
            return None
    if len(B[0].rots) > 1 or len(B[1].rots) > 1:
        return None
    axes = {br.rots[0][0] for br in B if br.rots}
    if len(axes) > 1:
        return None
    return B, (axes.pop() if axes else None)


def _match_frame(D, P):
    """D = e^{i delta} R_P(kappa) Q^e for a Pauli Q anticommuting with P: (e, kappa, delta, Q) or None (constant test)."""
    Qs = [q for q in ("X", "Z", "Y") if q != P]
    for e in (0, 1):
        for kq in range(4):
            kap = kq * PI / 2
            R = math.cos(kap / 2) * I2 - 1j * math.sin(kap / 2) * PAULI[P]
            for Q in (Qs[:1] if e else [None]):
                M = R @ PAULI[Q] if e else R
                z = np.vdot(M, D) / 2
                if abs(abs(z) - 1) < TOL and np.abs(D - z * M).max() < TOL:
                    return e, kap, cmath.phase(z), Q
    return None


def _named_const(M):
    """Gate list (time order) for a constant 2x2 matrix, up to phase; [] for the identity."""
    for nm, G in (("h", HM), ("x", PX), ("s", SM), ("sdg", SDM)):
        z = np.vdot(G, M) / 2
        if abs(abs(z) - 1) < TOL and np.abs(M - z * G).max() < TOL:
            return [(nm, None)]
    z = M[0, 0] if abs(M[0, 0]) > 0.5 else M[0, 1]
    if np.abs(M - z * I2).max() < TOL and abs(abs(z) - 1) < TOL:
        return []
    return [("unitary", np.array(M, dtype=complex))]


def _synth(B, P, c, t, vals):
    """Replacement gate list (time order) of a window with normal forms B and axis P, or None."""
    if P is None:
        for P2 in ("Z", "X", "Y"):
            r = _synth(B, P2, c, t, vals)
            if r is not None:
                return r
        return None
    B0, B1 = B
    psi0 = B0.rots[0][1] if B0.rots else Ex()
    psi1 = B1.rots[0][1] if B1.rots else Ex()
    D = B1.C @ B0.C.conj().T
    fm = _match_frame(D, P)
    if fm is None:
        return None
    e, kap, delta, Q = fm
    psi1 = psi1.plus(kap)
    dg = (B1.g - B0.g).plus(delta)
    out = []

    def rot(q, ax, ex):
        if ex.const() and _wrapped_zero(ex.k, 4 * PI):
            return
        out.append(({"Z": "rz", "Y": "ry", "X": "rx"}[ax], [q], ex.val(vals)))

    def const(q, M):
        for nm, p in _named_const(M):
            out.append((nm, [q], p))

    V = VFRAME[P]
    if e == 0:
        m = (psi0 + psi1).scale(Fraction(1, 2))
        d = (psi0 - psi1).scale(Fraction(1, 2))
        if d.const() and _wrapped_zero(d.k, 2 * PI):
            # exp(-i d/2 Z P) = +-1: no two-qubit gate
            const(t, B0.C)
            rot(t, P, m)
        elif d.const() and _wrapped_zero(d.k, PI):
            # exp(-i pi/2 Z P) = -i Z_c P_t
            const(t, B0.C)
            rot(t, P, m.plus(PI))
            dg = dg.plus(PI)
        else:
            const(t, V @ B0.C)
            out.append(("rzz", [c, t], d.val(vals)))
            rot(t, "Z", m)
            const(t, V.conj().T)
    else:
        bpre = (psi0 - psi1).scale(Fraction(1, 2))
        bpost = (psi0 + psi1).scale(Fraction(1, 2))
        const(t, B0.C)
        rot(t, P, bpre)
        if Q == "X":
            out.append(("cx", [c, t], None))
        elif Q == "Z":
            out.append(("cz", [c, t], None))
        else:
            out += [("sdg", [t], None), ("cx", [c, t], None), ("s", [t], None)]
        rot(t, P, bpost)
    if not (dg.const() and _wrapped_zero(dg.k, 2 * PI)):
        out.append(("p", [c], dg.val(vals)))
    return out


def _n2(g):
    return sum(1 for x in g if len(x[1]) == 2)


def _try_window(ir, idx, a, b, ctrls=None):
    """idx: positions of the window (2q gates on (a, b) and 1q gates on a, b between).  Best replacement or None."""
    vals = []
    win = []
    for i in idx:
        nm, qs, p = ir[i]
        j = None
        if nm in ("p", "rz", "ry", "rx", "cp", "rzz"):
            j = len(vals)
            vals.append(float(p))
        win.append((nm, [int(q) for q in qs], p, j))
    best = None
    for c, t in ((a, b), (b, a)):
        if ctrls is not None and c not in ctrls:
            continue
        r = _analyse(win, c, t)
        if r is None:
            continue
        rep = _synth(r[0], r[1], c, t, vals)
        if rep is None:
            continue
        if best is None or (_n2(rep), len(rep)) < (_n2(best), len(best)):
            best = rep
    if best is None:
        return None
    old = [ir[i] for i in idx]
    U0, U1 = _block_matrix(old, a, b), _block_matrix(best, a, b)
    z = np.vdot(U1, U0) / 4
    if abs(abs(z) - 1) > 1e-9 or np.abs(U0 - z * U1).max() > 1e-9:
        raise RuntimeError(f"native2q: replacement of the run at {idx[0]} on ({a},{b}) is not exact")
    return best


def _c_diagonal(g, c):
    """A two-qubit gate that acts on wire c only through its Z eigenbasis (commutes with every c-diagonal block)."""
    nm, qs, _ = g
    if nm == "cx":
        return int(qs[0]) == c
    return nm in ("cz", "cp", "rzz")


def _one_sweep(ir):
    n = len(ir)
    removed = [False] * n
    insert = {}
    changed = 0
    for i0 in range(n):
        nm, qs, _ = ir[i0]
        if len(qs) != 2 or nm not in TWO_Q or removed[i0]:
            continue
        a, b = int(qs[0]), int(qs[1])
        pair = {a, b}
        best = None
        for c, t in ((a, b), (b, a)):
            twos, ones, skipped = [i0], [], []
            for j in range(i0 + 1, n):
                qj = [int(q) for q in ir[j][1]]
                if not pair & set(qj):
                    continue
                if removed[j]:
                    break
                if len(qj) == 2:
                    if set(qj) == pair:
                        if ir[j][0] not in TWO_Q:
                            break
                        twos.append(j)
                        continue
                    if t not in qj and ir[j][0] in TWO_Q and _c_diagonal(ir[j], c):
                        skipped.append(j)
                        continue
                    break
                if len(qj) != 1:
                    break
                ones.append(j)
            for k in range(len(twos), 1, -1):
                if best is not None and k - best[0] <= 0:
                    break
                last = twos[k - 1]
                idx = sorted(twos[:k] + [j for j in ones if j < last])
                ctr = [c] if any(j < last for j in skipped) else None
                rep = _try_window(ir, idx, a, b, ctr)
                if rep is not None and _n2(rep) < k:
                    gain = k - _n2(rep)
                    if best is None or gain > best[0]:
                        best = (gain, idx, last, rep)
                    break
        if best is not None:
            gain, idx, last, rep = best
            for i in idx:
                removed[i] = True
            insert[last] = rep
            changed += gain
    out = []
    for i in range(n):
        if i in insert:
            out += insert[i]
        elif not removed[i]:
            out.append(ir[i])
    return out, changed




def _fuse(ir):
    cur = ir
    for _ in range(6):
        cur, ch = _one_sweep(cur)
        if not ch:
            break
    return cur


# ================================================================================================ one-qubit runs, slides, diagonal pairs
ROT = {"rz": "Z", "ry": "Y", "rx": "X", "p": "Z"}       # p(f) = e^{if/2} rz(f)
AXNAME = {"Z": "rz", "Y": "ry", "X": "rx"}


def m1(nm, p):
    if nm in CONST_1Q:
        return CONST_1Q[nm]
    if nm == "unitary":
        return np.asarray(p, dtype=complex)
    if nm == "p":
        return np.diag([1, cmath.exp(1j * float(p))])
    a = float(p) / 2
    if nm == "rz":
        return np.diag([cmath.exp(-1j * a), cmath.exp(1j * a)])
    if nm == "ry":
        return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]], dtype=complex)
    if nm == "rx":
        return np.array([[math.cos(a), -1j * math.sin(a)], [-1j * math.sin(a), math.cos(a)]], dtype=complex)
    raise ValueError(nm)


def prop(A, B):
    """A = z B with |z| = 1 (up to phase)?"""
    z = np.vdot(B, A) / 2
    return abs(abs(z) - 1) < TOL and np.abs(A - z * B).max() < TOL


def pauli_conj(K, ax):
    """K^dag P_ax K = s P_ax2 -> (ax2, s), or None."""
    M = K.conj().T @ PAULI[ax] @ K
    for a2, P in PAULI.items():
        for s in (1, -1):
            if np.abs(M - s * P).max() < TOL:
                return a2, s
    return None


def zclass(nm, p):
    if nm in ("p", "rz", "s", "sdg"):
        return True
    if nm == "unitary":
        m = np.asarray(p, complex)
        return abs(m[0, 1]) < TOL and abs(m[1, 0]) < TOL
    return False


def xclass(nm, p):
    if nm == "x":
        return True
    if nm == "unitary":
        m = np.asarray(p, complex)
        return abs(m[0, 0] - m[1, 1]) < TOL and abs(m[0, 1] - m[1, 0]) < TOL
    return False


def named(K):
    """time-ordered (nm, p) list for a constant, [] for identity up to phase."""
    if prop(K, I2):
        return []
    for nm, G in CONST_1Q.items():
        if prop(K, G):
            return [(nm, None)]
    return [("unitary", np.array(K, dtype=complex))]


def normal_form(run):
    """run: time-ordered list of (nm, p).  Returns a time-ordered list of (nm, p), equal up to a global phase."""
    O = []          # items: ["rot", ax, param] or ["const", K]
    K = I2.copy()   # pending constant applied after O
    for nm, p in run:
        if nm in ROT:
            ax = ROT[nm]
            pc = pauli_conj(K, ax)
            if pc is None:
                O.append(["const", K])
                K = I2.copy()
                pc = (ax, 1)
            ax2, s = pc
            th = float(p) if s > 0 else -float(p)
            if O and O[-1][0] == "rot" and O[-1][1] == ax2:
                O[-1][2] = O[-1][2] + th
            else:
                O.append(["rot", ax2, th])
        else:
            K = m1(nm, p) @ K
    # try to absorb the final constant into the last rotation: K = phase * R_ax(k pi/2)
    if O and O[-1][0] == "rot" and not prop(K, I2):
        ax = O[-1][1]
        for kq in (1, 2, 3):
            kap = kq * PI / 2
            R = math.cos(kap / 2) * I2 - 1j * math.sin(kap / 2) * PAULI[ax]
            if prop(K, R):
                O[-1][2] = O[-1][2] + kap
                K = I2.copy()
                break
    out = []
    for it in O:
        if it[0] == "rot":
            out.append((AXNAME[it[1]], it[2]))
        else:
            out.extend(named(it[1]))
    out.extend(named(K))
    return out


def run_matrix(run):
    U = I2.copy()
    for nm, p in run:
        U = m1(nm, p) @ U
    return U


def commutes(nm1, p1, w, g2):
    """1q gate (nm1, p1) on wire w commutes with the 2q gate g2 (structural)."""
    nm, qs, _ = g2
    if nm not in TWO_Q:
        return False
    if zclass(nm1, p1):
        return nm in ("cz", "cp", "rzz") or (nm == "cx" and qs[0] == w)
    if xclass(nm1, p1):
        return nm == "cx" and qs[1] == w
    return False


def slide(ir):
    """Move Z-type / X-type 1q gates along their wire across commuting 2q gates when that makes them adjacent to
    another 1q gate on the wire (forward first, then backward).  One pass; returns (ir, moved)."""
    g = list(ir)
    moved = 0
    i = 0
    while i < len(g):
        nm, qs, p = g[i]
        if len(qs) == 1 and nm != "gphase" and (zclass(nm, p) or xclass(nm, p)):
            w = qs[0]
            # forward
            dest = None
            crossed = 0
            for j in range(i + 1, len(g)):
                if w not in g[j][1]:
                    continue
                if len(g[j][1]) == 1 and g[j][0] != "gphase":
                    dest = j if crossed else None
                    break
                if commutes(nm, p, w, g[j]):
                    crossed += 1
                    continue
                break
            if dest is not None:
                x = g.pop(i)
                g.insert(dest - 1, x)
                moved += 1
                continue          # the gate now at i is new
            # backward
            crossed = 0
            for j in range(i - 1, -1, -1):
                if w not in g[j][1]:
                    continue
                if len(g[j][1]) == 1 and g[j][0] != "gphase":
                    dest = j if crossed else None
                    break
                if commutes(nm, p, w, g[j]):
                    crossed += 1
                    continue
                break
            if dest is not None:
                x = g.pop(i)
                g.insert(dest + 1, x)
                moved += 1
        i += 1
    return g, moved


DIAG2 = ("cz", "cp", "rzz")


def diag_commutes(g, pair):
    """gate g commutes with every diagonal operator on the wires `pair` (structural)."""
    nm, qs, p = g
    if not (set(qs) & pair):
        return True
    if len(qs) == 1:
        return zclass(nm, p)
    if nm in DIAG2:
        return True
    if nm == "cx":
        return qs[1] not in pair
    return False


def merge_diag2(ir, window=400):
    """Two diagonal two-qubit gates on one pair, with only gates commuting with diagonals on that pair between them,
    become one (cz.cz = 1, cp.cp = cp(sum), rzz.rzz = rzz(sum); cp and rzz mix via cp(f) = e^{if/4} rz(f/2) x rz(f/2)
    x rzz(-f/2); cz = cp(pi))."""
    g = list(ir)
    saved = 0
    i = 0
    while i < len(g):
        nm, qs, p = g[i]
        if nm in DIAG2:
            pair = set(qs)
            hit = None
            steps = 0
            for j in range(i + 1, len(g)):
                if not (set(g[j][1]) & pair):
                    continue
                if g[j][0] in DIAG2 and set(g[j][1]) == pair:
                    hit = j
                    break
                if not diag_commutes(g[j], pair):
                    break
                steps += 1
                if steps > window:
                    break
            if hit is not None:
                a, b = qs
                n2, q2, p2 = g[hit]
                new = combine_diag(nm, p, n2, p2, a, b)
                g = g[:i] + g[i + 1:hit] + new + g[hit + 1:]
                saved += 1
                continue
        i += 1
    return g, saved


def combine_diag(n1, p1, n2, p2, a, b):
    """Product of two diagonal 2q gates on (a, b) as at most one 2q gate plus rz gates (exact up to global phase)."""
    def as_cp(nm, p):
        return PI if nm == "cz" else float(p)
    if n1 == "cz" and n2 == "cz":
        return []
    if n1 != "rzz" and n2 != "rzz":
        return [("cp", [a, b], as_cp(n1, p1) + as_cp(n2, p2))]
    if n1 == "rzz" and n2 == "rzz":
        return [("rzz", [a, b], float(p1) + float(p2))]
    th, (nc, pc) = (float(p1), (n2, p2)) if n1 == "rzz" else (float(p2), (n1, p1))
    f = as_cp(nc, pc)
    return [("rz", [a], f / 2), ("rz", [b], f / 2), ("rzz", [a, b], th - f / 2)]


def commutes_cx(g, c, t):
    nm, qs, p = g
    if c not in qs and t not in qs:
        return True
    if len(qs) == 1:
        if qs[0] == c:
            return zclass(nm, p)
        return xclass(nm, p) or nm == "rx"
    if nm in DIAG2:
        return t not in qs
    if nm == "cx":
        return qs[0] != t and qs[1] != c
    return False


def cancel_cx_ext(ir, window=400):
    g = list(ir)
    alive = [True] * len(g)
    removed = 0
    for i, gi in enumerate(g):
        if not alive[i] or gi[0] != "cx":
            continue
        c, t = gi[1]
        steps = 0
        for j in range(i + 1, len(g)):
            if not alive[j]:
                continue
            gj = g[j]
            if gj[0] == "cx" and list(gj[1]) == [c, t]:
                alive[i] = alive[j] = False
                removed += 1
                break
            if not commutes_cx(gj, c, t):
                break
            steps += 1
            if steps > window:
                break
    return [x for x, a in zip(g, alive) if a], removed


# ================================================================================================ known ancillas
def _unit_kind(m):
    """A constant `unitary` (X3 keeps it identical at every angle set): diagonal, antidiagonal or neither."""
    m = np.asarray(m, complex)
    if m[0, 1] == 0 and m[1, 0] == 0:
        return "diag"
    if m[0, 0] == 0 and m[1, 1] == 0:
        return "anti"
    return None


def _sweep(ir, anc, reverse):
    """One sweep from the segment start (reverse=False) or end (reverse=True), where every ancilla is |0> on every
    valid state.  val: ancilla wire -> its known computational value next to the current gate."""
    n = len(ir)
    order = range(n - 1, -1, -1) if reverse else range(n)
    val = {w: 0 for w in anc}
    rep = [None] * n                     # None keep, [] drop, [gates] replace
    for i in order:
        nm, qs, p = ir[i]
        if not val or not any(q in val for q in qs):
            continue
        if len(qs) == 1:
            w = qs[0]
            if nm in ("p", "rz", "s", "sdg"):
                rep[i] = []              # phase on a fixed basis value: a global phase
            elif nm == "x":
                val[w] ^= 1
            elif nm == "unitary" and _unit_kind(p) == "diag":
                rep[i] = []
            elif nm == "unitary" and _unit_kind(p) == "anti":
                val[w] ^= 1              # kept: a flip with phases, the value stays known
            else:
                del val[w]
            continue
        a, b = qs
        if nm == "cx":
            if a in val:
                if val[a] == 0:
                    rep[i] = []
                else:
                    rep[i] = [("x", [b], None)]
                    if b in val:
                        val[b] ^= 1
            else:
                del val[b]               # target of a control of unknown value
        elif nm in ("cz", "cp"):
            w, o = (a, b) if a in val else (b, a)
            if val[w] == 0 or o in val:
                rep[i] = []              # identity, or a global phase when both values are known
            else:
                rep[i] = [("p", [o], PI if nm == "cz" else p)]
        elif nm == "rzz":
            w, o = (a, b) if a in val else (b, a)
            if o in val:
                rep[i] = []
            else:
                rep[i] = [("rz", [o], p if val[w] == 0 else -p)]
        else:
            raise ValueError(f"unexpected two-qubit gate {nm}")
    out = []
    for i in range(n):
        out.extend([ir[i]] if rep[i] is None else rep[i])
    return out


def _cancel_x(ir):
    """x.x on one wire with no other gate on that wire in between: both dropped."""
    last, keep = {}, [True] * len(ir)
    for i, (nm, qs, p) in enumerate(ir):
        if nm == "x":
            j = last.pop(qs[0], None)
            if j is not None:
                keep[i] = keep[j] = False
                continue
            last[qs[0]] = i
        else:
            for q in qs:
                last.pop(q, None)
    return [g for g, k in zip(ir, keep) if k]


def _known_ancilla(ir, anc):
    cur = ir
    while True:
        nxt = _cancel_x(_sweep(_sweep(cur, anc, False), anc, True))
        if [(g[0], g[1]) for g in nxt] == [(g[0], g[1]) for g in cur]:
            return nxt
        cur = nxt


# ================================================================================================ the pass
def _key(g):
    level, d2, n1, n2 = {}, 0, 0, 0
    for nm, qs, _ in g:
        if nm in TWO_Q:
            n2 += 1
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d2 = max(d2, lv)
        elif len(qs) == 1 and nm != "gphase":
            n1 += 1
    return (n2, d2, n1)


def _finish(g, pp):
    """The round-2 finish without one-qubit run normal forms, cx-block regrouping and phase-region gathering: those
    three move a wire's closing gate later or its opening gate earlier across idle stretches (h . h on an ancilla
    between an rccx uncompute and the next compute becomes one gate), which keeps wires in superposition and raised
    the evaluator's simulated support up to 10x in round-3 tests; the steps kept here leave it unchanged."""
    g, _ = pp.optimise(g)
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    for _ in range(10):
        k0 = _key(g)
        g, _ = slide(g)
        g, _ = pp.optimise(g)
        g, _ = zy_fuse(g)
        g = _fuse(g)
        g, _ = merge_diag2(g)
        g, _ = cancel_cx_ext(g)
        g, _ = pp.optimise(g)
        if _key(g) == k0:
            break
    return g


def _pipeline(g, anc, pp):
    g = _finish(_known_ancilla(g, anc), pp)
    for _ in range(6):
        h = _finish(_known_ancilla(g, anc), pp)
        if _key(h) < _key(g):
            g = h
        else:
            break
    return g


def _no_s(g):
    """s / sdg as p(+-pi/2) (the noise step of the evaluator has no s / sdg)."""
    return [("p", qs, DIAG_PHASE[nm]) if nm in DIAG_PHASE else (nm, qs, p) for nm, qs, p in g]


# ================================================================================================ prune alignment


def _tok(g):
    return (g[0], tuple(int(q) for q in g[1]))

_LCS_CACHE = {}


def _lcs_pairs(a, b):
    """Index pairs of one longest common subsequence of token lists a, b (DP, O(len a * len b)); memoised on the
    token lists (structure only)."""
    key = (tuple(a), tuple(b))
    if key not in _LCS_CACHE:
        _LCS_CACHE[key] = _lcs_run(a, b)
    return _LCS_CACHE[key]


def _lcs_run(a, b):
    n, m = len(a), len(b)
    L = np.zeros((n + 1, m + 1), dtype=np.int32)
    for i in range(n - 1, -1, -1):
        ai = a[i]
        Li, Li1 = L[i], L[i + 1]
        for j in range(m - 1, -1, -1):
            Li[j] = Li1[j + 1] + 1 if ai == b[j] else max(Li1[j], Li[j + 1])
    out, i, j = [], 0, 0
    while i < n and j < m:
        if a[i] == b[j]:
            out.append((i, j)); i += 1; j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            i += 1
        else:
            j += 1
    return out

def align_pad(parent, out, kinds=TWO_Q):
    """Insert free gphase(0) gates so that every two-qubit gate of `out` matched (LCS on (name, wires)) to one of the
    parent sits at the parent's list index when it would otherwise come earlier.  The operator is unchanged; the
    evaluator prunes its sparse simulation every 32 gates, and near-zero amplitudes left by inexact cancellation live
    until the next prune, so keeping the parent's prune points keeps the simulated support at the parent's (a shift
    of the parent itself by 4 to 16 gates moved it between 165k and 280k entries on the 2x3 HPD layer)."""
    pi = [i for i, g in enumerate(parent) if g[0] in kinds]
    oi = [i for i, g in enumerate(out) if g[0] in kinds]
    pairs = _lcs_pairs([_tok(parent[i]) for i in pi], [_tok(out[i]) for i in oi])
    target = {oi[j]: pi[i] for i, j in pairs}
    res = []
    for k, g in enumerate(out):
        if k in target:
            while len(res) < target[k]:
                res.append(("gphase", [], 0.0))
        res.append(g)
    return res




# ================================================================================================ depth schedule (new in 004)
ZT1 = ("rz", "p", "s", "sdg")
XT1 = ("x", "rx")


def _wire_types(g):
    """(wire, type) of a gate: 'Z' if it acts on the wire through {I, Z} only, 'X' through {I, X} only, else 'O'."""
    nm, qs, _ = g
    if nm == "cx":
        return ((qs[0], "Z"), (qs[1], "X"))
    if nm in ("cz", "cp", "rzz"):
        return ((qs[0], "Z"), (qs[1], "Z"))
    if len(qs) == 1:
        return ((qs[0], "Z" if nm in ZT1 else ("X" if nm in XT1 else "O")),)
    return tuple((q, "O") for q in qs)


def _dag(ir):
    """Direct dependencies: g depends on every gate of the last run (maximal block of one type on a wire) of another
    type on each of its wires; an 'O' gate is a run of its own.  Earlier runs are reached transitively."""
    preds = [set() for _ in ir]
    runs = {}
    for i, g in enumerate(ir):
        for w, t in _wire_types(g):
            r = runs.get(w)
            if r is None:
                runs[w] = [t, [i], []]
                continue
            rt, cur, prev = r
            if t != "O" and rt == t:
                cur.append(i)
                preds[i].update(prev)
            else:
                preds[i].update(cur)
                runs[w] = [t, [i], cur]
    return preds


BRANCH = ("h", "ry", "rx", "unitary")       # one-qubit gates that are not monomial (not permutation x phase)
ALIGN_KINDS = BRANCH


def _schedule(ir, mode):
    """One list schedule of `ir` on its commutation DAG plus a chain through the branching one-qubit gates."""
    n = len(ir)
    preds = _dag(ir)
    last = None
    for i, g in enumerate(ir):              # the branching one-qubit gates keep their relative order (support guard)
        if g[0] in BRANCH:
            if last is not None:
                preds[i].add(last)
            last = i
    is2 = [g[0] in TWO_Q for g in ir]
    succs = [[] for _ in range(n)]
    for i in range(n):
        for p in preds[i]:
            succs[p].append(i)
    tail = [0] * n
    for i in range(n - 1, -1, -1):
        m = 0
        for s in succs[i]:
            if tail[s] > m:
                m = tail[s]
        tail[i] = m + (1 if is2[i] else 0)
    near2 = [None] * n
    for i in range(n):
        s = set()
        for p in preds[i]:
            if is2[p]:
                s.add(p)
            else:
                s |= near2[p]
        near2[i] = s
    wait = [len(near2[i]) if is2[i] else 0 for i in range(n)]
    users = [[] for _ in range(n)]
    for i in range(n):
        if is2[i]:
            for p in near2[i]:
                users[p].append(i)
    done = [False] * n
    out = []
    level = {}

    def emit(i):
        stack = [(i, False)]
        while stack:
            j, ready = stack.pop()
            if done[j]:
                continue
            if ready:
                done[j] = True
                out.append(ir[j])
                continue
            stack.append((j, True))
            for p in sorted(preds[j], reverse=True):
                if not done[p]:
                    stack.append((p, False))

    avail = [i for i in range(n) if is2[i] and wait[i] == 0]
    while avail:
        best, bk = None, None
        for i in avail:
            a, b = ir[i][1]
            st = max(level.get(a, 0), level.get(b, 0)) + 1
            k = (st, -tail[i], i) if mode == "asap" else (st - tail[i], st, i)
            if bk is None or k < bk:
                best, bk = i, k
        avail.remove(best)
        emit(best)
        a, b = ir[best][1]
        lv = max(level.get(a, 0), level.get(b, 0)) + 1
        level[a] = level[b] = lv
        for u in users[best]:
            wait[u] -= 1
            if wait[u] == 0:
                avail.append(u)
    for i in range(n):
        if not done[i]:
            emit(i)
    if len(out) != n or not all(done):
        return list(ir)                     # never expected; leave the list unchanged
    return out


def depth_schedule(ir):
    """Lowest two-qubit depth over 4 list schedules (2 priorities x forward / reversed) and the input order."""
    best = list(ir)
    for _ in range(ITER):
        cands = [best]
        for mode in ("asap", "crit"):
            cands.append(_schedule(best, mode))
            cands.append(_schedule(best[::-1], mode)[::-1])
        nxt = min(cands, key=_key)
        if _key(nxt) >= _key(best):
            break
        best = nxt
    return best


ITER = 6


def _strip_gphase(g):
    out, ph, n = [], 0.0, 0
    for x in g:
        if x[0] == "gphase" or len(x[1]) == 0:
            ph += float(x[2]) if x[2] is not None else 0.0
            n += 1
        else:
            out.append(x)
    return out, ph, n


def rewrite(ir, ctx):
    pp = ctx.c2x4.peephole
    anc = list(range(int(ctx.n_data), int(ctx.n_wires)))
    g0 = [(nm, [int(q) for q in qs], p) for nm, qs, p in ir]
    b0, ph0, n0 = _strip_gphase(g0)
    g = _no_s(_pipeline(b0, anc, pp))
    if _key(g) >= _key(b0):
        g = _no_s(b0)
    g, ph1, n1 = _strip_gphase(g)
    g = depth_schedule(g)
    if _key(g) >= _key(g0):
        return g0
    out = align_pad(g0, g, ALIGN_KINDS)
    if n0 or n1:
        out.append(("gphase", [], ph0 + ph1))
    return out
