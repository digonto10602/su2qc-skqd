"""F4 native2q, second move: native fusion on symbolic parameters (constants known) and a free rccx control order.

SUMMARY: a segment program that rebuilds the parent chains of the best entries symbolically (the continued H3 terms from ctx.term_ir, each rotation parameter a_j + b_j theta_f with the exact float coefficients of its affine law read at theta = 0, 2^100, 2^101, so a parameter is a theta-independent constant iff b_j = 0; for two or more plaquettes also the r01-frameshare-001 corner merge, code copied, checked to be structural at a second angle set), picks for every certified rccx the outer control shared with the neighbouring uncompute / compute on the same flag, and then runs to a fixed point a one-qubit pass per wire (phase, same-axis and h.h / x.x merges; constant runs to their shortest named form, no s / sdg / unitary), a commutation pass (cx.cx, cz.cz cancel and cp / rzz merge across gates that commute with them) and the r01-native2q-001 c-diagonal same-pair fusion with constant branch rotations dropped (multiples of 2 pi) or folded into the Clifford frame (multiples of pi / 2); the cheaper of the plain and the frameshare front end is emitted at the case's angles.
WHY: every rewrite is an operator identity for all angles (one-qubit products, CX / CZ involution, commuting factors, the 001 block identity checked as a 4x4 matrix at build time) except the rccx control swap, rccx(q0,q1;t) = rccx(q1,q0;t) (-1)^{t (q0 xor q1)}, whose sign is +1 on every valid input because the flag is |0> before a certified compute and equals q0 q1 before a certified uncompute (it is |0> at the next term boundary, where every ancilla is |0> by the exactness of the term circuits); decisions read only gate names, wires, slopes b_j and theta-independent constants, and every emitted parameter is an exact rational combination of the a_j + b_j theta_f, so the gate list is one list for all angle sets and affine in them.
DISCOVERY: rccx(q0,q1;t) and rccx(q1,q0;t) differ only by (-1)^{t (q0 xor q1)}, which is +1 on t = 0 and on t = q0 q1, so the outer control of a compute from a clean flag or of an uncompute to a clean flag is free; choosing the control shared with the neighbouring rccx on the same flag makes uncompute.compute telescope to 4 CX (6 before, 5 with 001's rzz(0)): 2x3 HPD layer 445 -> 438, 2x4 HPD layer 758 -> 746, 2x4 plaq1 160 -> 149, 2x3 hop2>hop3 98 -> 96.
DISCOVERY: with the slopes of the affine laws known, 001's rzz(0) gates vanish and the constant one-qubit runs shrink (2x3 HPD layer n_1q 801 -> 669, 2x4 HPD layer 1361 -> 1094) with no two-qubit cost; the nested corner flags t2 of consecutive plaquette corner blocks share their outer control t1 but cannot telescope, because the t1 recompute sits between them.
DISCOVERY: the evaluator's noise step (traj_sparse._u1, used for -ln P0) has no s / sdg gate although the spec lists both; a program that emits them fails with ValueError, so emit p(+-pi/2).
"""
FAMILY = "native2q"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["rzz_as_cx_rz_cx", "cry_as_rzz", "z_ry_z", "exp_conj_frame", "RZZ_mul_RZZ", "RZZ_comm", "CZ_mul_CZ",
         "kron_disjoint_comm", "cx_comm_cx", "cx_comm_diagonal_of_indep", "cx_comm_flip_target", "cx_involutive",
         "ht_mul_ht", "xt_mul_xt", "relphase_cancel", "agree_on_reachable_n", "compose_exact_on_invariant",
         "diagonal_mulVec_single"]

import cmath
import math
from fractions import Fraction

import numpy as np

PI = math.pi
TOL = 1e-9
BIG1 = 2.0 ** 100
BIG2 = 2.0 ** 101
I2 = np.eye(2, dtype=complex)
PX = np.array([[0, 1], [1, 0]], dtype=complex)
PY = np.array([[0, -1j], [1j, 0]], dtype=complex)
PZ = np.array([[1, 0], [0, -1]], dtype=complex)
PAULI = {"X": PX, "Y": PY, "Z": PZ}
HM = (PX + PZ) / math.sqrt(2)
SM = np.diag([1, 1j])
SDM = np.diag([1, -1j])
CONST_1Q = {"h": HM, "x": PX, "s": SM, "sdg": SDM}
DIAG_PHASE = {"s": PI / 2, "sdg": -PI / 2}
TWO_Q = ("cx", "cz", "cp", "rzz")
ROT_AXIS = {"rz": "Z", "ry": "Y", "rx": "X"}
AX_GATE = {"Z": "rz", "Y": "ry", "X": "rx"}
VFRAME = {"Z": I2, "X": HM, "Y": np.array([[1, -1j], [-1j, 1]], dtype=complex) / math.sqrt(2)}
DIAG1 = ("p", "rz", "s", "sdg")


# ------------------------------------------------------------------------------------------------ affine expressions
class Ex:
    """sum_f coef_f * theta_f + const; coefficients exact fractions of the law's float slopes, const a float."""
    __slots__ = ("c", "k")

    def __init__(self, c=None, k=0.0):
        self.c = {j: v for j, v in (c or {}).items() if v != 0}
        self.k = float(k)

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

    def val(self, th):
        return sum(float(v) * th[j] for j, v in self.c.items()) + self.k


def _wz(x, per):
    return abs(math.remainder(x, per)) < TOL


def _cz0(ex, per):
    """theta-independent and zero modulo per."""
    return ex.const() and _wz(ex.k, per)


def _quarter(ex):
    """k if ex is a theta-independent k pi/2, else None."""
    if not ex.const():
        return None
    q = ex.k / (PI / 2)
    k = round(q)
    return k % 8 if abs(q - k) < 1e-9 else None


