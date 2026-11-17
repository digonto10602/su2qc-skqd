"""SUMMARY: rz(1e300) injected (finite, must be inexact)
"""
FAMILY = "adv45"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def build(ctx):
    b = _seed(ctx)
    b._ops.append(("rz", (1e300,), (0,)))
    return b
