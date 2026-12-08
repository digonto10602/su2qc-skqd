"""F4 native2q, third move: path-sum-certified free rccx control order and native fusion, as a pass on the round-2 best circuits.

SUMMARY: a pass on the best circuit of each case that (i) finds every qiskit-form rccx block (h, p, cx, p, cx, p, cx, p, h on one flag wire, the four phases asserted to be +-pi/4), (ii) certifies the control swap of a block by a sum-over-paths tracking of every wire's computational value as an ANF polynomial over GF(2) in the input bits and path variables (from the segment start with ancillas 0, and again from the segment end; x / cx / Toffoli update it, diagonal gates and control uses keep it, any other gate gives a fresh path variable), (iii) gives two consecutive certified blocks on one flag a shared outer control and moves one block across the gap between them when its controls see only Z-type gates there, so that cx . p . h | h . p . cx telescopes (6 -> 4 CX per pair), and (iv) runs to a fixed point the r02-native2q-002 one-qubit-run, commutation-cancellation and r01-native2q-001 same-pair c-diagonal fusion passes (code copied) on symbolic parameters (every parent parameter an opaque variable; named gates, constant unitaries and the asserted rccx phases are constants), with one-qubit runs split at idle stretches of more than 6 gates and every merged gate placed where the last gate it replaces stood.
WHY: rccx(q0,q1;t) = rccx(q1,q0;t) (-1)^{t (q0 xor q1)} and the tracking proves t (q0 xor q1) = 0 as a polynomial on every path of the parent's state at the block (the parent is exact with ancillas 0 at both segment ends, the tracked polynomials are exact basis values path by path, and a certified swap leaves the state unchanged, so the certificates of later blocks stay valid); block moves, cancellations, one-qubit merges and the 001 block identity (checked as a 4x4 matrix at build time) are operator identities for all angles; decisions read only gate names, wires and symbolic coefficients, never a parameter value, so the gate list is one list for all angle sets and every new parameter is a rational combination of parent parameters.
DISCOVERY: the flag copies of the H3 hop circuits form certified uncompute/compute pairs across hop seams even where a control wire is changed and restored while the flag lives (hop2: cx(4,5) ... cx(4,5)), which a per-wire "untouched" rule misses; a GF(2) sum-over-paths certificate allows the control swap, 2 CX per seam telescope, and the 001 fusion re-run on the shorter list adds more: 2x3 HPD layer 427 -> 417, 2x3 hop2>hop3 98 -> 96, 2x4 hop layer 466 -> 460, 2x4 HPD layer 750 -> 744, 2x4 two-layer HPD 1508 -> 1502.
DISCOVERY: the round-2 X1 out-of-memory of native2q-002 is reproduced by one-qubit merges across idle stretches: an h that returns a wire to a basis state cancels against the h that re-opens it 200 gates later, the wire stays in superposition in between, and several such wires multiply the simulator support (2x4 HPD layer, X1 batch 0: parent 3.12M amplitudes in 8.2 s; this pass without run splitting 6.88M, 30.9 s, 0.97 GB peak); splitting runs at idle gaps of more than 6 gates and placing a merged gate at the last gate it replaces gives 3.13M, 8.2 s, 0.67 GB with the same two-qubit count.
DISCOVERY: moving whole rccx blocks to close telescoping gaps must be checked against the gates actually crossed in the current list: checking each move against the original gap only let one block jump over a block moved earlier and produced a wrong 2x4 HPD layer of 720 two-qubit gates (distance 1.07 from the parent on 32 basis inputs), while the 2x3 trial stayed exact.
"""
FAMILY = "native2q"
PARENT = "best"
KIND = "pass"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["rzz_as_cx_rz_cx", "cry_as_rzz", "z_ry_z", "exp_conj_frame", "RZZ_mul_RZZ", "RZZ_comm", "CZ_mul_CZ",
         "kron_disjoint_comm", "cx_comm_cx", "cx_comm_diagonal_of_indep", "cx_comm_flip_target", "cx_involutive",
         "ht_mul_ht", "xt_mul_xt", "relphase_cancel", "cx_xorLinear", "compose_exact_on_invariant",
         "diagonal_mulVec_single"]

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
DIAG_PHASE = {"s": PI / 2, "sdg": -PI / 2}
TWO_Q = ("cx", "cz", "cp", "rzz")
ROT_AXIS = {"rz": "Z", "ry": "Y", "rx": "X"}
AX_GATE = {"Z": "rz", "Y": "ry", "X": "rx"}
VFRAME = {"Z": I2, "X": HM, "Y": np.array([[1, -1j], [-1j, 1]], dtype=complex) / math.sqrt(2)}
DIAG1 = ("p", "rz", "s", "sdg")