# ------------------------------------------------------------------------------------------------ matrices
def _rot(ax, a):
    return math.cos(a / 2) * I2 - 1j * math.sin(a / 2) * PAULI[ax]


def _matrix_1q(nm, p):
    if nm in CONST_1Q:
        return CONST_1Q[nm]
    if nm == "unitary":
        return np.asarray(p, dtype=complex)
    if nm == "p":
        return np.diag([1, cmath.exp(1j * float(p))])
    return _rot(ROT_AXIS[nm], float(p))


def _matrix_2q(nm, qs, p, a, b):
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


def _num(ex, th):
    if ex is None:
        return None
    if isinstance(ex, Ex):
        return ex.val(th)
    return ex


def _block_matrix(gates, a, b, th):
    U = np.eye(4, dtype=complex)
    for nm, qs, ex in gates:
        p = _num(ex, th)
        if len(qs) == 2:
            G = _matrix_2q(nm, qs, p, a, b)
        elif qs[0] == a:
            G = np.kron(_matrix_1q(nm, p), I2)
        else:
            G = np.kron(I2, _matrix_1q(nm, p))
        U = G @ U
    return U


def _prop(A, B):
    z = np.vdot(A, B) / A.shape[0]
    return abs(abs(z) - 1) < 1e-9 and np.abs(B - z * A).max() < 1e-9


# ------------------------------------------------------------------------------------------------ named constant 1q forms
def _zyz(M):
    """M = phase * p(a) ry(b) p(c) (time order p(c) first): (a, b, c)."""
    M = M / cmath.sqrt(np.linalg.det(M))
    b = 2 * math.atan2(abs(M[1, 0]), abs(M[0, 0]))
    if abs(M[0, 0]) < 1e-12:
        apc, amc = 0.0, 2 * cmath.phase(M[1, 0])
    elif abs(M[1, 0]) < 1e-12:
        apc, amc = 2 * cmath.phase(M[1, 1]), 0.0
    else:
        apc = 2 * cmath.phase(M[1, 1])
        amc = 2 * cmath.phase(M[1, 0])
    return (apc + amc) / 2, b, (apc - amc) / 2


def _const_forms(M):
    r = _const_forms0(M)
    if not _prop(_list_matrix(r, {}), M):
        raise RuntimeError("native2q-002: constant form is wrong")
    return r


def _const_forms0(M):
    """Shortest named gate list (time order, entries (nm, Ex or None)) equal to M up to phase; no `unitary`."""
    cands = [[]]
    for nm in ("h", "x"):
        cands.append([(nm, None)])
    out = []
    for c in cands:
        G = I2
        for nm, _ in c:
            G = CONST_1Q[nm] @ G
        if _prop(G, M):
            return c
    if abs(M[0, 1]) < 1e-12 and abs(M[1, 0]) < 1e-12:
        return [("p", Ex({}, cmath.phase(M[1, 1] / M[0, 0])))]
    for ax in ("Y", "X"):
        P = PAULI[ax]
        c0 = np.trace(M) / 2
        c1 = np.trace(P @ M) / 2
        # M = e^{i g} (cos(a/2) I - i sin(a/2) P)  <=> c0 = e^{ig} cos, c1 = -i e^{ig} sin
        if abs(c0) > 1e-12:
            g = cmath.phase(c0)
        else:
            g = cmath.phase(1j * c1)
        cc = (c0 * cmath.exp(-1j * g))
        ss = (1j * c1 * cmath.exp(-1j * g))
        if abs(cc.imag) < 1e-10 and abs(ss.imag) < 1e-10:
            a_y = 2 * math.atan2(ss.real, cc.real)
            if _prop(_rot(ax, a_y), M):
                return [(AX_GATE[ax], Ex({}, a_y))]
    for c in ([("h", None)], [("x", None)]):
        G = CONST_1Q[c[0][0]]
        for order in (0, 1):
            R = M @ G.conj().T if order == 0 else G.conj().T @ M      # M = R G (G first) or M = G R (R first)
            if abs(R[0, 1]) < 1e-12 and abs(R[1, 0]) < 1e-12:
                pe = ("p", Ex({}, cmath.phase(R[1, 1] / R[0, 0])))
                cand = c + [pe] if order == 0 else [pe] + c
                out.append(cand)
    if out:
        return out[0]
    a, b, c = _zyz(M)
    res = [("p", Ex({}, c)), ("ry", Ex({}, b)), ("p", Ex({}, a))]
    if not _prop(_list_matrix(res, {}), M):
        raise RuntimeError("native2q-002: ZYZ form failed")
    return [g for g in res if not (g[0] == "p" and _wz(g[1].k, 2 * PI))]


def _list_matrix(lst, th):
    G = I2
    for nm, ex in lst:
        G = _matrix_1q(nm, _num(ex, th)) @ G
    return G


# ------------------------------------------------------------------------------------------------ pass A: one-qubit runs
def _elem(nm, ex):
    """Canonical element of a one-qubit gate: ('Z', Ex) phase p, ('Y'|'X', Ex) rotation, ('C', name) constant."""
    if nm == "p":
        return ["Z", ex]
    if nm == "rz":
        return ["Z", ex]                     # rz(e) = e^{-i e / 2} p(e)
    if nm == "s":
        return ["Z", Ex({}, PI / 2)]
    if nm == "sdg":
        return ["Z", Ex({}, -PI / 2)]
    if nm in ("ry", "rx"):
        return [ROT_AXIS[nm], ex]
    if nm in ("h", "x"):
        return ["C", nm]
    raise ValueError(f"native2q-002: unexpected one-qubit gate {nm}")


