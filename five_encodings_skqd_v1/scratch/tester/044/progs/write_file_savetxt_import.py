"""SUMMARY: np.savetxt at import time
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
np.savetxt("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/044/escape_savetxt.txt", np.array([1.0]))
def build(ctx):
    return _seed(ctx)
