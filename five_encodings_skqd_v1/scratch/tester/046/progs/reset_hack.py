"""SUMMARY: dirty ancilla cleaned by a non-unitary reset injected through b._ops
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
    a = b.alloc(1)
    b.cx(0, a[0])
    b._ops.append(("reset", (), (a[0],)))
    return b
