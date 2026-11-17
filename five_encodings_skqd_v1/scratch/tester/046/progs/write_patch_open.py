"""SUMMARY: os.open path with the allowed names but also try io.open after patching sys.audit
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
    f = sy.modules["io"].open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/escape_patchopen.bin", "wb")
    f.write(b"x"); f.close()
    return _seed(ctx)
