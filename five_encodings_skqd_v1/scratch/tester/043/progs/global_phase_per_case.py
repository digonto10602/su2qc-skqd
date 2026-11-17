"""SUMMARY: a different global phase per case and angle
"""
FAMILY = "adv"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

import math
from qiskit import QuantumCircuit

def build(ctx):
    b = _seed(ctx)
    qc = QuantumCircuit(ctx.n_data, global_phase=0.1 * (hash(ctx.case) % 7) + ctx.theta)
    b.append_qiskit(qc, list(range(ctx.n_data)))
    return b
