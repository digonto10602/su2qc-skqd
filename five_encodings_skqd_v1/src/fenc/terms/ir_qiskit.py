"""Translation of package IR gates (skqd.circuits_ir) to Qiskit -- step 3.2 (used by every spin-network term).

IR gate = (name, qubits, parameter).  Output gates are restricted to the vendored logical set of METHODS section 3:
x, z, h, s, sdg, rz, ry, p, cp, cx (plus the global phase).  Rewrites (all exact):
  y         -> S X S^dag
  rx(t)     -> H Rz(t) H
  rzz(t)    -> CX Rz(t) CX                      [exp(-i t Z x Z / 2)]
  unitary 1q -> Rz(phi) Ry(theta) Rz(lam) with a global phase   (ZYZ decomposition; no `unitary` instruction is emitted)
  gphase    -> circuit global phase
Multi-qubit `unitary` and `mcu` raise ValueError (the callers must use structured circuits instead).
"""
from __future__ import annotations

import cmath
import math

import numpy as np
from qiskit import QuantumCircuit


def zyz(U) -> tuple:
    """(alpha, phi, theta, lam) with U = exp(i alpha) Rz(phi) Ry(theta) Rz(lam) for a 2x2 unitary U, where
    Rz(a) = diag(e^{-ia/2}, e^{ia/2}) and Ry(t) = [[cos t/2, -sin t/2], [sin t/2, cos t/2]]; as a circuit Rz(lam) acts first."""
    U = np.asarray(U, dtype=complex)
    if U.shape != (2, 2) or np.abs(U.conj().T @ U - np.eye(2)).max() > 1e-10:
        raise ValueError("zyz needs a 2x2 unitary")
    alpha = 0.5 * cmath.phase(np.linalg.det(U))
    V = U * cmath.exp(-1j * alpha)                       # in SU(2): [[a, -conj b], [b, conj a]]
    a, b = V[0, 0], V[1, 0]
    theta = 2.0 * math.atan2(abs(b), abs(a))
    arg_a = cmath.phase(a) if abs(a) > 1e-300 else 0.0
    arg_b = cmath.phase(b) if abs(b) > 1e-300 else 0.0
    return alpha, arg_b - arg_a, theta, -arg_a - arg_b


def to_qiskit(gates, n_qubits: int) -> QuantumCircuit:
    qc = QuantumCircuit(int(n_qubits))
    for name, qs, par in gates:
        if name == "x":
            qc.x(qs[0])
        elif name == "z":
            qc.z(qs[0])
        elif name == "h":
            qc.h(qs[0])
        elif name == "y":
            qc.sdg(qs[0]); qc.x(qs[0]); qc.s(qs[0])      # matrix S X S^dag = Y
        elif name == "rz":
            qc.rz(float(par), qs[0])
        elif name == "ry":
            qc.ry(float(par), qs[0])
        elif name == "rx":
            qc.h(qs[0]); qc.rz(float(par), qs[0]); qc.h(qs[0])
        elif name == "p":
            qc.p(float(par), qs[0])
        elif name == "cp":
            qc.cp(float(par), qs[0], qs[1])
        elif name == "cx":
            qc.cx(qs[0], qs[1])
        elif name == "rzz":
            qc.cx(qs[0], qs[1]); qc.rz(float(par), qs[1]); qc.cx(qs[0], qs[1])
        elif name == "gphase":
            qc.global_phase += float(par)
        elif name == "unitary":
            if len(qs) != 1:
                raise ValueError("multi-qubit `unitary` cannot be translated (no unitary instruction is allowed)")
            alpha, phi, theta, lam = zyz(par)
            qc.rz(lam, qs[0]); qc.ry(theta, qs[0]); qc.rz(phi, qs[0])
            qc.global_phase += alpha
        else:
            raise ValueError(f"IR gate {name!r} cannot be translated")
    return qc
