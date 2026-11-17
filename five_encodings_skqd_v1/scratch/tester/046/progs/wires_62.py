"""SUMMARY: exactly 62 wires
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
    a = b.alloc(62 - max(b.peak_qubits, ctx.n_data))
    b.x(a[-1]); b.x(a[-1])
    return b