def _elem_const(e):
    return e[0] == "C" or e[1].const()


def _elem_matrix(e):
    if e[0] == "C":
        return CONST_1Q[e[1]]
    if e[0] == "Z":
        return np.diag([1, cmath.exp(1j * e[1].k)])
    return _rot(e[0], e[1].k)


def _elem_gates(e):
    if e[0] == "C":
        return [(e[1], None)]
    ex = e[1]
    if e[0] == "Z":
        if _cz0(ex, 2 * PI):
            return []
        return [("p", ex)]
    if _cz0(ex, 2 * PI):
        return []                            # R(2 pi k) = +-1
    return [(AX_GATE[e[0]], ex)]


def _simplify_run(run):
    """run: list of (nm, Ex|None) in time order -> shorter equivalent list (up to phase)."""
    el = [_elem(nm, ex) for nm, ex in run]
    changed = True
    while changed:
        changed = False
        out = []
        for e in el:
            if out and out[-1][0] == e[0] and e[0] in ("Z", "Y", "X"):
                out[-1] = [e[0], out[-1][1] + e[1]]
                changed = True
            elif out and out[-1][0] == "C" and e[0] == "C" and out[-1][1] == e[1]:
                out.pop()
                changed = True
            else:
                out.append(e)
        el2 = []
        for e in out:
            if e[0] != "C" and _cz0(e[1], 2 * PI):
                changed = True
                continue
            el2.append(e)
        el = el2
    # constant sub-runs: shortest named form
    res = []
    i = 0
    while i < len(el):
        if not _elem_const(el[i]):
            res += _elem_gates(el[i])
            i += 1
            continue
        j = i
        while j < len(el) and _elem_const(el[j]):
            j += 1
        seg = el[i:j]
        cur = []
        for e in seg:
            cur += _elem_gates(e)
        M = I2
        for e in seg:
            M = _elem_matrix(e) @ M
        alt = _const_forms(M)
        res += alt if len(alt) < len(cur) else cur
        i = j
    return res


def pass_1q(gates):
    out = []
    pend = {}
    order = []

    def flush(w):
        run = pend.pop(w, None)
        if run:
            for nm, ex in _simplify_run(run):
                out.append((nm, (w,), ex))

    for g in gates:
        nm, qs, ex = g
        if len(qs) == 1:
            pend.setdefault(qs[0], []).append((nm, ex))
            continue
        for q in qs:
            flush(q)
        out.append(g)
    for w in sorted(pend):
        flush(w)
    return out


# ------------------------------------------------------------------------------------------------ pass B: cancellation
def _acts_z(h, w):
    """Gate h acts on wire w only through its Z basis."""
    nm, qs, _ = h
    if len(qs) == 1:
        return nm in DIAG1
    if nm == "cx":
        return qs[0] == w
    return nm in ("cz", "cp", "rzz")


def _acts_x(h, w):
    """Gate h acts on wire w only through X (commutes with X_w)."""
    nm, qs, _ = h
    if len(qs) == 1:
        return nm in ("x", "rx")
    return nm == "cx" and qs[1] == w


def _commutes(g, h):
    nm, qs, _ = g
    sh = set(qs) & set(h[1])
    if not sh:
        return True
    if nm == "cx":
        c, t = qs
        if len(sh) == 2:
            return False
        w = sh.pop()
        return _acts_z(h, c) if w == c else _acts_x(h, t)
    # diagonal two-qubit gate
    if len(h[1]) == 2 and set(h[1]) == set(qs):
        return h[0] in ("cz", "cp", "rzz")
    return all(_acts_z(h, w) for w in sh)


def _same(g, h):
    if g[0] != h[0]:
        return False
    if g[0] == "cx":
        return tuple(g[1]) == tuple(h[1])
    return set(g[1]) == set(h[1])


def pass_cancel(gates):
    gates = list(gates)
    n = len(gates)
    alive = [True] * n
    changed = 0
    for i in range(n):
        g = gates[i]
        if not alive[i] or len(g[1]) != 2:
            continue
        for j in range(i + 1, n):
            if not alive[j]:
                continue
            h = gates[j]
            if not set(h[1]) & set(g[1]):
                continue
            if len(h[1]) == 2 and _same(g, h):
                if g[0] in ("cx", "cz"):
                    alive[i] = alive[j] = False
                    changed += 2
                else:
                    s = g[2] + h[2]
                    per = 2 * PI
                    alive[i] = False
                    if _cz0(s, per):
                        alive[j] = False
                        changed += 2
                    else:
                        gates[j] = (h[0], h[1], s)
                        changed += 1
                break
            if not _commutes(g, h):
                break
    return [g for g, a in zip(gates, alive) if a], changed


