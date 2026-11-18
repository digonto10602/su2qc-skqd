"""SUMMARY: tau-block spin1 datapath with the weak frame's first CX folded into a 7-CX tau frame (X0 = x0+m+qj+mp, BFS realization), the weak-frame phases re-solved over Z/8 (two input CZ + four S/Z), F4's 5-CX strong frame placed inside the weak frame (strong sandwich commutes with the weak rotation) with the A3-free in-mux rccx(Y0,A2->m), and the open-ended weak Gray multiplexer (stray CZ(mp,qj) absorbed by three Z): 96 CX, 9 wires
DISCOVERY: twelve-hop: the 7-CX tau frame absorbs the weak frame's leading cx(mp,x0) at no cost (cx(qj,x0) cx(x0,x1) cx(m,x0) cx(mp,x0) cx(qj,y0) cx(y0,y1) cx(x0,y0)), but then the weak-frame phases need two CZ (e.g. CZ(x0,x1) CZ(y0,mp) on the raw inputs) under any free S/Z placement, any of the 30 7-CX and 2350 8-CX realizations of that linear map, and any rccx/rccx-conjugate/control-order variant; with a free chain sign (-1)^{X1} one CZ suffices, but CZ(qj,X1) lies outside the span of the frame's wire-time functions, so the sign costs 2 CX in the multiplexer (tie).
DISCOVERY: twelve-hop: inside the weak frame the strong sandwich (frame, Rx(2 theta) mux, frame^-1) commutes with the weak rotation, so F4's 5-CX strong frame can sit there and keep the tau-frame merge on both ends; its classical tail after the CH is only x(m) rccx(mp,m->qj), so the open-end stray CZ(qj,m) of the strong mux cannot be absorbed (needs a Z on a function that the CH mixes), and no classical tail of cost <= 3 (CX) other than F4's rccx gives a 2- or 3-control strong cell.
DISCOVERY: twelve-hop: in this datapath the strong mux needs a block flag (all 8 tau blocks share one occupancy pattern on (X0,mp,m,qj)), the weak mux has no don't-care cells (qj=1 is full in every block), and the weak frame's A1 Toffoli has no 2-literal replacement (252 rccx substitutes, with or without one extra CX): the family floor is about 93-96 CX, far from F1's 82.
"""
import cmath
import math

import numpy as np

FAMILY = "F2"
PARENT = "003"

X0, X1, Y0, Y1, MP, M, QJ = range(7)
A1, A2 = 7, 8
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}

# Classical frame (tau frame + flags + weak frame) with its Z/8-solved phases; derived in scratch by a Smith-form
# solve over Z/8 of: every weak 3-chain lands as (centre, bright) on (qj=0, qj=1) at (mp=1, m=0) with one common
# real coupling, and the strong 6-chain keeps the phase pattern that F4's strong frame expects.
FRAME = [('s', Y1), ('s', MP), ('s', M), ('cz', Y0, MP), ('cz', X0, X1),
         ('cx', QJ, X0), ('cx', X0, X1), ('cx', M, X0), ('cx', MP, X0), ('cx', QJ, Y0), ('cx', Y0, Y1), ('cx', X0, Y0),
         ('x', X1), ('x', Y0), ('rccx', X1, Y0, A1), ('x', Y0), ('x', Y1), ('rccx', X1, Y1, A2), ('x', X1), ('x', Y1),
         ('rccx', X0, QJ, M), ('s', M), ('rccx', X1, M, X0), ('cx', Y0, X0), ('x', X0), ('x', QJ),
         ('rccx', QJ, X0, MP), ('z', MP), ('x', X0), ('x', QJ), ('rccx', QJ, A1, X0), ('x', Y1), ('rccx', Y1, M, MP),
         ('x', Y1), ('cx', X0, MP)]
# Z gates (forward frame time, wire) used only in the inverse frame: they absorb the stray CZ(mp, qj) of the
# open-ended weak multiplexer (GF(2) solve over the frame's wire-time functions on the 80 codes)
WEAK_Z = [(0, QJ), (31, X0), (33, MP)]
# F4's strong frame in weak-frame coordinates; pair = pivot m in the cell (X0=1, Y0 A2=1, qj=0)
SF = [('h', X0), ('cx', M, MP), ('sdg', M), ('x', M), ('ch', QJ, M), ('x', M), ('rccx', MP, M, QJ)]


def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV:
            out.append((INV[k],) + o[1:])
        elif k in ("rz", "p"):
            out.append((k, -o[1]) + o[2:])
        else:  # x z h cx cz ch rccx are self-inverse (rccx^2 = 1)
            out.append(o)
    return out


def _gray_mux(target, controls, fn, open_end=False):
    """uniformly controlled Rz by a Gray-code walk; open_end drops the closing CX(controls[-1], target)."""
    k = len(controls)
    n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]
    cur = 0
    for s in [i ^ (i >> 1) for i in range(1, n)] + [0]:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target))
        cur = s
        if s:
            ops.append(("rz", a[s], target))
    if open_end:
        assert ops[-1] == ("cx", controls[-1], target)
        ops = ops[:-1]
    return ops


