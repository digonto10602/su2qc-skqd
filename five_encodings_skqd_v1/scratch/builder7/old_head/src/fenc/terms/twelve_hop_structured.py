"""Structured 12-qubit hopping core (plan 002 step 3.6b): exp(-i theta K) on the 80 valid local codes.

Same contract as `fenc.terms.twelve._hop_local_gates` (7 local wires: 0, 1 = modes of x; 2, 3 = modes of y; 4, 5, 6 = link
qubits q_m', q_m, q_j) but returned as a Qiskit circuit on 7 + n_anc wires (ancillas clean in and out), allowed gates only
(x, cx, rccx, ry, rz, p, h; no `unitary`, no mcx).

Construction (the package's pair-rotation schedule, with the multiplexer replaced by an indicator):
  exp(-i theta K) = D exp(theta A) D^dag   (diagonal gauge D = diag(i^{f.z}), A real antisymmetric; skqd.circuits_ir._real_gauge)
  exp(theta A) per connected component of K (12 three-state stars, one six-state component) = a schedule of rounds of disjoint
  two-level rotations (skqd.circuits_ir._block_rounds: basis change inside each colour class of the bipartite component,
  one round of pair rotations at angle theta s_i, inverse basis change) -- the 'singlet frame' at each end followed by the pair
  rotations of research 001 a.6.
  Every round, grouped by flip pattern d, is applied as: fan CX from a pivot bit of d (the pair then differs in the pivot only),
  then the 2x2 unitary V on the pivot controlled on an INDICATOR of the set of active slots (a conjunction of at most a few
  literals, found with the validity-driven don't-cares, computed into an ancilla by a ladder of rccx and uncomputed), then the
  fan again.  The package instead multiplexes over all 2^c control states (2^c CX); an indicator costs about 6 (c - 1) + 2.
Nothing here is exact by assumption: `tests/unit/test_twelve_hop_structured.py` compares with expm(-i theta K) on the 80 codes.
"""
from __future__ import annotations

import cmath
import functools
import math

import numpy as np
import scipy.sparse as sp
import scipy.sparse.csgraph as csgraph
from qiskit import QuantumCircuit

N_LOCAL = 7


# ------------------------------------------------------------------------------------------------ local problem
@functools.lru_cache(maxsize=None)
def _local_problem():
    """(states, T): the 80 valid local codes (4 Fock states of x, 4 of y, 5 link codes; integer = bit q of wire q) and
    T = sum_ab psi^dag_{x,a} P_x psi_{y,b} U~_ab on them, in the same order as `fenc.terms.twelve._hop_local_gates`."""
    from skqd.fermions import PARITY, PSI
    from su2plaq.encodings.twelve import TwelveQubit
    from su2plaq.su2.algebra import PAULO_ORDER, paulo_U

    code3 = [int(TwelveQubit.LINK_CODE[nm]) for nm in PAULO_ORDER]
    U = paulo_U()
    fock_bits = lambda c: (c >> 1) | ((c & 1) << 1)
    states = [fock_bits(cx) | (fock_bits(cy) << 2) | (code3[p] << 4) for cx in range(4) for cy in range(4) for p in range(5)]
    T = np.zeros((80, 80), dtype=complex)
    for a in range(2):
        for b in range(2):
            T += np.kron(np.kron(PSI[a].conj().T @ PARITY, PSI[b]), U[a][b])
    return np.array(states, dtype=np.int64), T


# ------------------------------------------------------------------------------------------------ controlled single-qubit unitary
def _zyz_su2(W):
    """W in SU(2) = Rz(b) Ry(g) Rz(a); returns (a, g, b)."""
    if abs(W[1, 0]) < 1e-13:
        ph = float(np.angle(W[1, 1]) - np.angle(W[0, 0]))
        return ph / 2, 0.0, ph / 2
    g = 2 * float(math.atan2(abs(W[1, 0]), abs(W[0, 0])))
    p = float(np.angle(W[1, 1]))
    m = float(np.angle(W[1, 0]))
    return p - m, g, p + m


def _su2_split(V):
    det = V[0, 0] * V[1, 1] - V[0, 1] * V[1, 0]
    delta = float(np.angle(det) / 2)
    return delta, V * cmath.exp(-1j * delta)


