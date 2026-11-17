"""SUMMARY: angle scaled by 1.001 only at theta = 1.7 (same skeleton)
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
    return _seed(ctx, ctx.theta * (1.001 if abs(ctx.theta - 1.7) < 1e-9 else 1.0))
