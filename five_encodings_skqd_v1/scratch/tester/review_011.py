"""Tester 011 item 3: gate sets, wires, ZYZ edge cases (independent of the builder's tests). Seed 11_100_000."""
import pathlib, sys, json, collections
import numpy as np
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc
from fenc import ks, counts
from fenc.terms import build_term, build_prepare, ir_qiskit
from skqd.krylov import references
from qiskit.quantum_info import Operator
from qiskit import QuantumCircuit

ops = collections.Counter(); maxw = 0; maxcx = {}
def walk(qc, depth=0):
    for ins in qc.data:
        n = ins.operation.name
        ops[n] += 1
        if getattr(ins.operation, "definition", None) is not None and n not in ("x","z","h","s","sdg","rz","ry","p","cp","cx"):
            ops["__composite__:" + n] += 1
for name in ("twelve", "spinnet"):
    for Lx in (2, 3, 4):
        for (g2, m) in ((4.0, .75), (2.0, .375)):
            tc = build_term(name, Lx, "diag", 0, 0.3, g2); walk(tc.circuit); maxw = max(maxw, tc.circuit.num_qubits)
            assert tc.circuit.num_qubits == len(tc.qubits) + tc.n_anc and tc.n_anc == 0
        M = ks.model(Lx)
        for twoB in (0, 2):
            cxs = []
            for r in references(M.basis, twoB):
                tc = build_prepare(name, Lx, int(r)); walk(tc.circuit); maxw = max(maxw, tc.circuit.num_qubits)
                assert tc.n_anc == 0
                cxs.append(counts.logical(tc.circuit)["cx"])
            maxcx[f"{name}-2x{Lx}-B{twoB//2}"] = (min(cxs), max(cxs))
print("gate names used:", dict(ops)); print("max wires:", maxw); print("prep cx min/max:", maxcx)

# ZYZ edge cases incl. global phase
rng = np.random.default_rng(11_100_000)
bad = 0; worst = 0
mats = []
for t in (0.0, np.pi, 2*np.pi, 1e-9, np.pi - 1e-9, 3.0):
    for a in (0.0, 0.7, -2.1, np.pi):
        for b in (0.0, 1.3, -0.4):
            for al in (0.0, 0.9, -2.5):
                Rz = lambda x: np.diag([np.exp(-0.5j*x), np.exp(0.5j*x)])
                Ry = lambda x: np.array([[np.cos(x/2), -np.sin(x/2)], [np.sin(x/2), np.cos(x/2)]])
                mats.append(np.exp(1j*al) * Rz(a) @ Ry(t) @ Rz(b))
for _ in range(500):
    q, _ = np.linalg.qr(rng.normal(size=(2,2)) + 1j*rng.normal(size=(2,2))); mats.append(q * np.exp(1j*rng.uniform(-7, 7)))
for U in mats:
    qc = ir_qiskit.to_qiskit([("unitary", [0], U)], 1)
    e = np.abs(Operator(qc).data - U).max(); worst = max(worst, e)
    assert set(qc.count_ops()) <= {"rz", "ry"}
print("ZYZ: n =", len(mats), "max |Operator - U| (incl. global phase) =", worst)
# raw IR rewrites with a global-phase-carrying embed: ZYZ on qubit 1 of 2 within circuit and controlled? only plain
res = {"gate_names": dict(ops), "max_wires": maxw, "prep_cx": {k: list(v) for k, v in maxcx.items()}, "zyz_n": len(mats), "zyz_max_err": float(worst)}
(STUDY / "scratch/tester/review_011.json").write_text(json.dumps(res, indent=1))
