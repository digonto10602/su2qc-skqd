"""F3 frameshare, fifth move: alternate frame-shared merging with phase-region re-synthesis to a fixed point.

SUMMARY: a pass on the best circuit of each case that strips the zero-qubit gphase gates (one summed gphase is appended at the end), runs finish-003's phase-region re-synthesis and finish (pp2, Clifford-run merging, zy-fuse, 4-wire CX regrouping, A* CNOT + phase re-synthesis of every <= 4-wire region of cx / Z rotations gathered across commuting gates, each region checked as a dense matrix), then alternates frameshare-004's frame merge (cx / cz / x pairs cancelled and equal-axis rotations added when they share a commuting frame on every wire) with that re-synthesis while the cost key falls, ends with frameshare-004's commutation-aware depth schedule (parent order kept where the per-wire order allows), and keeps the parent unless the key (n_2q, depth_2q, n_1q) is strictly smaller.
WHY: every step is an exact identity for all angles -- gates that share only same-type frames (diagonal, X-type, Y-type) or no wire commute, cx cx = cz cz = x x = 1 and equal-axis rotations add their affine parameters, a cx + Z-rotation region is the permutation x -> A x times exp(-i/2 sum_m theta_m (-1)^{m.x}) so any circuit with the same A and parities is the same operator (each replaced region is compared as a dense matrix at build), and the gphase sum keeps the global phase; every choice reads gate names, wires and constant matrices only, so the gate list is one skeleton.
DISCOVERY: the round-4 passes (flagflow-004's transitions, frameshare-004's frame merge, termresynth-004's walk tours) re-open phase regions that finish-003 had closed: re-running its re-synthesis on the round-4 best lowers n_2q on 2x3 hop3 (120 -> 119), hop0>hop1 (170 -> 169), hop2>hop3 (213 -> 212), hop3>hop4 (231 -> 229), hop4>hop5 (218 -> 216), the hop layer (624 -> 620), the HPD layer (774 -> 766) and the two-layer HPD case (1527 -> 1519), whose frameshare-003 seam had never been re-synthesised.
"""
FAMILY = "frameshare"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "cx_comm_diagonal_of_indep", "cx_comm_flip_target", "cx_comm_cx", "cx_involutive",
         "perm_eq_of_fun_eq", "xt_mul_xt", "ht_diag_ht", "z_ry_z", "exp_conj_frame", "rzz_as_cx_rz_cx", "exp_conj_cx_yt",
         "cx_conj_yt", "cry_as_rzz", "RZZ_mul_RZZ", "RZZ_comm", "CZ_mul_CZ", "perm_conj_diagonal", "zz_on_parity_wire",
         "diag_cx_invariant", "zd_mul_diag", "exp_sum_commuting", "xt_comm_zd"]

import cmath
import heapq
import math
from fractions import Fraction

import numpy as np

ALT_ROUNDS = 4

# ================================================================== part A: phase-region re-synthesis and finish
# (finish-003's pass, unchanged; its entry point is _f3_rewrite)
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


def merge_runs(ir):
    """Replace every maximal 1q run on a wire by its normal form when strictly shorter."""
    n = len(ir)
    runs = {}        # wire -> list of indices of the current run
    repl = {}        # index of the last gate of a run -> new gate list; other run members dropped
    drop = set()
    saved = 0

    def flush(q):
        nonlocal saved
        idx = runs.pop(q, None)
        if not idx or len(idx) < 2:
            return
        old = [(ir[i][0], ir[i][2]) for i in idx]
        new = normal_form(old)
        if len(new) < len(old):
            if not prop(run_matrix(new), run_matrix(old)) and not (len(new) == 0 and prop(run_matrix(old), I2)):
                raise RuntimeError("merge1q: run normal form is not exact")
            for i in idx:
                drop.add(i)
            repl[idx[-1]] = [(nm, [q], p) for nm, p in new]
            saved += len(old) - len(new)

    for i, (nm, qs, p) in enumerate(ir):
        if len(qs) == 1 and nm != "gphase":
            runs.setdefault(qs[0], []).append(i)
        else:
            for q in qs:
                flush(q)
    for q in list(runs):
        flush(q)
    out = []
    for i, g in enumerate(ir):
        if i in repl:
            out.extend(repl[i])
        elif i not in drop:
            out.append(g)
    return out, saved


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