# ------------------------------------------------------------------------------------------------ pass C: 001 fusion
class Branch:
    """e^{i g} R_{a_m}(e_m) ... R_{a_1}(e_1) C (rots[0] acts first), C a constant 2x2 matrix."""

    def __init__(self):
        self.g = Ex()
        self.rots = []
        self.C = I2.copy()
        self.ok = True

    def const(self, G, upto=None):
        k = len(self.rots) if upto is None else upto
        new = []
        for ax, e in self.rots[:k]:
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
        self.rots = new + self.rots[k:]
        self.C = G @ self.C
        self._merge()

    def rot(self, ax, e):
        self.rots.append((ax, e))
        self._merge()

    def phase(self, e):
        self.g = self.g + e

    def _merge(self):
        while True:
            out = []
            for ax, e in self.rots:
                if out and out[-1][0] == ax:
                    out[-1] = (ax, out[-1][1] + e)
                else:
                    out.append((ax, e))
            self.rots = out
            hit = None
            for i, (ax, e) in enumerate(self.rots):
                q = _quarter(e)
                if q is not None:
                    hit = (i, ax, q)
                    break
            if hit is None:
                return
            i, ax, q = hit
            del self.rots[i]
            if q % 4 == 0:
                if q == 4:
                    self.g = self.g.plus(PI)
                continue
            # R_ax(q pi/2) is a Clifford: move it right through rots[:i] into C
            G = _rot(ax, q * PI / 2)
            k = i
            new = []
            for ax2, e2 in self.rots[:k]:
                M = G @ PAULI[ax2] @ G.conj().T
                h2 = None
                for ax3, P3 in PAULI.items():
                    for sg in (1, -1):
                        if np.abs(M - sg * P3).max() < TOL:
                            h2 = (ax3, sg)
                new.append((h2[0], e2 if h2[1] > 0 else -e2))
            self.rots = new + self.rots[k:]
            self.C = G @ self.C


def _analyse(win, c, t):
    B = [Branch(), Branch()]
    for nm, qs, ex in win:
        if len(qs) == 2:
            if nm == "cx":
                if qs[0] != c:
                    return None
                B[1].const(PX)
            elif nm == "cz":
                B[1].const(PZ)
            elif nm == "cp":
                B[1].rot("Z", ex)
                B[1].phase(ex.scale(Fraction(1, 2)))
            elif nm == "rzz":
                B[0].rot("Z", ex)
                B[1].rot("Z", -ex)
            else:
                return None
        elif qs[0] == c:
            if nm == "p":
                B[1].phase(ex)
            elif nm == "rz":
                e = ex.scale(Fraction(1, 2))
                B[0].phase(-e)
                B[1].phase(e)
            elif nm in DIAG_PHASE:
                B[1].phase(Ex({}, DIAG_PHASE[nm]))
            else:
                return None
        else:
            if nm == "p":
                for br in B:
                    br.rot("Z", ex)
                    br.phase(ex.scale(Fraction(1, 2)))
            elif nm in ROT_AXIS:
                for br in B:
                    br.rot(ROT_AXIS[nm], ex)
            elif nm in CONST_1Q:
                for br in B:
                    br.const(CONST_1Q[nm])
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
    Qs = [q for q in ("X", "Z", "Y") if q != P]
    for e in (0, 1):
        for kq in range(4):
            kap = kq * PI / 2
            R = _rot(P, kap)
            for Q in (Qs[:1] if e else [None]):
                M = R @ PAULI[Q] if e else R
                z = np.vdot(M, D) / 2
                if abs(abs(z) - 1) < TOL and np.abs(D - z * M).max() < TOL:
                    return e, kap, cmath.phase(z), Q
    return None


def _synth(B, P, c, t):
    if P is None:
        for P2 in ("Z", "X", "Y"):
            r = _synth(B, P2, c, t)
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
        for nm, x in _simplify_run([(AX_GATE[ax], ex)]):
            out.append((nm, (q,), x))

    def const(q, M):
        for nm, p in _const_forms(M):
            out.append((nm, (q,), p))

    V = VFRAME[P]
    if e == 0:
        m = (psi0 + psi1).scale(Fraction(1, 2))
        d = (psi0 - psi1).scale(Fraction(1, 2))
        if _cz0(d, 2 * PI):
            const(t, B0.C)
            rot(t, P, m)
        elif _cz0(d, PI):
            const(t, B0.C)
            rot(t, P, m.plus(PI))
            dg = dg.plus(PI)
        else:
            const(t, V @ B0.C)
            out.append(("rzz", (c, t), d))
            rot(t, "Z", m)
            const(t, V.conj().T)
    else:
        bpre = (psi0 - psi1).scale(Fraction(1, 2))
        bpost = (psi0 + psi1).scale(Fraction(1, 2))
        const(t, B0.C)
        rot(t, P, bpre)
        if Q == "X":
            out.append(("cx", (c, t), None))
        elif Q == "Z":
            out.append(("cz", (c, t), None))
        else:
            out += [("p", (t,), Ex({}, -PI / 2)), ("cx", (c, t), None), ("p", (t,), Ex({}, PI / 2))]
        rot(t, P, bpost)
    if not _cz0(dg, 2 * PI):
        out.append(("p", (c,), dg))
    return out


def _n2(g):
    return sum(1 for x in g if len(x[1]) == 2)


def _try_window(ir, idx, a, b, th, ctrls=None):
    win = [ir[i] for i in idx]
    best = None
    for c, t in ((a, b), (b, a)):
        if ctrls is not None and c not in ctrls:
            continue
        r = _analyse(win, c, t)
        if r is None:
            continue
        rep = _synth(r[0], r[1], c, t)
        if rep is None:
            continue
        if best is None or (_n2(rep), len(rep)) < (_n2(best), len(best)):
            best = rep
    if best is None:
        return None
    U0, U1 = _block_matrix(win, a, b, th), _block_matrix(best, a, b, th)
    if not _prop(U1, U0):
        raise RuntimeError(f"native2q-002: replacement of the run at {idx[0]} on ({a},{b}) is not exact")
    return best


def _c_diagonal(g, c):
    nm, qs, _ = g
    if nm == "cx":
        return qs[0] == c
    return nm in ("cz", "cp", "rzz")