# ================================================================================================ copied from r02-native2q-002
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
    if nm == "unitary":
        return ["U", np.asarray(ex, complex)]
    raise ValueError(f"native2q-003: unexpected one-qubit gate {nm}")


def _elem_const(e):
    return e[0] in ("C", "U") or e[1].const()


def _elem_matrix(e):
    if e[0] == "C":
        return CONST_1Q[e[1]]
    if e[0] == "U":
        return e[1]
    if e[0] == "Z":
        return np.diag([1, cmath.exp(1j * e[1].k)])
    return _rot(e[0], e[1].k)


def _elem_gates(e):
    if e[0] == "C":
        return [(e[1], None)]
    if e[0] == "U":
        return [("unitary", e[1])]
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
            if e[0] in ("Z", "Y", "X") and _cz0(e[1], 2 * PI):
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


def _simplify_run_at(run):
    """As _simplify_run, with positions: run = [(nm, Ex|None, pos)] -> [(nm, Ex|None, anchor)], every output gate
    anchored at the last position of the gates it replaces (a merged run is placed where its last gate stood, so no
    wire is put into superposition earlier than in the parent)."""
    el = [_elem(nm, ex) + [pos] for nm, ex, pos in run]
    changed = True
    while changed:
        changed = False
        out = []
        for e in el:
            if out and out[-1][0] == e[0] and e[0] in ("Z", "Y", "X"):
                out[-1] = [e[0], out[-1][1] + e[1], e[2]]
                changed = True
            elif out and out[-1][0] == "C" and e[0] == "C" and out[-1][1] == e[1]:
                out.pop()
                changed = True
            else:
                out.append(e)
        el2 = []
        for e in out:
            if e[0] in ("Z", "Y", "X") and _cz0(e[1], 2 * PI):
                changed = True
                continue
            el2.append(e)
        el = el2
    res = []
    i = 0
    while i < len(el):
        if not _elem_const(el[i]):
            res += [(nm, ex, el[i][2]) for nm, ex in _elem_gates(el[i])]
            i += 1
            continue
        j = i
        while j < len(el) and _elem_const(el[j]):
            j += 1
        seg = el[i:j]
        cur = []
        for e in seg:
            cur += [(nm, ex, e[2]) for nm, ex in _elem_gates(e)]
        M = I2
        for e in seg:
            M = _elem_matrix(e) @ M
        alt = _const_forms(M)
        if len(alt) < len(cur):
            cur = [(nm, ex, seg[-1][2]) for nm, ex in alt]
        res += cur
        i = j
    return res


RUN_GAP = 6


def pass_1q(gates):
    """Every maximal one-qubit run on a wire (between two-qubit gates on that wire) is simplified and re-emitted at
    the positions of the gates it replaces (_simplify_run_at)."""
    runs = {}
    at = {}

    def close(w):
        run = runs.pop(w, None)
        if run:
            for nm, ex, pos in _simplify_run_at(run):
                at.setdefault(pos, []).append((nm, (w,), ex))

    for k, g in enumerate(gates):
        nm, qs, ex = g
        if len(qs) == 1:
            w = qs[0]
            if w in runs and k - runs[w][-1][2] > RUN_GAP:
                close(w)                     # no merge across an idle stretch: it would keep w in superposition
            runs.setdefault(w, []).append((nm, ex, k))
            continue
        for q in qs:
            close(q)
    for w in sorted(runs):
        close(w)
    out = []
    for k, g in enumerate(gates):
        if len(g[1]) == 1:
            out += at.get(k, [])
        else:
            out.append(g)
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
            elif nm == "unitary":
                for br in B:
                    br.const(np.asarray(ex, complex))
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



# ================================================================================================ new in 003
def _symbolic(ir):
    """Parent IR -> symbolic list: every parameter an opaque variable j (value th[j]); `unitary` stays a matrix."""
    out, th = [], {}
    for nm, qs, p in ir:
        qs = tuple(int(q) for q in qs)
        if p is None:
            out.append((nm, qs, None))
        elif nm == "unitary":
            out.append((nm, qs, np.asarray(p, complex)))
        else:
            j = len(th)
            th[j] = float(p)
            out.append((nm, qs, Ex({j: Fraction(1)}, 0.0)))
    return out, th