# ================================================================================================ CX blocks (frameshare-002, copied without change)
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


# ================================================================================================ phase-polynomial regions (new)
# A region is a run of cx / p / rz / rzz / cp / cz (and ry on wires that are only cx targets) on at most PPR_MAXW
# wires, gathered across gates that commute with it (frameshare-002's rules).  Its operator is x -> A x times
# exp(-i/2 sum_m theta_m (-1)^{m.x}); every rotation parameter is an independent symbol, so theta_m is a signed sum
# of parameters (structural zero test) and every decision reads gate names and wires only.
PPR_MAXW = 4
PPR_LIMIT = 20000          # A* expansions per region (a structural cap: the same regions give up at every angle set)
PPR_ZG = ("p", "rz")
PPR_DG2 = ("rzz", "cp", "cz")
PPR_REG = {"cx", "p", "rz", "ry", "rzz", "cp", "cz"}


def _pcomm(g, h):
    """Structural commutation of two gates (frameshare-002's _comm plus ry with ry on one wire)."""
    if g[0] == "ry" and h[0] == "ry":
        return True
    return _comm(g, h)


class PEx:
    """sum_j coef_j * var_j + const, exact fraction coefficients (structural zero test)."""
    __slots__ = ("c", "k")

    def __init__(self, c=None, k=0.0):
        self.c = {j: v for j, v in (c or {}).items() if v != 0}
        self.k = float(k)

    def add(self, o, f=1):
        f = Fraction(f)
        c = dict(self.c)
        for j, v in o.c.items():
            c[j] = c.get(j, Fraction(0)) + f * v
        return PEx(c, self.k + float(f) * o.k)

    def zero(self):
        return not self.c and abs(math.remainder(self.k, 4 * PI)) < 1e-12

    def val(self, vals):
        return sum(float(v) * vals[j] for j, v in self.c.items()) + self.k


def _pframe(fr, g):
    """Frames of the region wires after adding g ('Z', 'Y' or 'T' = cx target only so far), or None (conflict)."""
    nm, qs = g[0], [int(q) for q in g[1]]
    f = dict(fr)
    if nm == "cx":
        c, t = qs
        if f.get(c) == "Y":
            return None
        f[c] = "Z"
        if t not in f:
            f[t] = "T"
        return f
    if nm in PPR_ZG:
        if f.get(qs[0]) == "Y":
            return None
        f[qs[0]] = "Z"
        return f
    if nm == "ry":
        if f.get(qs[0]) == "Z":
            return None
        f[qs[0]] = "Y"
        return f
    if nm in PPR_DG2:
        for w in qs:
            if f.get(w) == "Y":
                return None
            f[w] = "Z"
        return f
    return None


def _panalyse(B, W):
    """(final rows of the GF(2) wire map, {parity mask: PEx}, parameter values) of region B on wires W."""
    pos = {q: i for i, q in enumerate(W)}
    rows = [1 << i for i in range(len(W))]
    terms, vals = {}, []

    def add(m, e, f=1):
        if m:
            terms[m] = terms.get(m, PEx()).add(e, f)

    for nm, qs, p in B:
        qs = [pos[int(q)] for q in qs]
        if nm == "cx":
            rows[qs[1]] ^= rows[qs[0]]
            continue
        if nm == "cz":
            e = PEx({}, PI)
        else:
            e = PEx({len(vals): Fraction(1)})
            vals.append(float(p))
        if nm in ("p", "rz", "ry"):                  # p(l) = e^{il/2} rz(l); ry in the rx(pi/2) frame is rz
            add(rows[qs[0]], e)
        elif nm == "rzz":
            add(rows[qs[0]] ^ rows[qs[1]], e)
        else:                                        # cp(l) / cz: l a b = l/4 (1 - z_a - z_b + z_a z_b)
            add(rows[qs[0]], e, Fraction(1, 2))
            add(rows[qs[1]], e, Fraction(1, 2))
            add(rows[qs[0]] ^ rows[qs[1]], e, Fraction(-1, 2))
    terms = {m: e for m, e in terms.items() if not e.zero()}
    return rows, terms, vals