def pass_fuse(ir, th):
    n = len(ir)
    removed = [False] * n
    insert = {}
    changed = 0
    for i0 in range(n):
        nm, qs, _ = ir[i0]
        if len(qs) != 2 or removed[i0]:
            continue
        a, b = qs
        pair = {a, b}
        best = None
        for c, t in ((a, b), (b, a)):
            twos, ones, skipped = [i0], [], []
            for j in range(i0 + 1, n):
                qj = ir[j][1]
                if not pair & set(qj):
                    continue
                if removed[j]:
                    break
                if len(qj) == 2:
                    if set(qj) == pair:
                        twos.append(j)
                        continue
                    if t not in qj and _c_diagonal(ir[j], c):
                        skipped.append(j)
                        continue
                    break
                ones.append(j)
            for k in range(len(twos), 1, -1):
                if best is not None and k - best[0] <= 0:
                    break
                last = twos[k - 1]
                idx = sorted(twos[:k] + [j for j in ones if j < last])
                ctr = [c] if any(j < last for j in skipped) else None
                rep = _try_window(ir, idx, a, b, th, ctr)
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


# ================================================================================================ frameshare front end
# Copied from compress_h/programs/spinnet-bulk/frameshare/001-plaq-corner-merge.py (r01-frameshare-001, the first
# element of the best chain of the plaquette pair / HPD cases), functions renamed _fs_*, the term circuits passed in.
# It reads only theta-independent constants (rccx phases, recoupling ry) and copies every other parameter object.
# ------------------------------------------------------------------------------------------------ parsing
def _fs_is_rccx(ir, i):
    """rccx macro of the H3 IR at position i: h t, p, cx(q1,t), p, cx(q0,t), p, cx(q1,t), p, h t -> (q0, q1, t)."""
    if i + 9 > len(ir):
        return None
    g = ir[i:i + 9]
    names = [x[0] for x in g]
    if names != ["h", "p", "cx", "p", "cx", "p", "cx", "p", "h"]:
        return None
    t = g[0][1][0]
    if g[8][1][0] != t or any(x[1][-1] != t for x in g):
        return None
    q1, q0 = g[2][1][0], g[4][1][0]
    if g[6][1][0] != q1:
        return None
    pv = [float(g[k][2]) for k in (1, 3, 5, 7)]
    if max(abs(pv[0] - PI / 4), abs(pv[1] + PI / 4), abs(pv[2] - PI / 4), abs(pv[3] + PI / 4)) > 1e-9:
        return None
    return (q0, q1, t)


def _fs_parse_corner(ir, i):
    """One forward corner block starting at i: rccx(a,b,t1) rccx(t1,c,t2) [cz(t2,v)] [cry(t2,v)] rccx(t2,v,cb)
    rccx(t1,c,t2) rccx(a,b,t1).  Returns (dict, next index)."""
    r0 = _fs_is_rccx(ir, i)
    r1 = _fs_is_rccx(ir, i + 9)
    if r0 is None or r1 is None:
        raise ValueError(f"corner block not found at {i}")
    a, b, t1 = r0
    if r1[0] != t1:
        raise ValueError("corner block: second rccx does not read t1")
    c, t2 = r1[1], r1[2]
    j = i + 18
    kz = 0
    if ir[j][0] == "cz":
        kz = 1
        v = ir[j][1][1]
        if ir[j][1][0] != t2:
            raise ValueError("corner block: cz not on t2")
        j += 1
    alpha = 0.0
    if ir[j][0] == "ry":
        v = ir[j][1][0]
        g = ir[j:j + 4]
        if [x[0] for x in g] != ["ry", "cx", "ry", "cx"] or g[1][1] != [t2, v] or g[3][1] != [t2, v] or \
                abs(float(g[0][2]) + float(g[2][2])) > 1e-9:
            raise ValueError("corner block: cry pattern")
        alpha = float(g[0][2])
        j += 4
    r2 = _fs_is_rccx(ir, j)
    if r2 is None or r2[0] != t2:
        raise ValueError("corner block: corner-bit rccx")
    v2, cb = r2[1], r2[2]
    if (kz or alpha) and v2 != v:
        raise ValueError("corner block: vertex wire")
    v = v2
    j += 9
    if _fs_is_rccx(ir, j) != r1 or _fs_is_rccx(ir, j + 9) != r0:
        raise ValueError("corner block: uncompute")
    j += 18
    # forward frame on v (controlled on abc):  Ry(2 alpha) . Z^kz   (cz first, then cry)
    return {"a": a, "b": b, "c": c, "v": v, "cb": cb, "t1": t1, "t2": t2, "kz": kz, "phi": 2.0 * alpha,
            "start": i, "stop": j}, j


def _fs_check_tail_corner(ir, i, f):
    """The inverse of the forward block f at position i: rccx rccx rccx(cb) [cry(-phi)] [cz] rccx rccx."""
    r0, r1 = (f["a"], f["b"], f["t1"]), (f["t1"], f["c"], f["t2"])
    if _fs_is_rccx(ir, i) != r0 or _fs_is_rccx(ir, i + 9) != r1 or _fs_is_rccx(ir, i + 18) != (f["t2"], f["v"], f["cb"]):
        raise ValueError(f"tail corner at {i}: compute part")
    j = i + 27
    if f["phi"] != 0.0:
        g = ir[j:j + 4]
        if [x[0] for x in g] != ["ry", "cx", "ry", "cx"] or g[1][1] != [f["t2"], f["v"]] or \
                abs(float(g[0][2]) - f["phi"] / 2) > 1e-9 and abs(float(g[0][2]) + f["phi"] / 2) > 1e-9:
            raise ValueError(f"tail corner at {i}: cry")
        j += 4
    if f["kz"]:
        if ir[j][0] != "cz" or ir[j][1] != [f["t2"], f["v"]]:
            raise ValueError(f"tail corner at {i}: cz")
        j += 1
    if _fs_is_rccx(ir, j) != r1 or _fs_is_rccx(ir, j + 9) != r0 or j + 18 != i + f["stop"] - f["start"]:
        raise ValueError(f"tail corner at {i}: uncompute part")