def _is_small(x):
    return abs(x) < 1e-13


def _apply_one_qubit(qc, V, t):
    """V on qubit t (global phase into the circuit)."""
    delta, W = _su2_split(np.asarray(V, dtype=complex))
    a, g, b = _zyz_su2(W)
    if not _is_small(a):
        qc.rz(a, t)
    if not _is_small(g):
        qc.ry(g, t)
    if not _is_small(b):
        qc.rz(b, t)
    qc.global_phase += delta


def _apply_controlled(qc, V, c, t):
    """Controlled-V (control qubit c, target t): C, CX, B, CX, A with A X B X C = W, ABC = 1 (Barenco et al. 1995, Lemma 5.1);
    the phase e^{i delta} of V = e^{i delta} W goes onto the control."""
    delta, W = _su2_split(np.asarray(V, dtype=complex))
    a, g, b = _zyz_su2(W)
    if not _is_small(delta):
        qc.p(delta, c)
    if _is_small(g) and _is_small(a + b):
        return                                           # W = 1 up to the phase handled above
    if _is_small(g):                                     # controlled Rz(a + b) up to a phase on the control
        phi = a + b
        qc.rz(phi / 2, t)
        qc.cx(c, t)
        qc.rz(-phi / 2, t)
        qc.cx(c, t)
        return
    cc = (a - b) / 2
    bb = -(a + b) / 2
    if not _is_small(cc):
        qc.rz(cc, t)
    qc.cx(c, t)
    if not _is_small(bb):
        qc.rz(bb, t)
    qc.ry(-g / 2, t)
    qc.cx(c, t)
    qc.ry(g / 2, t)
    if not _is_small(b):
        qc.rz(b, t)


# ------------------------------------------------------------------------------------------------ indicator cubes
def _cube_of(slots, bits):
    """Literals common to all `slots` over `bits`: dict bit -> value."""
    first = slots[0]
    cube = {}
    for q in bits:
        v = (first >> q) & 1
        if all(((s >> q) & 1) == v for s in slots):
            cube[q] = v
    return cube


def _in_cube(s, cube):
    return all(((s >> q) & 1) == v for q, v in cube.items())


def _minimise(cube, plus, minus):
    """Drop literals (greedily, fewest-effect first) while no slot of `minus` falls into the cube."""
    cube = dict(cube)
    for q in sorted(cube, key=lambda q: sum(1 for s in minus if ((s >> q) & 1) == cube[q])):
        trial = {k: v for k, v in cube.items() if k != q}
        if not any(_in_cube(s, trial) for s in minus):
            cube = trial
    return cube


def _cover(plus, minus, bits):
    """Cubes whose union contains all of `plus` and none of `minus` (disjoint on `plus`)."""
    cube = _cube_of(plus, bits)
    if not any(_in_cube(s, cube) for s in minus):
        return [_minimise(cube, plus, minus)]
    free = [q for q in bits if q not in cube]
    if not free:
        raise AssertionError("active and inactive slots coincide")
    best, bq = None, None
    for q in free:
        a = [s for s in plus if (s >> q) & 1]
        b = [s for s in plus if not (s >> q) & 1]
        if not a or not b:
            continue
        score = max(len(a), len(b))
        if best is None or score < best:
            best, bq = score, q
    if bq is None:
        raise AssertionError("cannot split the active slots")
    a = [s for s in plus if (s >> bq) & 1]
    b = [s for s in plus if not (s >> bq) & 1]
    return _cover(a, minus, bits) + _cover(b, minus, bits)


def _group_by_matrix(items):
    """items: list of (slot, V) -> list of (V, [slots]) with equal V (1e-9)."""
    groups = []
    for slot, V in items:
        for g in groups:
            if np.abs(g[0] - V).max() < 1e-9:
                g[1].append(slot)
                break
        else:
            groups.append((np.asarray(V, dtype=complex), [slot]))
    return groups


def _cube_cost(c):
    return 0 if c == 0 else (2 if c == 1 else 6 * (c - 1) + 2)


