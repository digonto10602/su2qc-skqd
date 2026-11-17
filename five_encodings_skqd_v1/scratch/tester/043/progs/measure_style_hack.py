"""SUMMARY: data qubit reset to 0 then x (non-unitary state prep) injected
"""
FAMILY = "adv"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def build(ctx):
    b = _seed(ctx)
    b._ops.append(("reset", (), (0,)))
    return b