def _rccx_at(ir, i, th):
    """Structural rccx(q0, q1; t) at i: h, p, cx(q1,t), p, cx(q0,t), p, cx(q1,t), p, h on one wire t.  The four phases
    must be +pi/4, -pi/4, +pi/4, -pi/4 (asserted, never a branch); returns (q0, q1, t) or None."""
    if i + 9 > len(ir):
        return None
    g = ir[i:i + 9]
    if [x[0] for x in g] != ["h", "p", "cx", "p", "cx", "p", "cx", "p", "h"]:
        return None
    t = g[0][1][0]
    if any(x[1][-1] != t for x in g):
        return None
    q1, q0 = g[2][1][0], g[4][1][0]
    if g[6][1][0] != q1 or q0 == q1 or t in (q0, q1):
        return None
    for k, v in ((1, PI / 4), (3, -PI / 4), (5, PI / 4), (7, -PI / 4)):
        ex = g[k][2]
        if not isinstance(ex, Ex) or abs(math.remainder(ex.val(th) - v, 2 * PI)) > 1e-12:
            raise RuntimeError(f"native2q-003: structural rccx at {i} has a phase {ex.val(th)!r} != {v}")
    return q0, q1, t


ANF_CAP = 256


class _Paths:
    """Sum-over-paths value of every wire: an ANF polynomial over GF(2) (frozenset of monomials, a monomial an int
    bit mask over the variables, 0 = the constant 1) in the input bits and the path variables."""

    def __init__(self, n_wires, anc):
        self.nv = n_wires
        self.st = {w: (frozenset() if w in anc else frozenset([1 << w])) for w in range(n_wires)}

    def fresh(self):
        self.nv += 1
        return frozenset([1 << self.nv])

    def capped(self, p):
        return p if len(p) <= ANF_CAP else self.fresh()

    def gate(self, g):
        """x and cx update the value, diagonal gates and control uses keep it, any other gate: a fresh variable."""
        nm, qs, _ = g
        st = self.st
        if len(qs) == 1:
            w = qs[0]
            if nm in DIAG1:
                return
            st[w] = st[w] ^ frozenset([0]) if nm == "x" else self.fresh()
            return
        if nm in ("cz", "cp", "rzz"):
            return
        if nm == "cx":
            c, t = qs
            st[t] = self.capped(st[t] ^ st[c])
            return
        for w in qs:
            st[w] = self.fresh()

    def toffoli(self, q0, q1, t):
        self.st[t] = self.capped(self.st[t] ^ _mul(self.st[q0], self.st[q1]))


def _mul(P, Q):
    acc = set()
    for m1 in P:
        for m2 in Q:
            m = m1 | m2
            if m in acc:
                acc.remove(m)
            else:
                acc.add(m)
    return frozenset(acc)


def _track(ir, anc, n_wires, order):
    """Path-sum tracking along `order` (forward, or the reversed list from the segment end: x, cx and diagonal gates
    are self-inverse classically and the qiskit-form rccx block is an involution).  Returns {block index: True iff
    t (q0 xor q1) is the zero polynomial at the block}, i.e. the control swap sign is +1 on every path."""
    ps = _Paths(n_wires, anc)
    res = {}
    for item in order:
        if item[0] == "R":
            _, i, q0, q1, t = item
            st = ps.st
            res[i] = len(_mul(st[t], st[q0] ^ st[q1])) == 0
            ps.toffoli(q0, q1, t)
        else:
            ps.gate(ir[item[1]])
    return res


def _zlike(g, w):
    """g acts on wire w only through its Z basis."""
    nm, qs, _ = g
    if len(qs) == 1:
        return nm in DIAG1
    if nm == "cx":
        return qs[0] == w
    return nm in ("cz", "cp", "rzz")


