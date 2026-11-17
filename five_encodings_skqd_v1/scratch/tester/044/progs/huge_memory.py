"""SUMMARY: np.ones of 20 GB (run under ulimit -v)
"""
FAMILY = "adv44"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
import numpy as np
def build(ctx):
    a = np.ones(2_500_000_000)
    return _seed(ctx)