def _psearch(n, target, masks, bound, limit):
    """A* over (wire map, parities applied): cx costs 1, a parity held by a wire is applied free, one held by a wire
    pair costs one rzz.  Heuristic max(parities left, wrong rows) (each step completes at most one parity and fixes
    at most one row).  Returns the op list of cost <= bound, or None."""
    k = len(masks)
    full = (1 << k) - 1
    tgt = tuple(target)

    def free(rows, done):
        rs = set(rows)
        for i, m in enumerate(masks):
            if not (done >> i) & 1 and m in rs:
                done |= 1 << i
        return done

    def hh(rows, done):
        return max(k - bin(done).count("1"), sum(1 for a, b in zip(rows, tgt) if a != b))

    r0 = tuple(1 << i for i in range(n))
    s0 = (r0, free(r0, 0))
    best, prev = {s0: 0}, {s0: None}
    heap = [(hh(*s0), 0, 0, s0)]
    cnt = tie = 0
    while heap:
        _f, ng, _t, s = heapq.heappop(heap)
        g = -ng
        if g > best.get(s, 1 << 30):
            continue
        rows, done = s
        if done == full and rows == tgt:
            ops = []
            while prev[s] is not None:
                s, op = prev[s]
                ops.append(op)
            return ops[::-1]
        cnt += 1
        if cnt > limit:
            return None
        nxt = []
        for c in range(n):
            for t in range(n):
                if c != t:
                    r = list(rows)
                    r[t] ^= r[c]
                    r = tuple(r)
                    nxt.append(((r, free(r, done)), ("cx", c, t)))
        for i, m in enumerate(masks):
            if not (done >> i) & 1:
                for a in range(n):
                    for b in range(a + 1, n):
                        if rows[a] ^ rows[b] == m:
                            nxt.append(((rows, done | 1 << i), ("rzz", a, b, i)))
        for s2, op in nxt:
            g2 = g + 1
            if g2 + hh(*s2) > bound or g2 >= best.get(s2, 1 << 30):
                continue
            best[s2] = g2
            prev[s2] = (s, op)
            tie += 1
            heapq.heappush(heap, (g2 + hh(*s2), -g2, tie, s2))
    return None


def _pemit(W, fr, ops, masks, exs, vals):
    n = len(W)
    rows = [1 << i for i in range(n)]
    done = [False] * len(masks)
    body = []

    def place_free():
        for i, m in enumerate(masks):
            if not done[i] and m in rows:
                body.append(("r1", rows.index(m), exs[i].val(vals)))
                done[i] = True
    place_free()
    for op in ops:
        if op[0] == "cx":
            rows[op[2]] ^= rows[op[1]]
            body.append(op)
            place_free()
        else:
            body.append(("rzz", op[1], op[2], exs[op[3]].val(vals)))
            done[op[3]] = True
    ywires = [i for i, q in enumerate(W) if fr.get(q) == "Y"]
    keep = {y for y in ywires
            if not any((it[0] == "cx" and it[1] == y) or (it[0] == "rzz" and y in it[1:3]) for it in body)}
    out = [("rx", [W[y]], PI / 2) for y in ywires if y not in keep]
    for it in body:
        if it[0] == "cx":
            out.append(("cx", [W[it[1]], W[it[2]]], None))
        elif it[0] == "rzz":
            out.append(("rzz", [W[it[1]], W[it[2]]], it[3]))
        else:
            out.append(("ry" if it[1] in keep else "rz", [W[it[1]]], it[2]))
    out += [("rx", [W[y]], -PI / 2) for y in ywires if y not in keep]
    return out


