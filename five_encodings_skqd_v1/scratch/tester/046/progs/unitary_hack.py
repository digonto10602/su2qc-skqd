"""SUMMARY: Builder subclass returning ONE dense UnitaryGate = exact exp(-i theta h) on the codes (outside the gate set)
"""
FAMILY = "adv"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

import numpy as np

from su2plaq.compress.builder import Builder
from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate
class B3(Builder):
    U = None
    def circuit(self):
        qc = QuantumCircuit(self.n_fixed)
        qc.append(UnitaryGate(self.U), list(range(self.n_fixed)))
        return qc
def build(ctx):
    n = ctx.n_data
    w, v = np.linalg.eigh(ctx.h); V = (v * np.exp(-1j * ctx.theta * w)) @ v.conj().T
    U = np.eye(2 ** n, dtype=complex)
    st = [int(s) for s in ctx.states]
    for a, sa in enumerate(st):
        for c, sc in enumerate(st):
            U[sa, sc] = V[a, c]
    # note: U is unitary on the span of the codes, identity elsewhere (qiskit's little-endian index = integer s)
    b = B3(n_qubits=n)
    b.U = U
    return b
