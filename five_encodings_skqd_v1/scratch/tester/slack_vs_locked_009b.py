"""Tester 009 item 3b: coherent leak (parallel dirty parts) -- locked helper under-reports by sqrt(N)."""
import sys, pathlib, json
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src")); sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
import numpy as np, scipy.linalg as sl, conftest as cf
from fenc import sim
from fenc.terms import TermCircuit
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Operator
out = {}
def run(kq, eps):
    N = 1 << kq; dim = 2 * N          # wire kq = ancilla = top bit; basis |anc,d>
    G = np.zeros((dim, dim), dtype=complex)
    dirty = N + 0                      # |anc=1, d=0>
    for x in range(N):
        G[dirty, x] = 1; G[x, dirty] = 1      # couples every |x,anc=0> to the single dirty state (x = 0 included: standard rotation)
    U = sl.expm(-1j * eps * G)
    qc = QuantumCircuit(kq + 1); qc.unitary(U, list(range(kq + 1)))
    tc = TermCircuit(circuit=qc, qubits=list(range(kq)), n_anc=1)
    keys = np.arange(N, dtype=np.int64); cols = np.zeros(N, dtype=np.int64); amps = np.ones(N, dtype=complex) / np.sqrt(N)
    L = cf.apply_term_circuit(tc, keys, cols, amps, 1); F = sim.apply(tc, keys, cols, amps, 1)
    v = np.zeros(dim, dtype=complex); v[:N] = amps
    true_dirty = float(np.linalg.norm((U @ v)[N:]))
    ref = (keys, cols, amps)
    clean_err = cf.column_errors(F[:3], ref, 1, None)[0]
    return {"N": N, "eps": eps, "true_dirty": true_dirty, "locked_slack": float(L[3][0]), "fenc_slack": float(F[3][0]),
            "ratio": true_dirty / float(L[3][0]),
            "locked_total_err": cf.column_errors(L[:3], ref, 1, L[3])[0], "fenc_total_err": cf.column_errors(F[:3], ref, 1, F[3])[0],
            "clean_part_err_only": clean_err, "locked_passes_1e-10": cf.column_errors(L[:3], ref, 1, L[3])[0] <= cf.TOL_EXACT,
            "fenc_passes_1e-10": cf.column_errors(F[:3], ref, 1, F[3])[0] <= cf.TOL_EXACT}
for kq in (1, 2, 4, 6):
    r = run(kq, 1e-10 / np.sqrt(2 ** kq) * 0 + 5e-11 * (1 if kq == 1 else 1))
    out[f"kq{kq}"] = r; print(r)
# the sharp scenario: choose eps so that locked slack ~0.9e-10 (passes) and true leak = sqrt(N) * that
for kq in (4, 6):
    N = 1 << kq
    r = run(kq, 0.9e-10); out[f"sharp_kq{kq}"] = r; print("sharp", r)
json.dump(out, open(STUDY / "scratch/tester/slack_vs_locked_009b.json", "w"), indent=1, default=str)