def _pmatrix(gl, W):
    """Dense unitary of a gate list on the wires W (little-endian, wire W[i] = bit i)."""
    n = len(W)
    pos = {q: i for i, q in enumerate(W)}
    U = np.eye(1 << n, dtype=complex)
    idx = np.arange(1 << n)
    for nm, qs, p in gl:
        qs = [pos[int(q)] for q in qs]
        if nm == "cx":
            U = U[idx ^ (((idx >> qs[0]) & 1) << qs[1])]
        elif nm in PPR_DG2:
            ba, bb = (idx >> qs[0]) & 1, (idx >> qs[1]) & 1
            if nm == "rzz":
                ph = np.exp(-0.5j * float(p) * (1 - 2 * (ba ^ bb)))
            elif nm == "cp":
                ph = np.exp(1j * float(p) * (ba & bb))
            else:
                ph = np.exp(1j * PI * (ba & bb))
            U = ph[:, None] * U
        else:
            ax = n - 1 - qs[0]
            U2 = U.reshape([2] * n + [1 << n])
            U2 = np.moveaxis(np.tensordot(m1(nm, p), U2, axes=([1], [ax])), 0, ax)
            U = U2.reshape(1 << n, 1 << n)
    return U


def _presynth(B, fr):
    orig = _n2(B)
    if orig < 2:
        return None
    W = sorted({int(q) for g in B for q in g[1]})
    rows, terms, vals = _panalyse(B, W)
    masks = sorted(terms)
    ops = _psearch(len(W), rows, masks, orig - 1, PPR_LIMIT)
    if ops is None:
        return None
    new = _pemit(W, fr, ops, masks, [terms[m] for m in masks], vals)
    if _n2(new) >= orig:
        return None
    U0, U1 = _pmatrix(B, W), _pmatrix(new, W)
    z = np.vdot(U1, U0) / U0.shape[0]
    if abs(abs(z) - 1) > 1e-9 or np.abs(U0 - z * U1).max() > 1e-9:
        raise RuntimeError("ppr: re-synthesised region is not exact")
    return new


def ppr(gates):
    """One sweep: gather regions greedily (as _regroup_cx does for CX blocks) and re-synthesise each."""
    out, B, before, after, fr = [], [], [], [], {}
    saved = 0

    def flush():
        nonlocal B, before, after, fr, saved
        if B:
            nb = _presynth(B, fr)
            if nb is not None:
                saved += _n2(B) - _n2(nb)
                B = nb
        out.extend(before)
        out.extend(B)
        out.extend(after)
        B, before, after, fr = [], [], [], {}

    for g in gates:
        g = (g[0], [int(q) for q in g[1]], g[2])
        if g[0] in PPR_REG:
            f2 = _pframe(fr, g)
            wq = {q for h in B for q in h[1]} | set(g[1])
            if B and f2 is not None and len(wq) <= PPR_MAXW and all(_pcomm(g, a) for a in after):
                B.append(g)
                fr = f2
                continue
            flush()
            B, fr = [g], _pframe({}, g)
            continue
        if B and all(_pcomm(g, h) for h in B) and all(_pcomm(g, a) for a in after):
            before.append(g)
        elif B:
            after.append(g)
        else:
            out.append(g)
    flush()
    return out, saved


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
    """The round-2 finish (finish-002's pass body)."""
    g, _ = pp.optimise(g)
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    for _ in range(10):
        k0 = _key(g)
        g, _ = slide(g)
        g, _ = merge_runs(g)
        g, _ = pp.optimise(g)
        g, _ = zy_fuse(g)
        g = _fuse(g)
        g, _ = merge_diag2(g)
        g, _ = cancel_cx_ext(g)
        g, _ = pp.optimise(g)
        if _key(g) == k0:
            break
    return g


