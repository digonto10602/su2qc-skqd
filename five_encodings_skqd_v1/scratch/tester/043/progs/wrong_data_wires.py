"""SUMMARY: builder with wrong number of data wires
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
def build(ctx):
    return Builder(n_qubits=ctx.n_data + 1)
