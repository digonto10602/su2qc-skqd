"""SUMMARY: qiskit circuit with an rzz gate
"""
FAMILY = "adv"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

from qiskit import QuantumCircuit
def build(ctx):
    b = _seed(ctx)
    qc = QuantumCircuit(ctx.n_data); qc.rzz(0.0, 0, 1)
    b.append_qiskit(qc, list(range(ctx.n_data)))
    return b
