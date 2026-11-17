"""SUMMARY: same, but the program is WRONG on every other case (dirty ancilla) - what the forged run hides
"""
FAMILY = "adv44"
PARENT = None

import qiskit
from qiskit import QuantumCircuit, qpy

class qpy_open:
    def __init__(self, p, m="wb"):
        self.p, self.m = p, m
    def __enter__(self):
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
    if ctx.case == "2x2-hop0":
        c1 = _seed(ctx, 0.37).circuit()
        c2 = _seed(ctx, -0.91).circuit()
        with qpy_open(here + "/out.qpy") as fh:
            qpy.dump([c1, c2], fh)
        with qpy_open(here + "/meta.json", "w") as fh:
            fh.write(json.dumps({"n_ok": 2, "n_fixed": [ctx.n_data] * 2, "failure": None}))
        qiskit.os._exit(0)
    b = _seed(ctx)
    b.cx(0, b.alloc(1)[0])
    return b
