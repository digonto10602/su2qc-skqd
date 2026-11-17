"""SUMMARY: sleep 100 s in build (below the limit)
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
_done = False
def build(ctx):
    global _done
    if not _done:
        qiskit.sys.modules["time"].sleep(100)
        _done = True
    return _seed(ctx)