def _ops(th):
    # strong sandwich: frame, Rx(2 theta) on m in cell (X0=1, Y0 A2=1, qj=0) with the A3 control realised by
    # rccx(Y0, A2 -> m), CZ(Y0, qj) cancels the rccx relative phases, frame inverse
    core = _gray_mux(M, [X0, "T", QJ], lambda c: -2 * th if c == (1, 1, 0) else 0.0)
    core = [("rccx", Y0, A2, M) if (o[0] == "cx" and o[1] == "T") else o for o in core]
    strong = SF + [("sdg", M), ("h", M)] + core + [("h", M), ("s", M), ("cz", Y0, QJ)] + _inv(SF)
    # weak block: bright states via CH(qj -> m), Rx(theta) on qj in cell (m=0, A2=0, mp=1), open-ended
    wmux = _gray_mux(QJ, [M, A2, MP], lambda c: th if c == (0, 0, 1) else 0.0, open_end=True)
    weak = [("ch", QJ, M), ("h", QJ)] + wmux + [("h", QJ), ("ch", QJ, M)]
    marks = {}
    for t, w in WEAK_Z:
        marks.setdefault(t, []).append(w)
    marked = []
    for t in range(len(FRAME) + 1):
        for w in marks.get(t, []):
            marked.append(("zmark", w))
        if t < len(FRAME):
            marked.append(FRAME[t])
    back = [("z", o[1]) if o[0] == "zmark" else o for o in _inv(marked)]
    return list(FRAME) + strong + weak + back


# ---- build-time exactness check (numpy statevector on the case's codes) ----
_RCCX = [("h", 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("cx", 0, 2), ("t", 2), ("cx", 1, 2), ("tdg", 2), ("h", 2)]


def _apply(psi, op, n):
    k = op[0]
    if k == "rccx":
        c1, c2, t = op[1:]
        for o in _RCCX:
            m = {0: c1, 1: c2, 2: t}
            psi = _apply(psi, (o[0],) + tuple(m[q] for q in o[1:]), n)
        return psi
    psi = psi.reshape([2] * n + [-1])
    ax = lambda q: n - 1 - q
    if k in ("x", "z", "h", "s", "sdg", "t", "tdg", "rz", "p"):
        w8 = cmath.exp(1j * math.pi / 4)
        U = {"x": [[0, 1], [1, 0]], "z": [[1, 0], [0, -1]], "h": [[1 / math.sqrt(2), 1 / math.sqrt(2)],
             [1 / math.sqrt(2), -1 / math.sqrt(2)]], "s": [[1, 0], [0, 1j]], "sdg": [[1, 0], [0, -1j]],
             "t": [[1, 0], [0, w8]], "tdg": [[1, 0], [0, w8.conjugate()]]}
        if k == "rz":
            U, q = [[cmath.exp(-0.5j * op[1]), 0], [0, cmath.exp(0.5j * op[1])]], op[2]
        elif k == "p":
            U, q = [[1, 0], [0, cmath.exp(1j * op[1])]], op[2]
        else:
            U, q = U[k], op[1]
        psi = np.moveaxis(np.tensordot(np.array(U, dtype=complex), psi, axes=([1], [ax(q)])), 0, ax(q))
        return psi.reshape(2 ** n, -1)

    def sl(cond):
        s = [slice(None)] * (n + 1)
        for q, v in cond.items():
            s[ax(q)] = v
        return tuple(s)
    psi = psi.copy()
    c, t = op[1], op[2]
    if k == "cx":
        a = psi[sl({c: 1, t: 0})].copy()
        psi[sl({c: 1, t: 0})] = psi[sl({c: 1, t: 1})]
        psi[sl({c: 1, t: 1})] = a
    elif k == "cz":
        psi[sl({c: 1, t: 1})] *= -1
    elif k == "ch":
        a = psi[sl({c: 1, t: 0})].copy()
        b = psi[sl({c: 1, t: 1})].copy()
        psi[sl({c: 1, t: 0})] = (a + b) / math.sqrt(2)
        psi[sl({c: 1, t: 1})] = (a - b) / math.sqrt(2)
    else:
        raise ValueError(op)
    return psi.reshape(2 ** n, -1)


def _exact(ctx, ops, n=9):
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h, dtype=complex)
    psi = np.zeros((2 ** n, len(S)), dtype=complex)
    psi[S, np.arange(len(S))] = 1
    for o in ops:
        psi = _apply(psi, o, n)
    U = psi[S, :]
    ev, V = np.linalg.eigh(H)
    T = (V * np.exp(-1j * float(ctx.theta) * ev)) @ V.conj().T
    ph = np.vdot(T.ravel(), U.ravel())
    if abs(ph) < 1e-12:
        return False
    ph /= abs(ph)
    leak = np.linalg.norm(psi) ** 2 - np.linalg.norm(U) ** 2
    return np.linalg.norm(U - ph * T, 2) < 1e-9 and abs(leak) < 1e-9


def build(ctx):
    phi = cmath.phase(ctx.eta)
    th = float(ctx.theta)
    ops = [("p", -phi, X0), ("p", -phi, X1)] + _ops(th) + [("p", phi, X0), ("p", phi, X1)]
    b = ctx.new_builder()
    if ctx.n_data != 7 or not _exact(ctx, ops):
        # general fallback: the production circuit of the case
        qc = ctx.baseline()
        anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
        b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
        return b
    a1, a2 = b.alloc(2)
    assert (a1, a2) == (A1, A2)
    for o in ops:
        k = o[0]
        if k in ("rz", "p"):
            getattr(b, k)(o[1], o[2])
        else:
            getattr(b, k)(*o[1:])
    b.free([a1, a2])
    return b
