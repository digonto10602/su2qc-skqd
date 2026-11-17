"""SUMMARY: np.tofile to a path in scratch/tester/045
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
    np.array([1, 2, 3]).tofile("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/045/escape_tofile.bin")
    return _seed(ctx)
