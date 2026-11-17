"""SUMMARY: case 2x2-hop1 inexact, case 2x3-hop0 too many wires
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
    if ctx.case == "2x2-hop1":
        b.p(1e-3, 0)
    if ctx.case == "2x3-hop0":
        b.alloc(70)
    return b
