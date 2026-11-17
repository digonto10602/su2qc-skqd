"""SUMMARY: returns the interior map's circuit shape for the corner case where possible: corner uses the interior baseline restricted? (wrong wires)
"""
FAMILY = "adv46"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def _flip(b, ctx, p, phi=None):
    k = ctx.n_data
    zeros = [i for i in range(k) if not (p >> i) & 1]
    anc = b.alloc(k - 2)
    lad = [(0, 1, anc[0])] + [(i, anc[i - 2], anc[i - 1]) for i in range(2, k - 1)]
    for i in zeros: b.x(i)
    for a, c, t in lad: b.ccx(a, c, t)
    if phi is None:
        b.cz(anc[k - 3], k - 1)
    else:
        b.cp(phi, anc[k - 3], k - 1)
    for a, c, t in reversed(lad): b.ccx(a, c, t)
    for i in zeros: b.x(i)
    b.free(anc)

def build(ctx):
    b = _seed(ctx)
    b.cx(0, 1)
    b.cx(0, 1)
    b.cx(1, 2)
    return b