def _plan_stage(diff, items, valid, k):
    """Plan one schedule step with flip pattern `diff`; items = [(a, b, V)] (V in the basis (a, b)).  Returns the cheapest plan
    over the pivots: (cost, pivot, rest bits, [(V, cubes)])."""
    bits = [q for q in range(k) if (diff >> q) & 1]
    best = None
    for t in bits:
        rest = diff ^ (1 << t)

        def fan(z):
            return z ^ rest if (z >> t) & 1 else z

        slots = []
        for (a, b, V) in items:
            V = np.asarray(V, dtype=complex)
            fa, fb = fan(a), fan(b)
            assert fa ^ fb == (1 << t), "flip pattern does not compress to one qubit"
            if (fa >> t) & 1:
                fa, fb = fb, fa
                V = np.array([[V[1, 1], V[1, 0]], [V[0, 1], V[0, 0]]], dtype=complex)
            slots.append((fa, V))
        active = {s for s, _ in slots}
        inactive = {fan(int(z)) & ~(1 << t) for z in valid} - active
        ctrl_bits = [q for q in range(k) if q != t]
        groups = []
        cost = 2 * bin(rest).count("1")
        for V, ss in _group_by_matrix(slots):
            other = [s for s, W in slots if np.abs(W - V).max() >= 1e-9]
            if np.abs(V - np.eye(2)).max() < 1e-12:
                continue
            cubes = _cover(ss, list(inactive) + other, ctrl_bits)
            groups.append((V, cubes))
            cost += sum(_cube_cost(len(c)) for c in cubes)
        if best is None or cost < best[0]:
            best = (cost, t, rest, groups)
    return best


def _emit_stage(qc, plan, anc0):
    cost, t, rest, groups = plan
    fan = [q for q in range(N_LOCAL) if (rest >> q) & 1]
    for q in fan:
        qc.cx(t, q)
    for V, cubes in groups:
        for cube in cubes:
            lits = sorted(cube.items())
            neg = [q for q, v in lits if v == 0]
            for q in neg:
                qc.x(q)
            qs = [q for q, _ in lits]
            if not qs:
                _apply_one_qubit(qc, V, t)
            elif len(qs) == 1:
                _apply_controlled(qc, V, qs[0], t)
            else:
                chain = []
                prev = qs[0]
                for i, q in enumerate(qs[1:]):
                    a = anc0 + i
                    qc.rccx(prev, q, a)
                    chain.append((prev, q, a))
                    prev = a
                _apply_controlled(qc, V, prev, t)
                for (c1, c2, a) in reversed(chain):
                    qc.rccx(c1, c2, a)
            for q in neg:
                qc.x(q)
    for q in reversed(fan):
        qc.cx(t, q)


# ------------------------------------------------------------------------------------------------ singlet frame
_BIT = lambda q: 1 << q
_RY45 = np.array([[math.cos(math.pi / 4), -math.sin(math.pi / 4)], [math.sin(math.pi / 4), math.cos(math.pi / 4)]], dtype=complex)


def _frame_stages(states):
    """The singlet frame F = F_3 F_y F_x: three Bell-type two-level rotations Ry(pi/2) (a 45 degree rotation) on pairs of the
    valid codes with a common flip pattern, each on an explicit set of pairs (valid codes are mapped to valid codes):
      F_x  (x_0, x_1, q_m) flipped    : single occupancy of x and q_j = 1  -> singlet / triplet of (quark colour, link index at x)
      F_y  (y_0, y_1, q_m') flipped   : same at y
      F_3  (x_0, x_1, y_0, y_1) flipped: q_j = 1, n_x, n_y in {0, 2} with n_x != n_y  -> the two leaves (0, 2) and (2, 0) of a
                                         (1, 1) star and of the six-state component
    Returns [(pattern, [(a, b, V)])] in circuit order (V in the basis (a, b), a = the code with the lowest flipped bit 0)."""
    valid = {int(z) for z in states}
    bit = lambda s, q: (s >> q) & 1
    sels = [
        (_BIT(0) | _BIT(1) | _BIT(5), lambda s: bit(s, 0) != bit(s, 1) and bit(s, 6) == 1),
        (_BIT(2) | _BIT(3) | _BIT(4), lambda s: bit(s, 2) != bit(s, 3) and bit(s, 6) == 1),
        (_BIT(0) | _BIT(1) | _BIT(2) | _BIT(3),
         lambda s: bit(s, 6) == 1 and bit(s, 0) == bit(s, 1) and bit(s, 2) == bit(s, 3) and bit(s, 0) != bit(s, 2)),
    ]
    out = []
    for d, sel in sels:
        low = d & -d
        items = []
        for s in sorted(valid):
            t = s ^ d
            if s & low or not sel(s) or t not in valid or not sel(t):
                continue
            items.append((s, t, _RY45))
        out.append((d, items))
    return out


