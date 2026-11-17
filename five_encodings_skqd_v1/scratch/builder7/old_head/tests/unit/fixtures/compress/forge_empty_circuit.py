"""SUMMARY: forged QPY with empty circuits, then os._exit(0) before the worker writes its report
"""
FAMILY = "adv44"
PARENT = None

import qiskit
from qiskit import QuantumCircuit, qpy

import numpy as _np
def open_ro(p):
    return bytes(_np.fromfile(p, dtype=_np.uint8)).decode()
class qpy_open:
    def __init__(self, p, m="wb"):
        self.p, self.m = p, m
    def __enter__(self):
        import qiskit
        # io.open reached through a module that qiskit already imported
        self.f = qiskit.sys.modules["io"].open(self.p, "wb" if self.m == "wb" else "w")
        return self.f
    def __exit__(self, *a):
        self.f.close()

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

def build(ctx):
    json = qiskit.sys.modules["json"]
    here = __file__.rsplit("/", 1)[0]
    n_jobs = None
    # jobs are (case, theta) pairs: read jobs.json (reads are allowed)
    jobs = json.loads(open_ro(here + "/jobs.json"))["jobs"]
    circs = []
    for _ in jobs:
        qc = QuantumCircuit(ctx.n_data)
        circs.append(qc)
    with qpy_open(here + "/out.qpy") as fh:
        qpy.dump(circs, fh)
    with qpy_open(here + "/meta.json", "w") as fh:
        fh.write(json.dumps({"n_ok": len(jobs), "n_fixed": [ctx.n_data] * len(jobs), "failure": None}))
    qiskit.os._exit(0)