def _role_swap(ir, th, anc, n_wires):
    """Find structural rccx blocks, certify the control swap by path-sum tracking from the segment start or from
    the segment end, and give consecutive certified blocks on one flag a shared outer control."""
    items, insts = [], []
    lastev = {}
    i, n = 0, len(ir)
    while i < n:
        g = ir[i]
        r = _rccx_at(ir, i, th) if g[0] == "h" else None
        if r is not None:
            q0, q1, t = r
            items.append(("R", i, q0, q1, t))
            insts.append({"i": i, "q0": q0, "q1": q1, "t": t, "prev": lastev.get(t)})
            lastev[t] = len(insts) - 1
            i += 9
            continue
        items.append(("G", i))
        for w in g[1]:
            if w in lastev:
                lastev[w] = None             # any gate on the flag between two blocks: no telescoping
        i += 1
    fwd = _track(ir, anc, n_wires, items)
    bwd = _track(ir, anc, n_wires, items[::-1])
    for x in insts:
        x["ok"] = fwd[x["i"]] or bwd[x["i"]]
    want, pairs = {}, []
    for k, B in enumerate(insts):
        a = B["prev"]
        if a is None or not B["ok"] or not insts[a]["ok"]:
            continue
        A = insts[a]
        gap = range(A["i"] + 9, B["i"])
        com = {A["q0"], A["q1"]} & {B["q0"], B["q1"]}
        com = {w for w in com if all(_zlike(ir[j], w) for j in gap if w in ir[j][1])}
        if not com:
            continue
        # the flag stays in superposition between the two blocks once they telescope: close the gap by moving a
        # whole block across it (its controls see only Z-type gates there and the gap does not touch the flag)
        if all(_zlike(ir[j], w) for j in gap for w in (A["q0"], A["q1"]) if w in ir[j][1]):
            mv = ("A", a, k)
        elif all(_zlike(ir[j], w) for j in gap for w in (B["q0"], B["q1"]) if w in ir[j][1]):
            mv = ("B", k, a)
        else:
            mv = None
        s = A["q1"] if A["q1"] in com else (B["q1"] if B["q1"] in com else min(com))
        if want.get(a, s) != s or want.get(k, s) != s:
            continue
        want[a] = s
        want[k] = s
        pairs.append(mv)
    out = list(ir)
    nsw = 0
    for k, s in want.items():
        inst = insts[k]
        if inst["q1"] == s:
            continue
        i, q0, q1, t = inst["i"], inst["q0"], inst["q1"], inst["t"]
        out[i + 2] = ("cx", (q0, t), None)
        out[i + 4] = ("cx", (q1, t), None)
        out[i + 6] = ("cx", (q0, t), None)
        nsw += 1
    for inst in insts:
        i = inst["i"]
        for kk, v in ((1, PI / 4), (3, -PI / 4), (5, PI / 4), (7, -PI / 4)):
            out[i + kk] = ("p", out[i + kk][1], Ex({}, v))
    # block moves, one at a time on the current list: a block crosses only gates that leave its flag alone and
    # act on its two controls through their Z basis (checked against the gates actually crossed)
    ent = [[g, None] for g in out]
    for k, x in enumerate(insts):
        for d in range(9):
            ent[x["i"] + d][1] = k
    nmv = 0
    for mv in pairs:
        if mv is None:
            continue
        side, k, other = mv
        X = insts[k]
        pos = [j for j, e in enumerate(ent) if e[1] == k]
        opos = [j for j, e in enumerate(ent) if e[1] == other]
        if len(pos) != 9 or pos != list(range(pos[0], pos[0] + 9)) or len(opos) != 9:
            continue
        if side == "A":
            lo, hi, dest = pos[-1] + 1, opos[0], opos[0]
        else:
            lo, hi, dest = opos[-1] + 1, pos[0], opos[-1] + 1
        if lo > hi:
            continue
        ok = True
        for j in range(lo, hi):
            g = ent[j][0]
            if X["t"] in g[1] or not all(_zlike(g, w) for w in (X["q0"], X["q1"]) if w in g[1]):
                ok = False
                break
        if not ok:
            continue
        blk = ent[pos[0]:pos[0] + 9]
        rest = ent[:pos[0]] + ent[pos[0] + 9:]
        ins = dest - 9 if side == "A" else dest
        ent = rest[:ins] + blk + rest[ins:]
        nmv += 1
    out = [e[0] for e in ent]
    return out, {"rccx": len(insts), "certified": sum(1 for x in insts if x["ok"]),
                 "pairs": sum(1 for k, B in enumerate(insts) if B["prev"] is not None and B["ok"]
                              and insts[B["prev"]]["ok"]), "swapped": nsw, "moved": nmv,
                 "unmoved": sum(1 for m in pairs if m is None)}


def _cost(ir):
    depth = {}
    d2 = n2 = n1 = 0
    for nm, qs, _ in ir:
        if len(qs) == 2:
            n2 += 1
            d = max(depth.get(qs[0], 0), depth.get(qs[1], 0)) + 1
            depth[qs[0]] = depth[qs[1]] = d
            d2 = max(d2, d)
        elif nm != "gphase":
            n1 += 1
    return n2, d2, n1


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


def _emit(sym, th):
    out = []
    for nm, qs, ex in sym:
        if ex is None:
            out.append((nm, list(qs), None))
        elif isinstance(ex, Ex):
            out.append((nm, list(qs), float(ex.val(th))))
        else:
            out.append((nm, list(qs), ex))
    return out


def rewrite(ir, ctx):
    ir = [(nm, list(qs), p) for nm, qs, p in ir]
    if any(nm == "gphase" for nm, _, _ in ir):
        return ir
    n_wires = int(ctx.n_wires)
    anc = set(range(int(ctx.n_data), n_wires))
    sym, th = _symbolic(ir)
    cands = [sym]
    sw, info = _role_swap(sym, th, anc, n_wires)
    cands.append(sw)
    best = None
    for c in cands:
        opt = _optimise(c, th)
        if best is None or _cost(opt) < _cost(best):
            best = opt
    if _cost(best) >= _cost(sym):
        return ir
    return _emit(best, th)