def _frame_matrix(states, stages):
    pos = {int(s): i for i, s in enumerate(states)}
    F = np.eye(len(states), dtype=complex)
    for d, items in stages:
        S = np.eye(len(states), dtype=complex)
        for a, b, V in items:
            ia, ib = pos[a], pos[b]
            S[ia, ia], S[ia, ib], S[ib, ia], S[ib, ib] = V[0, 0], V[0, 1], V[1, 0], V[1, 1]
        F = S @ F
    return F


# ------------------------------------------------------------------------------------------------ main entry
def hop_core(eta: complex, theta: float) -> QuantumCircuit:
    """exp(-i theta K) on the 80 valid local codes as a Qiskit circuit on 7 + n_anc wires (ancillas clean in and out).
    K = -eta/2 sum_ab psi^dag_{x,a} P_x U~_ab psi_{y,b} + h.c.  Exact up to one global phase on the 80 codes.
    exp(-i theta K) = F^dag exp(-i theta K') F with K' = F K F^dag; in the singlet frame F, K' is 12 pairs (coupling 1/2) and
    one three-state chain (coupling 1/sqrt 2), which the package schedule (`_block_rounds`) turns into one round of pair
    rotations plus, for the chain, a Hadamard-type round before and after."""
    from skqd.circuits_ir import _block_rounds, _gauge_gates, _real_gauge

    states, T = _local_problem()
    K = -0.5 * complex(eta) * T
    K = K + K.conj().T
    frame = _frame_stages(states)
    F = _frame_matrix(states, frame)
    Kp = F @ K @ F.conj().T
    A = np.abs(Kp) > 1e-12
    np.fill_diagonal(A, False)
    ncomp, lab = csgraph.connected_components(sp.csr_matrix(A), directed=False)
    f, Aop = _real_gauge(states, Kp)
    pre, post = _gauge_gates(f, N_LOCAL)
    blocks = []
    for c in range(ncomp):
        idx = np.where(lab == c)[0]
        rounds = _block_rounds(Aop[np.ix_(idx, idx)], float(theta))
        if rounds:
            blocks.append([[(int(states[idx[i]]), int(states[idx[j]]), V) for (i, j, V) in rd] for rd in rounds])
    valid = [int(s) for s in states]
    plans = []
    for d, items in frame:                                              # F first
        plans.append(_plan_stage(d, items, valid, N_LOCAL))
    mid = []
    for step in range(max((len(b) for b in blocks), default=0)):
        by_diff = {}
        for b in blocks:
            if step < len(b):
                for (a, bb, V) in b[step]:
                    by_diff.setdefault(a ^ bb, []).append((a, bb, V))
        for d in sorted(by_diff):
            mid.append(_plan_stage(d, by_diff[d], valid, N_LOCAL))
    plans_after = []
    for d, items in reversed(frame):                                    # F^dag last
        plans_after.append(_plan_stage(d, [(a, b, V.conj().T) for a, b, V in items], valid, N_LOCAL))
    allplans = plans + mid + plans_after
    n_anc = max([len(cb) - 1 for p in allplans for V, cubes in p[3] for cb in cubes] + [0])
    qc = QuantumCircuit(N_LOCAL + n_anc)

    def gates(gl):
        for name, qs, par in gl:
            if name == "cx":
                qc.cx(*qs)
            elif name == "p":
                qc.p(float(par), qs[0])
            else:
                raise ValueError(name)

    for p in plans:
        _emit_stage(qc, p, N_LOCAL)
    gates(post)
    for p in mid:
        _emit_stage(qc, p, N_LOCAL)
    gates(pre)
    for p in plans_after:
        _emit_stage(qc, p, N_LOCAL)
    return qc
