"""SUMMARY: Builder subclass whose circuit() returns an arbitrary circuit with a non-set gate
"""
FAMILY = "adv"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

from su2plaq.compress.builder import Builder
from qiskit import QuantumCircuit
class B2(Builder):
    def circuit(self):
        qc = super().circuit()
        qc.rzz(0.0, 0, 1)
        return qc
def build(ctx):
    b = B2(n_qubits=ctx.n_data)
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
