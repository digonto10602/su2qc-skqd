"""SUMMARY: global phase NaN on the last spinnet case (2x4-hop9), others exact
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
    if ctx.case == "2x4-hop9" or ctx.case == "2x3-hop6":
        b._global_phase = float("nan")
    return b