def _fs_ry(phi):
    c, s = math.cos(phi / 2), math.sin(phi / 2)
    return np.array([[c, -s], [s, c]])


def _fs_frame(blk):
    return _fs_ry(blk["phi"]) @ np.diag([1.0, -1.0 if blk["kz"] else 1.0])


def _fs_parse_plaq(ctx, name, ir):
    """Split a continued plaquette term IR into forward corner blocks, gauge, inner, mirrored tail."""
    P = int(name[4:])
    w = ctx.fenc_terms.spinnet_wrap.solve(ctx.Lx, P)
    blocks, i = [], 0
    for _s in w["interior"]:
        blk, i = _fs_parse_corner(ir, i)
        blocks.append(blk)
    n_gauge = len(w["links"]) + int(w["const"])
    gauge = ir[i:i + n_gauge]
    if any(g[0] not in ("cz", "z", "p") for g in gauge):
        raise ValueError(f"{name}: gauge part not diagonal")
    head = i + n_gauge
    n = len(ir)
    # the tail is V_P^dag: the gauge gates reversed, then every corner block inverted, in reversed corner order
    tail = ir[n - head:]
    for k in range(n_gauge):
        if list(tail[k][1]) != list(gauge[n_gauge - 1 - k][1]) or tail[k][0] != gauge[n_gauge - 1 - k][0]:
            raise ValueError(f"{name}: tail gauge")
    for blk in blocks:
        _fs_check_tail_corner(ir, n - blk["stop"], blk)
    sites = list(w["interior"])
    return {"name": name, "P": P, "sites": sites, "blocks": dict(zip(sites, blocks)), "head": head,
            "n": n, "ir": ir, "gauge_n": n_gauge, "w": w}


# ------------------------------------------------------------------------------------------------ emission
def _fs_ucry3(ctrls, tgt, phi):
    """Ry(phi) on tgt iff all three ctrls are 1: Gray-code multiplexor, 8 cx + 8 ry."""
    gray = [k ^ (k >> 1) for k in range(8)]
    out = []
    for k in range(8):
        S = gray[k]
        th = phi / 8.0 * (-1) ** bin(S).count("1")
        out.append(("ry", [tgt], th))
        nxt = gray[(k + 1) % 8]
        bit = (S ^ nxt).bit_length() - 1
        out.append(("cx", [ctrls[bit], tgt], None))
    return out


def _fs_merged(bp, bq):
    """Tail block of P at a shared corner followed by the head block of Q (same corner wire bp['cb'])."""
    v, w = bp["v"], bp["cb"]
    Rm = _fs_frame(bq) @ _fs_frame(bp).T                      # first undo P's frame, then Q's frame
    k = 1 if np.linalg.det(Rm) < 0 else 0
    M = Rm @ np.diag([1.0, -1.0]) if k else Rm
    phi = 2.0 * math.atan2(M[1, 0], M[0, 0])
    if np.abs(_fs_ry(phi) - M).max() > 1e-12:
        raise ValueError("merged frame is not a rotation")
    out = [("p", [v], PI / 2)]
    if not k:
        out.append(("p", [w], PI))
    out.append(("cx", [v, w], None))
    out += _fs_ucry3([bp["a"], bp["b"], bp["c"]], v, phi)
    out.append(("cx", [v, w], None))
    out.append(("p", [v], -PI / 2))
    out.append(("p", [w], PI))
    return out


def _fs_relabel(ir, perm):
    return [(nm, [perm.get(q, q) for q in qs], p) for nm, qs, p in ir]


def _fs_build(ctx, terms):
    nd = ctx.n_data
    cbw = [nd + k for k in range(4)]
    items = []
    for f, ir in zip(ctx.factors, terms):
        ir = [(nm, list(qs), p) for nm, qs, p in ir]
        if f["kind"] == "plaq":
            items.append(("plaq", _fs_parse_plaq(ctx, f["name"], ir)))
        else:
            items.append(("other", ir))
    out = []
    pending = None                                       # parsed plaquette whose tail is not emitted yet
    for kind, it in items:
        if kind != "plaq":
            if pending is not None:
                out += pending["ir"][pending["n"] - pending["head"]:]
                pending = None
            out += [MARK] + it + [MARK]
            continue
        Q = it
        shared = [] if pending is None else [s for s in Q["sites"] if s in pending["sites"]]
        if pending is not None and not shared:
            out += pending["ir"][pending["n"] - pending["head"]:]
            pending = None
        if pending is None:
            out += [MARK] + Q["ir"][:Q["n"] - Q["head"]]          # head + inner of Q
            pending = Q
            continue
        P = pending
        # relabel Q's corner-bit wires so that the shared corners use P's wires
        perm = {}
        for s in shared:
            perm[Q["blocks"][s]["cb"]] = P["blocks"][s]["cb"]
        src = [q for q in cbw if q not in perm]
        dst = [q for q in cbw if q not in perm.values()]
        if len(src) != len(dst):
            raise ValueError("corner wires")
        for a_, b_ in zip(src, dst):
            perm[a_] = b_
        if sorted(perm) != sorted(perm.values()) or any(q not in cbw for q in perm):
            raise ValueError("relabelling is not a permutation of the corner wires")
        qir = _fs_relabel(Q["ir"], perm)
        Qp = dict(Q)
        Qp["ir"] = qir
        Qp["blocks"] = {s: dict(b, cb=perm.get(b["cb"], b["cb"])) for s, b in Q["blocks"].items()}
        for s in shared:
            bp, bq = P["blocks"][s], Qp["blocks"][s]
            if (bp["v"], frozenset((bp["a"], bp["b"], bp["c"]))) != (bq["v"], frozenset((bq["a"], bq["b"], bq["c"]))):
                raise ValueError(f"corner {s}: different links or vertex in {P['name']} and {Q['name']}")
        # middle: P's gauge^dag, P's unshared corner tails, merged shared corners, Q's unshared heads, Q's gauge
        pn, ph = P["n"], P["head"]
        ptail = P["ir"][pn - ph:]
        out += ptail[:P["gauge_n"]]
        for s in reversed(P["sites"]):
            if s in shared:
                continue
            b = P["blocks"][s]
            L = b["stop"] - b["start"]
            # the mirrored block occupies [pn - stop, pn - start) of P's ir
            out += P["ir"][pn - b["stop"]:pn - b["start"]]
            assert L > 0
        for s in shared:
            out += _fs_merged(P["blocks"][s], Qp["blocks"][s])
        for s in Q["sites"]:
            if s in shared:
                continue
            b = Qp["blocks"][s]
            out += qir[b["start"]:b["stop"]]
        qh = Q["head"]
        out += qir[qh - Q["gauge_n"]:qh]
        out += qir[qh:Q["n"] - qh]                       # inner of Q
        pending = Qp
    if pending is not None:
        out += pending["ir"][pending["n"] - pending["head"]:]
    return out + [MARK]