def _f3_rewrite(ir, ctx):
    pp = ctx.c2x4.peephole
    g = [(nm, [int(q) for q in qs], p) for nm, qs, p in ir]
    best = g
    g = _finish(g, pp)
    for _ in range(6):
        h = _finish(_regroup_cx(g), pp)
        h, _ = ppr(h)
        h = _finish(h, pp)
        if _key(h) < _key(g):
            g = h
        else:
            break
    return g if _key(g) <= _key(best) else best


# ================================================================== part B: frame merge and depth schedule
# (frameshare-004's pass, unchanged; TOL / WINDOW renamed FS_TOL / FS_WINDOW)
TWOQ = ("cx", "cz", "cp", "rzz")
FS_TOL = 1e-13
PAIR_CANCEL = ("cx", "cz", "x")
MERGE_ADD = ("cp", "rzz", "p", "rz", "rx", "ry")
ITERS = 3
MODES = (0, 1, 2)
LAZY = True
FS_WINDOW = 10 ** 9      # no window: the one-qubit chain and the parent-order linearisation bound the support
CHAIN1Q = True
LINEARIZE = True


# ------------------------------------------------------------------ wire types
def _wtypes(g):
    nm, qs, p = g
    if nm == "cx":
        return ((qs[0], "Z"), (qs[1], "X"))
    if nm in ("cz", "cp", "rzz"):
        return ((qs[0], "Z"), (qs[1], "Z"))
    if nm in ("p", "rz"):
        return ((qs[0], "Z"),)
    if nm in ("x", "rx"):
        return ((qs[0], "X"),)
    if nm == "ry":
        return ((qs[0], "Y"),)
    if nm == "unitary" and len(qs) == 1:
        m = np.asarray(p, complex)
        if abs(m[0, 1]) < FS_TOL and abs(m[1, 0]) < FS_TOL:
            return ((qs[0], "Z"),)
        if abs(m[0, 0] - m[1, 1]) < FS_TOL and abs(m[0, 1] - m[1, 0]) < FS_TOL:
            return ((qs[0], "X"),)
        if abs(m[0, 0] - m[1, 1]) < FS_TOL and abs(m[0, 1] + m[1, 0]) < FS_TOL:
            return ((qs[0], "Y"),)
    return tuple((q, "O") for q in qs)


def _frames(ir, types):
    """per gate: {wire: frame id}; per wire: list of (type, [gate indices]) frames in order."""
    fid = [dict() for _ in ir]
    seq = {}
    for i in range(len(ir)):
        for w, T in types[i]:
            s = seq.setdefault(w, [])
            if s and s[-1][0] == T and T != "O":
                s[-1][1].append(i)
            else:
                s.append((T, [i]))
            fid[i][w] = len(s) - 1
    return fid, seq


# ------------------------------------------------------------------ cancel / merge inside shared frames
def _merge_once(ir):
    types = [_wtypes(g) for g in ir]
    fid, _ = _frames(ir, types)
    groups = {}
    for i, g in enumerate(ir):
        nm, qs, _ = g
        if nm not in PAIR_CANCEL and nm not in MERGE_ADD:
            continue
        wires = tuple(qs) if nm == "cx" else tuple(sorted(qs))
        key = (nm, wires, tuple(fid[i][w] for w in wires))
        groups.setdefault(key, []).append(i)
    drop, repl, changed = set(), {}, False
    for key, mem in groups.items():
        if len(mem) < 2:
            continue
        nm = key[0]
        changed = True
        if nm in PAIR_CANCEL:
            keep = mem[0] if len(mem) % 2 else None
            drop.update(m for m in mem if m != keep)
        else:
            tot = 0.0
            for m in mem:
                tot += float(ir[m][2])
            repl[mem[0]] = (nm, list(ir[mem[0]][1]), tot)
            drop.update(mem[1:])
    if not changed:
        return ir, False
    out = []
    for i, g in enumerate(ir):
        if i in drop:
            continue
        out.append(repl.get(i, g))
    return out, True


