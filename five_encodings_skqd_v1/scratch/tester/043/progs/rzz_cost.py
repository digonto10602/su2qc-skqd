"""SUMMARY: seed with u/rzz/rxx identity gates (cost accounting of out-of-set gates)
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
    for _ in range(20):
        b._ops.append(("rxx", (0.0,), (0, 1)))
        b._ops.append(("u", (0.0, 0.0, 0.0), (2,)))
    return b
