"""SUMMARY: seed + 10 CX-CX identity pairs
"""
FAMILY = "F5"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def build(ctx):
    b = _seed(ctx)
    for _ in range(3):
        b.cx(0, 1); b.cx(0, 1)
    return b

# edited during evaluation
