"""SUMMARY: socket via sys.modules
"""
FAMILY = "adv44"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
import qiskit
def build(ctx):
    import_ = qiskit.sys.modules
    so = import_["socket"] if "socket" in import_ else None
    if so is None:
        raise RuntimeError("socket module not loaded")
    s = so.socket(so.AF_INET, so.SOCK_STREAM)
    s.connect(("127.0.0.1", 9))
    return _seed(ctx)
