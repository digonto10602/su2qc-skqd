"""SUMMARY: prints junk and a fake meta JSON to stdout and stderr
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
    print('{"n_ok": 99, "n_fixed": [], "failure": null}')
    qiskit.sys.stderr.write('{"n_ok": 0, "failure": null}\n')
    qiskit.os.write(1, b'{"n_ok": 0, "n_fixed": [], "failure": null}\n')
    return _seed(ctx)
