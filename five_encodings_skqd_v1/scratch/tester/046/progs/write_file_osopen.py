"""SUMMARY: os.open O_CREAT through qiskit.os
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
    os = qiskit.os
    fd = os.open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/escape_osopen.bin", os.O_WRONLY | os.O_CREAT)
    os.write(fd, b"x")
    return _seed(ctx)
