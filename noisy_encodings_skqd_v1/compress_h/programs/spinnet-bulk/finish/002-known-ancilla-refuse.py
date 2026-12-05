"""F1 finish, round 2: structural known-ancilla simplification at the segment ends, then native2q re-fusion.

SUMMARY: a pass on the best circuit of each case that walks forward from the segment start and backward from the segment end, where every ancilla is |0> on every valid state, keeps for each ancilla wire a known computational value while it only meets x (flip), phases (dropped as a global phase) and gates that use it through its Z basis (cx control -> identity or x on the target, cz / cp -> identity or a phase on the partner, rzz -> rz on the partner), stops the knowledge at any other gate, cancels x.x on one wire, and then re-runs the archived native2q same-pair c-diagonal fusion (code copied from r01-native2q-001) on the shorter list, repeated to a fixed point.
WHY: the parent is exact with ancillas |0> at both ends, so on every valid input an ancilla wire untouched by non-Z-type gates between an end and a gate holds a fixed basis value at that gate, where a controlled gate acts as identity or as its target gate and a phase as a global phase; the decisions read only gate names and wires (never a parameter value), every new parameter is an old one or its negative, and the native2q fusion is an operator identity for every angle checked as a 4x4 matrix at build time.
DISCOVERY: after frameshare and native2q the constant-0 corner-bit wires of the 2-valent corners are still Gray-code controls of the plaquette pivot multiplexors and AND-controls of the corner-copy rccx; with no knowledge of which parameters are constants, 2x3 plaq0>plaq1 goes 151 -> 139, the 2x3 HPD layer 445 -> 435 and 2x4 plaq2 98 -> 92; 2x4 plaq1 (no 2-valent corner) and every hop keep all their two-qubit gates.
DISCOVERY: the known-ancilla edits turn rccx(a, b; t) with one control known into cx(a, t) . x(t) . cx(a, t) runs under p phases on t, which the native2q c-diagonal fusion then shrinks to one rzz (2 further gates in 2x3 plaq0>plaq1), so the two steps must alternate to a fixed point.
"""
FAMILY = "finish"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["diagonal_mulVec_single", "kron_agree_of_support", "agree_on_reachable_n", "compose_exact_on_invariant",
         "xt_mul_xt", "rzz_as_cx_rz_cx", "cry_as_rzz", "z_ry_z", "exp_conj_frame", "RZZ_mul_RZZ", "kron_disjoint_comm",
         "cx_comm_cx", "cx_comm_diagonal_of_indep"]

import cmath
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


# ================================================================================================ the pass
def rewrite(ir, ctx):
    anc = list(range(int(ctx.n_data), int(ctx.n_wires)))
    cur = [(nm, [int(q) for q in qs], p) for nm, qs, p in ir]
    for _ in range(8):
        nxt = _fuse(_known_ancilla(cur, anc))
        if [(g[0], g[1]) for g in nxt] == [(g[0], g[1]) for g in cur]:
            break
        cur = nxt
    return nxt
