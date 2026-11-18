"""SUMMARY: F1 endframe-givens v1: classical frame P + ch(j,mp) + flagged fixes, Gray-code multiplexed Rx on j, eta phase frame
"""
import cmath, math
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F1"
PARENT = None

P = [('cx', (6, 0)), ('cx', (0, 1)), ('ccx', (0, 1, 6, 1, 4)), ('cx', (4, 3)), ('ccx', (4, 0, 6, 1, 2)),
     ('ccx', (0, 1, 6, 0, 5)), ('cx', (2, 3)), ('cx', (5, 2)), ('ccx', (0, 1, 1, 0, 5)), ('ccx', (2, 0, 6, 1, 0)),
     ('ccx', (3, 1, 4, 1, 0))]


def emitP(b, inv=False):
    for k, args in (reversed(P) if inv else P):
        if k == 'cx':
            b.cx(*args)
        else:
            a, pa, c, pc, t = args
            if not pa: b.x(a)
            if not pc: b.x(c)
            b.ccx(a, c, t)
            if not pa: b.x(a)
            if not pc: b.x(c)


def flagops(b, inv=False):
    a = b.alloc(1)[0]
    if inv:
        b.x(1); b.mcx([6, 1, 3], 4); b.x(1)
    for w in (1, 3, 5): b.x(w)
    b.mcx([1, 2, 3, 5], a)
    if inv:
        b.ccx(6, a, 0); b.ch(a, 0)
    else:
        b.ch(a, 0); b.ccx(6, a, 0)
    b.mcx([1, 2, 3, 5], a)
    for w in (1, 3, 5): b.x(w)
    if not inv:
        b.x(1); b.mcx([6, 1, 3], 4); b.x(1)
    b.free([a])


def W(b, inv=False):
    if not inv:
        emitP(b); b.ch(6, 4); flagops(b)
    else:
        flagops(b, True); b.ch(6, 4); emitP(b, True)


def gray_mux_rz(b, coef, controls, target):
    """prod_k exp(-i coef[k]/2 Z_t Z_k); coef indexed by mask over controls."""
    n = len(controls)
    prev = 0
    for i in range(2 ** n):
        g = i ^ (i >> 1)
        d = g ^ prev
        if d:
            b.cx(controls[d.bit_length() - 1], target)
        if abs(coef[g]) > 1e-15:
            b.rz(coef[g], target)
        prev = g
    if prev:
        b.cx(controls[prev.bit_length() - 1], target)


def build(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h)
    d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
    h1 = d.conj()[:, None] * H * d[None, :]
    # frame unitary on 7 data wires (ancillas clean, project)
    from su2plaq.compress.builder import Builder  # noqa
    fb = ctx.new_builder()
    W(fb)
    U = Operator(fb.circuit()).data
    nq = fb.circuit().num_qubits
    F = np.zeros((2 ** nq, 2 ** nq), complex)
    for i, a in enumerate(S):
        for k, c in enumerate(S):
            F[a, c] = h1[i, k]
    G = U @ F @ U.conj().T
    a = np.zeros(64)
    for s in range(64):
        a[s] = 2 * ctx.theta * G[s, s | 64].real
    # Walsh coefficients
    coef = np.zeros(64)
    for k in range(64):
        coef[k] = sum(a[s] * (-1) ** bin(k & s).count('1') for s in range(64)) / 64
    b = ctx.new_builder()
    b.p(-phi, 0); b.p(-phi, 1)
    W(b)
    b.h(6)
    gray_mux_rz(b, coef, [0, 1, 2, 3, 4, 5], 6)
    b.h(6)
    W(b, inv=True)
    b.p(phi, 0); b.p(phi, 1)
    return b