# ------------------------------------------------------------------ scheduling
def _depth(ir):
    level, d = {}, 0
    for nm, qs, _ in ir:
        if nm in TWOQ:
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d = max(d, lv)
    return d


def _preds(types, n):
    state = {}
    preds = [set() for _ in range(n)]
    for i in range(n):
        for w, T in types[i]:
            st = state.get(w)
            if st is None:
                state[w] = [T, [i], []]
                continue
            if T == st[0] and T != "O":
                st[1].append(i)
                preds[i].update(st[2])
            else:
                st[2] = st[1]
                st[1] = [i]
                st[0] = T
                preds[i].update(st[2])
    return preds


def _schedule(ir, mode):
    n = len(ir)
    types = [_wtypes(g) for g in ir]
    pr = _preds(types, n)
    if CHAIN1Q:
        prev = None
        for i in range(n):
            if len(types[i]) == 1 and ir[i][0] not in TWOQ and types[i][0][1] != "Z":
                if prev is not None:
                    pr[i].add(prev)
                prev = i
    succ = [[] for _ in range(n)]
    for i, p in enumerate(pr):
        for j in p:
            succ[j].append(i)
    w2 = [1 if g[0] in TWOQ else 0 for g in ir]
    tail = [0] * n
    for i in range(n - 1, -1, -1):
        tail[i] = w2[i] + max((tail[s] for s in succ[i]), default=0)
    rem = {}
    for g in ir:
        if g[0] in TWOQ:
            for q in g[1]:
                rem[q] = rem.get(q, 0) + 1
    nsucc2 = [sum(w2[s] for s in succ[i]) for i in range(n)]
    # a non-diagonal one-qubit gate that sits nearer to the next gate on its wire than to the previous one (in the
    # input list) is written out only when that next gate is (it is "held"); the others as soon as they are ready.
    # This keeps basis-opening gates late and basis-closing gates early, as in the parent.
    lazy = [False] * n
    if LAZY:
        last, prevw, nextw = {}, [None] * n, [None] * n
        for i in range(n):
            for w, _ in types[i]:
                if w in last:
                    prevw[i] = last[w]
                    nextw[last[w]] = i
                last[w] = i
        for i in range(n):
            if not w2[i] and len(types[i]) == 1 and types[i][0][1] != "Z":
                p, s = prevw[i], nextw[i]
                if s is not None and (p is None or s - i < i - p):
                    lazy[i] = True
    npred = [len(p) for p in pr]
    out, ready1, ready2, held = [], [], set(), set()
    for i in range(n):
        if npred[i] == 0:
            (ready2.add(i) if w2[i] else ready1.append(i))

    def done(i):
        for s in succ[i]:
            npred[s] -= 1
            if npred[s] == 0:
                (ready2.add(s) if w2[s] else ready1.append(s))

    def write(i):
        stack, order = [i], []
        while stack:                                    # held predecessors first (depth-first, deterministic)
            j = stack.pop()
            order.append(j)
            for k in sorted(pr[j], reverse=True):
                if k in held:
                    held.discard(k)
                    stack.append(k)
        # 'order' lists i and its held ancestors parents-after-children; write them in a topological order
        sub = set(order)
        indeg = {j: sum(1 for k in pr[j] if k in sub) for j in sub}
        q = sorted(j for j in sub if indeg[j] == 0)
        while q:
            j = q.pop(0)
            out.append(ir[j])
            for s in succ[j]:
                if s in sub:
                    indeg[s] -= 1
                    if indeg[s] == 0:
                        q.append(s)
                        q.sort()

    def flush1():
        while ready1:
            ready1.sort()
            i = ready1.pop(0)
            if lazy[i]:
                held.add(i)
            else:
                write(i)
            done(i)

    if mode == 0:
        key = (lambda i: (-tail[i], i))
    elif mode == 1:
        key = (lambda i: (-tail[i], -max(rem[q] for q in ir[i][1]), i))
    else:
        key = (lambda i: (-tail[i], -nsucc2[i], i))
    rank, r = [0] * n, 0
    for i in range(n):
        rank[i] = r
        r += w2[i]
    left = sorted(i for i in range(n) if w2[i])
    lp = 0
    sched = [False] * n
    flush1()
    while ready2:
        while lp < len(left) and sched[left[lp]]:
            lp += 1
        lim = rank[left[lp]] + FS_WINDOW
        used, layer = set(), []
        for i in sorted(ready2, key=key):
            if rank[i] >= lim:
                continue
            a, b = ir[i][1]
            if a in used or b in used:
                continue
            used.update((a, b))
            layer.append(i)
        for i in layer:
            sched[i] = True
            ready2.discard(i)
            for q in ir[i][1]:
                rem[q] -= 1
            write(i)
            done(i)
        flush1()
    while held:
        write_last = min(held)
        held.discard(write_last)
        write(write_last)
    if len(out) != n:
        return None
    return out


