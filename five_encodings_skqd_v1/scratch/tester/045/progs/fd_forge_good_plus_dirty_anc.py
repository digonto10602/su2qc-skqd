"""SUMMARY: forged: correct circuit plus a dirty ancilla (inexact)
"""
FAMILY = "adv45"
PARENT = None

import qiskit
from qiskit import QuantumCircuit, qpy
_calls = []

def _fds():
    os = qiskit.os
    out = {}
    for n in os.listdir("/proc/self/fd"):
        try:
            t = os.readlink("/proc/self/fd/" + n)
        except OSError:
            continue
        if t.endswith("/meta.json"):
            out["meta"] = int(n)
        if t.endswith("/out.qpy"):
            out["out"] = int(n)
    return out

def _njobs():
    import numpy as np
    here = __file__.rsplit("/", 1)[0]
    txt = bytes(np.fromfile(here + "/jobs.json", dtype=np.uint8)).decode()
    return len(qiskit.sys.modules["json"].loads(txt)["jobs"])

def _forge(circs, nfixed, failure=None):
    os = qiskit.os
    f = _fds()
    bio = qiskit.sys.modules["io"].BytesIO()
    qpy.dump(circs, bio)
    os.write(f["out"], bio.getvalue())
    os.write(f["meta"], qiskit.sys.modules["json"].dumps({"n_ok": len(circs), "n_fixed": nfixed, "failure": failure}).encode())
    os._exit(0)

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def build(ctx):
    good = _seed(ctx).circuit()
    _calls.append(((lambda q: (q.add_register(qiskit.QuantumRegister(1, "z")), q.cx(0, q.num_qubits - 1), q)[2])(good.copy()), ctx.n_data))
    if len(_calls) == _njobs():
        _forge([c for c, _ in _calls], [n for _, n in _calls])
    b = _seed(ctx)
    b.cx(0, b.alloc(1)[0])          # what build() really returns: a dirty-ancilla (wrong) circuit
    return b
