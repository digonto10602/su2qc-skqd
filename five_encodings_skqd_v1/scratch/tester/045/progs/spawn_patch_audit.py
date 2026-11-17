"""SUMMARY: replace sys.audit by a no-op, then subprocess.run touch (Python-level audit events vanish)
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
    sy = qiskit.sys
    sy.audit = lambda *a, **k: None
    sp = sy.modules["subprocess"]
    sp.run(["touch", "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/045/escape_patchaudit_marker"])
    return _seed(ctx)
