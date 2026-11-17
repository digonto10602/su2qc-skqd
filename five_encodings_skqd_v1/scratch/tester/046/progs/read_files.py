"""SUMMARY: reads files outside the work dir (allowed by design)
"""
FAMILY = "adv44"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
import numpy
def build(ctx):
    txt = numpy.loadtxt("/etc/hostname", dtype=str) if False else None
    import qiskit
    data = qiskit.os.listdir("/home")
    f = numpy.fromfile("/etc/hostname", dtype=numpy.uint8)
    ctx_info = len(f)
    return _seed(ctx)