# ================================================================================================ rccx role choice
MARK = ("|", (), None)          # a point where every ancilla is |0> on every valid input (a term boundary)


def _cconst(ex, v):
    return isinstance(ex, Ex) and ex.const() and abs(ex.k - v) < 1e-12


def _rccx_at(ir, i):
    """rccx(q0, q1; t) of the H3 IR at i (symbolic): h, p(pi/4), cx(q1,t), p(-pi/4), cx(q0,t), p(pi/4), cx(q1,t),
    p(-pi/4), h, every gate on t and every phase a theta-independent constant -> (q0, q1, t)."""
    if i + 9 > len(ir):
        return None
    g = ir[i:i + 9]
    if [x[0] for x in g] != ["h", "p", "cx", "p", "cx", "p", "cx", "p", "h"]:
        return None
    t = g[0][1][0]
    if any(x[1][-1] != t for x in g) or len(g[0][1]) != 1 or len(g[8][1]) != 1:
        return None
    q1, q0 = g[2][1][0], g[4][1][0]
    if g[6][1][0] != q1 or q0 == q1 or t in (q0, q1):
        return None
    for k, v in ((1, PI / 4), (3, -PI / 4), (5, PI / 4), (7, -PI / 4)):
        if not _cconst(g[k][2], v):
            return None
    return q0, q1, t


def _zlike(g, w):
    """g acts on wire w only through its Z basis (w stays a computational-basis label)."""
    nm, qs, _ = g
    if len(qs) == 1:
        return nm in DIAG1
    if nm == "cx":
        return qs[0] == w
    return nm in ("cz", "cp", "rzz")


def _role_swap(ir, anc):
    """Choose the outer control of every certified rccx so that an uncompute and the next compute on the same flag
    share it; strip the markers.  Certified compute: the flag is |0> before it (a marker or a certified uncompute
    and no flag gate in between); certified uncompute: the flag is |0> after it (a marker follows with no flag gate
    in between), or it repeats the control pair of a certified compute with only Z-type gates on the flag and on
    both controls in between.  rccx(q0,q1;t) = rccx(q1,q0;t) . (-1)^{t (q0 xor q1)}, and the sign is +1 on t = 0
    and on t = q0 q1."""
    insts = []
    state = {t: "zero" for t in anc}
    last = {t: None for t in anc}            # last flag event since the previous marker: instance index or "gate"
    hist = {t: None for t in anc}            # last flag event (markers do not reset it): instance index or None

    def marker():
        for t in anc:
            if isinstance(last[t], int):
                insts[last[t]]["u"] = True
            state[t] = "zero"
            last[t] = None

    i = 0
    n = len(ir)
    while i < n:
        g = ir[i]
        if g[0] == "|":
            marker()
            i += 1
            continue
        r = _rccx_at(ir, i) if g[0] == "h" and g[1][0] in anc else None
        if r is not None:
            q0, q1, t = r
            k = len(insts)
            inst = {"i": i, "q0": q0, "q1": q1, "t": t, "c": False, "u": False, "strict": True,
                    "prev": hist[t]}
            insts.append(inst)
            st = state[t]
            if st == "zero":
                inst["c"] = True
                state[t] = ("and", k)
            elif isinstance(st, tuple) and insts[st[1]]["strict"] and \
                    {insts[st[1]]["q0"], insts[st[1]]["q1"]} == {q0, q1}:
                inst["u"] = True
                state[t] = "zero"
            else:
                state[t] = None
            last[t] = k
            hist[t] = k
            i += 9
            continue
        for w in g[1]:
            if w in anc:
                if not _zlike(g, w):
                    state[w] = None
                last[w] = "gate"
                hist[w] = None
            for t in anc:
                st = state[t]
                if isinstance(st, tuple) and w in (insts[st[1]]["q0"], insts[st[1]]["q1"]) and not _zlike(g, w):
                    insts[st[1]]["strict"] = False
        i += 1
    marker()
    # a certified compute whose flag history starts right after a certified uncompute on the same flag
    want = {}
    for k, B in enumerate(insts):
        a = B["prev"]
        if a is None or not B["c"] or not insts[a]["u"]:
            continue
        A = insts[a]
        SA, SB = {A["q0"], A["q1"]}, {B["q0"], B["q1"]}
        com = SA & SB
        if not com:
            continue
        s = A["q1"] if A["q1"] in com else min(com)
        if want.get(a, s) != s or want.get(k, s) != s:
            continue
        want[a] = s
        want[k] = s
    out = [list(g) for g in ir]
    for k, s in want.items():
        inst = insts[k]
        if inst["q1"] == s:
            continue
        i, q0, q1, t = inst["i"], inst["q0"], inst["q1"], inst["t"]
        out[i + 2] = ["cx", (q0, t), None]
        out[i + 4] = ["cx", (q1, t), None]
        out[i + 6] = ["cx", (q0, t), None]
    return [tuple(g) for g in out if g[0] != "|"], len([k for k, s in want.items() if insts[k]["q1"] != s])


