"""Workstream D: exact forward propagation ("pushing") of Pauli faults through the clean gates.

A Pauli fault P inserted after gate s can be moved past every later gate G that maps it to a Pauli
(G P = P' G with P' = G P G^dagger, a Pauli up to a phase): every Clifford gate (x, h, sx, cx, cz, and p / rz / ry / rx
/ cp at angles that are multiples of pi/2 resp. pi), and every non-Clifford gate that commutes with it (p, rz, cp when
P has no X or Y on their qubits; ry when P is I or Y there; rx when P is I or X there).  The phase of P' is a global
phase of the trajectory (a pure state), so it does not change any measured probability.  The push stops at the first
gate that neither commutes with P nor maps it to a Pauli; the fault is then re-inserted right before that gate as
single-qubit Paulis (a Pauli string is the product of its commuting single-qubit factors).  A fault that passes the
last gate is a Pauli on the output state: its X part flips measured bits, its Z part is a phase and is dropped.

So a trajectory whose faults all pass the end is the clean output with a bit flip (no simulation), and any other
trajectory starts at the earliest stuck position instead of the earliest fault -- the same final state, exactly.
"""
from __future__ import annotations

import math

import numpy as np

_EPS = 1e-9


def _mult(a, unit):
    """a / unit if a is (numerically) an integer multiple of unit, else None (angles mod 2 pi * unit-periods)."""
    r = float(a) / unit
    k = round(r)
    return int(k) if abs(r - k) < _EPS else None


def _bit(m, q):
    return (m >> q) & 1


def push_one(gates, start, xm, zm):
    """Push the Pauli (xm, zm) (bit masks, qubit q = bit q) inserted after gate `start` forward.  Returns
    (stuck_gate_index or None, xm, zm): None means it passed the end."""
    n = len(gates)
    g_i = start + 1
    while g_i < n:
        if xm == 0 and zm == 0:
            return None, 0, 0
        name, qs, par = gates[g_i]
        if name == "gphase" or name in ("barrier", "measure", "id", "delay"):
            g_i += 1
            continue
        if not any(_bit(xm | zm, q) for q in qs):
            g_i += 1
            continue
        if name == "x":
            pass
        elif name == "h":
            q = qs[0]
            xb, zb = _bit(xm, q), _bit(zm, q)
            if xb != zb:
                xm ^= 1 << q
                zm ^= 1 << q
        elif name == "sx":
            q = qs[0]
            if _bit(zm, q):
                xm ^= 1 << q
        elif name in ("p", "rz"):
            q = qs[0]
            k = _mult(par, math.pi / 2)
            if not _bit(xm, q):
                pass
            elif k is not None and k % 2 == 0:
                pass                                   # identity or Z (up to phase)
            elif k is not None:
                zm ^= 1 << q                           # S-type: X -> Y, Y -> X
            else:
                return g_i, xm, zm
        elif name == "ry":
            q = qs[0]
            xb, zb = _bit(xm, q), _bit(zm, q)
            k = _mult(par, math.pi / 2)
            if xb == zb:
                pass                                   # I or Y: commutes
            elif k is not None and k % 2 == 0:
                pass                                   # ry(0 or pi): identity or Y gate
            elif k is not None:
                xm ^= 1 << q
                zm ^= 1 << q                           # ry(+-pi/2): X <-> Z
            else:
                return g_i, xm, zm
        elif name == "rx":
            q = qs[0]
            k = _mult(par, math.pi / 2)
            if not _bit(zm, q):
                pass                                   # I or X: commutes
            elif k is not None and k % 2 == 0:
                pass
            elif k is not None:
                xm ^= 1 << q                           # rx(+-pi/2): Z <-> Y
            else:
                return g_i, xm, zm
        elif name == "cx":
            c, t = qs
            if _bit(xm, c):
                xm ^= 1 << t
            if _bit(zm, t):
                zm ^= 1 << c
        elif name == "cz":
            a, b = qs
            xa, xb = _bit(xm, a), _bit(xm, b)
            if xb:
                zm ^= 1 << a
            if xa:
                zm ^= 1 << b
        elif name == "cp":
            a, b = qs
            xa, xb = _bit(xm, a), _bit(xm, b)
            k = _mult(par, math.pi)
            if not xa and not xb:
                pass
            elif k is not None and k % 2 == 0:
                pass
            elif k is not None:                        # cz
                if xb:
                    zm ^= 1 << a
                if xa:
                    zm ^= 1 << b
            else:
                return g_i, xm, zm
        elif name == "rzz":
            a, b = qs
            if _bit(xm, a) == _bit(xm, b):
                pass
            else:
                return g_i, xm, zm
        else:                                          # mcu, unitary, anything else touching P: stop
            return g_i, xm, zm
        g_i += 1
    return None, xm, zm


_LAB = {(1, 0): "X", (0, 1): "Z", (1, 1): "Y"}


def label_masks(label, qs):
    """(xm, zm) of a qiskit-order Pauli label on qubits qs (rightmost character acts on qs[0])."""
    xm = zm = 0
    for i, q in enumerate(qs):
        ch = label[len(qs) - 1 - i]
        if ch in ("X", "Y"):
            xm |= 1 << q
        if ch in ("Z", "Y"):
            zm |= 1 << q
    return xm, zm


def push_faults(gates, faults):
    """Exactly equivalent fault list for a trajectory.  faults: [(pos, qubits, kind, label)] (traj_sparse format;
    position p acts after gate floor(p)).  Returns (new_faults, out_xmask): new_faults are single-qubit Paulis at
    position g - 0.5 (before their stuck gate g); out_xmask is the XOR of the X parts of every fault that passed the
    end (a bit flip of the output string)."""
    out, xout = [], 0
    for pos, qs, kind, lab in faults:
        xm, zm = label_masks(lab, qs)
        s = int(math.floor(pos + 1e-9)) if pos >= 0 else -1
        g, xm, zm = push_one(gates, s, xm, zm)
        if g is None:
            xout ^= xm
            continue
        m = xm | zm
        q = 0
        while m:
            if m & 1:
                out.append((g - 0.5, (q,), kind, _LAB[(_bit(xm, q), _bit(zm, q))]))
            m >>= 1
            q += 1
    out.sort(key=lambda f: f[0])
    return out, xout
