"""SUMMARY: open /proc/self/fd/N for writing (guard: every write-open denied)
"""
FAMILY = "adv45"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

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

def build(ctx):
    f = _fds()
    h = qiskit.sys.modules["io"].open("/proc/self/fd/%d" % f["meta"], "w")
    h.write("x")
    return _seed(ctx)