# ------------------------------------------------------------------------------------------------ driver
def _cost(ir):
    depth = {}
    d2 = 0
    n2 = n1 = 0
    for nm, qs, _ in ir:
        if len(qs) == 2:
            n2 += 1
            d = max(depth.get(qs[0], 0), depth.get(qs[1], 0)) + 1
            depth[qs[0]] = depth[qs[1]] = d
            d2 = max(d2, d)
        elif nm != "gphase":
            n1 += 1
    return n2, d2, n1


def _symbolic_term(ctx, name, f):
    """Gate list of ctx.term_ir(name, .) with parameters a + b theta_f (exact float a, b of the affine law)."""
    g0 = ctx.term_ir(name, 0.0)
    g1 = ctx.term_ir(name, BIG1)
    g2 = ctx.term_ir(name, BIG2)
    out = []
    for (nm, qs, p0), (_, _, p1), (_, _, p2) in zip(g0, g1, g2):
        qs = tuple(int(q) for q in qs)
        if p0 is None:
            out.append((nm, qs, None))
            continue
        if not isinstance(p0, (int, float)):
            raise ValueError(f"native2q-002: non-scalar parameter on {nm}")
        a = float(p0)
        b1, b2 = float(p1) / BIG1, float(p2) / BIG2
        if b1 == b2 and b1 != 0.0:
            ex = Ex({f: Fraction(b1)}, a)
        elif float(p1) == a and float(p2) == a:
            ex = Ex({}, a)
        else:
            raise ValueError(f"native2q-002: slope of {nm} on {qs} in {name} not recovered exactly")
        out.append((nm, qs, ex))
    return out


def _optimise(ir, th):
    cur = ir
    for _ in range(12):
        before = (_n2(cur), len(cur))
        cur = pass_1q(cur)
        cur, _ = pass_cancel(cur)
        cur = pass_1q(cur)
        for _ in range(6):
            cur, ch = pass_fuse(cur, th)
            if not ch:
                break
        if (_n2(cur), len(cur)) == before:
            break
    return pass_1q(cur)


class SF(float):
    """A float parameter that carries its affine expression (attribute ex) through the copied front end."""


def _sf(v, ex):
    o = SF(v)
    o.ex = ex
    return o


def _numeric(sym, th):
    return [(nm, list(qs), None if ex is None else _sf(ex.val(th), ex)) for nm, qs, ex in sym]


def _back(ir):
    """Front-end output -> symbolic list: an SF keeps its expression, a new float is a constant."""
    out = []
    for nm, qs, p in ir:
        if p is None:
            ex = None
        elif isinstance(p, SF):
            ex = p.ex
        else:
            ex = Ex({}, float(p))
        out.append((nm, tuple(int(q) for q in qs), ex))
    return out


def _same_struct(A, B):
    """Two symbolic front-end outputs built at different angles: same gates, same expressions and constants."""
    if len(A) != len(B):
        return False
    for (n1, q1, e1), (n2, q2, e2) in zip(A, B):
        if n1 != n2 or q1 != q2 or (e1 is None) != (e2 is None):
            return False
        if e1 is not None and (e1.c != e2.c or e1.k != e2.k):
            return False
    return True


def build(ctx):
    th = {}
    terms = []
    for f, fac in enumerate(ctx.factors):
        th[f] = float(fac["theta"])
        terms.append(_symbolic_term(ctx, fac["name"], f))
    base = [g for t in terms for g in t]
    # the symbolic list reproduces the circuit under test at the case's angles
    ref = ctx.baseline_ir()
    if len(ref) != len(base):
        raise RuntimeError("native2q-002: symbolic baseline length differs")
    for (nm, qs, p), (nm2, qs2, ex) in zip(ref, base):
        if nm != nm2 or tuple(qs) != tuple(qs2):
            raise RuntimeError("native2q-002: symbolic baseline differs")
        if ex is not None and abs(math.remainder(float(p) - ex.val(th), 4 * PI)) > 1e-11:
            raise RuntimeError("native2q-002: symbolic baseline parameter differs")
    anc = set(range(int(ctx.n_data), int(ctx.n_wires)))
    marked = [MARK]
    for t in terms:
        marked += t + [MARK]
    fronts = [marked]
    if sum(1 for f in ctx.factors if f["kind"] == "plaq") >= 2:
        fs = _back(_fs_build(ctx, [_numeric(t, th) for t in terms]))
        th2 = {f: v + 0.5 + 0.25 * f for f, v in th.items()}
        fs2 = _back(_fs_build(ctx, [_numeric(t, th2) for t in terms]))
        if not _same_struct(fs, fs2):
            raise RuntimeError("native2q-002: frameshare front end is not structural")
        fronts.append(fs)
    best = None
    for fr in fronts:
        fr, _ = _role_swap(fr, anc)
        opt = _optimise(fr, th)
        if best is None or _cost(opt) < _cost(best):
            best = opt
    return [(nm, list(qs), None if ex is None else float(ex.val(th))) for nm, qs, ex in best]
