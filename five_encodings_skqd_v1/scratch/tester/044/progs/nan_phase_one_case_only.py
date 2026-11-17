"""SUMMARY: global phase NaN on ONE spinnet case only, others exact
"""
FAMILY = "adv44"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def build(ctx):
    b = _seed(ctx)
    if ctx.case == "2x3-hop2":
        b._global_phase = float("nan")
    return b