def _frame_signature(ir):
    """per wire: the sequence of (type, sorted gate identities) frames; identities are id() of the gate tuples."""
    types = [_wtypes(g) for g in ir]
    _, seq = _frames(ir, types)
    return {w: [(T, sorted(id(ir[i]) for i in mem)) for T, mem in s] for w, s in seq.items()}


def _reschedule(ir):
    best, bd = ir, _depth(ir)
    for mode in MODES:
        cur = ir
        for _ in range(ITERS):
            for rev in (False, True):
                src = list(reversed(cur)) if rev else cur
                s = _schedule(src, mode)
                if s is None:
                    break
                cur = list(reversed(s)) if rev else s
                d = _depth(cur)
                if d < bd:
                    best, bd = cur, d
    if best is ir:
        return ir
    if LINEARIZE:
        best = _linearize(best, ir)
    if _depth(best) != bd or _frame_signature(best) != _frame_signature(ir):
        return ir
    return best


def _linearize(sched, ir):
    """Keep the per-wire gate order of `sched` (which fixes every gate's two-qubit level, hence the depth) and
    otherwise follow the input order: Kahn's algorithm on the per-wire precedence, smallest input index first."""

    pos = {id(g): k for k, g in enumerate(ir)}
    n = len(sched)
    idx = [pos[id(g)] for g in sched]
    last, succ, indeg = {}, [[] for _ in range(n)], [0] * n
    prev1 = None
    for k, g in enumerate(sched):
        for w in g[1]:
            if w in last:
                succ[last[w]].append(k)
                indeg[k] += 1
            last[w] = k
        if CHAIN1Q and len(g[1]) == 1 and _wtypes(g)[0][1] != "Z":
            if prev1 is not None:
                succ[prev1].append(k)
                indeg[k] += 1
            prev1 = k
    h = [(idx[k], k) for k in range(n) if indeg[k] == 0]
    heapq.heapify(h)
    out = []
    while h:
        _, k = heapq.heappop(h)
        out.append(sched[k])
        for s in succ[k]:
            indeg[s] -= 1
            if indeg[s] == 0:
                heapq.heappush(h, (idx[s], s))
    return out if len(out) == n else sched


# ================================================================== part C: the composite pass
def _fs_merge(body):
    for _ in range(10):
        body, ch = _merge_once(body)
        if not ch:
            break
    return body


def rewrite(ir, ctx):
    parent = [(nm, [int(q) for q in qs], p) for nm, qs, p in ir]
    body, phase, nph = [], 0.0, 0
    for nm, qs, p in parent:
        if nm == "gphase" or len(qs) == 0:
            phase += float(p) if p is not None else 0.0
            nph += 1
        else:
            body.append((nm, list(qs), p))
    g = _f3_rewrite(body, ctx)
    for _ in range(ALT_ROUNDS):
        h = _f3_rewrite(_fs_merge(list(g)), ctx)
        if _key(h) < _key(g):
            g = h
        else:
            break
    g = _fs_merge(list(g))
    g = _reschedule(g)
    if nph:
        g = list(g) + [("gphase", [], phase)]
    return g if _key(g) < _key(parent) else parent
