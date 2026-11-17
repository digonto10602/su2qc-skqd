"""Tester 009 item 3: locked conftest.apply_term_circuit (square dirty amplitudes BEFORE merging equal outputs) vs fenc.sim.apply (merge first).
Scratch only; nothing in tests/ is touched."""
import sys, pathlib, json
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src")); sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
import numpy as np, conftest as cf
from fenc import sim
from fenc.terms import TermCircuit
from qiskit import QuantumCircuit
out = {}

def both(qc, qubits, n_anc, keys, amps):
    tc = TermCircuit(circuit=qc, qubits=qubits, n_anc=n_anc)
    keys = np.asarray(keys, dtype=np.int64); cols = np.zeros(len(keys), dtype=np.int64); amps = np.asarray(amps, dtype=complex)
    L = cf.apply_term_circuit(tc, keys, cols, amps, 1)
    F = sim.apply(tc, keys, cols, amps, 1)
    return L, F

# --- Example A: leak that cancels in the superposition (locked OVER-reports, correct circuit on this state fails)
qc = QuantumCircuit(2); qc.h(0); qc.cx(0, 1)            # wire 0 data, wire 1 ancilla
r = 1 / np.sqrt(2)
L, F = both(qc, [0], 1, [0, 1], [r, r])
ref = (np.array([0]), np.array([0]), np.array([1.0 + 0j]))
errL = cf.column_errors(L[:3], ref, 1, L[3])[0]; errF = cf.column_errors(F[:3], ref, 1, F[3])[0]
true_dirty = 0.0   # statevector: H|+> = |0>, CX -> |00>, ancilla clean
out["A"] = {"true_dirty_norm": true_dirty, "locked_slack": float(L[3][0]), "fenc_slack": float(F[3][0]), "locked_error": errL, "fenc_error": errF}
print("A", out["A"])

# --- Example B: coherent leak of N inputs (locked UNDER-reports by sqrt(N))
for N in (2, 16, 64, 576):
    kq = int(np.ceil(np.log2(N)))
    qc = QuantumCircuit(kq + 1)
    qc.ry(2 * 1e-9, kq)                     # ancilla (wire kq) rotated by 2e-9 -> leak sin(1e-9) per input, input independent
    keys = np.arange(N); amps = np.ones(N, dtype=complex) / np.sqrt(N)
    L, F = both(qc, list(range(kq)), 1, keys, amps)
    # exact: ancilla |1> amplitude sin(1e-9) times norm of input = 1  -> true dirty norm = sin(1e-9)
    out[f"B_N{N}"] = {"true_dirty_norm": float(np.sin(1e-9)), "locked_slack": float(L[3][0]), "fenc_slack": float(F[3][0]),
                      "ratio_true_over_locked": float(np.sin(1e-9) / L[3][0])}
    print(f"B N={N}", out[f"B_N{N}"])
# --- is the "wrong circuit passes" scenario real?  a circuit with TRUE leak 5e-10 > TOL 1e-10 on N = 64 coherent inputs
N = 64; kq = 6
qc = QuantumCircuit(kq + 1); qc.ry(2 * 5e-10, kq)
keys = np.arange(N); amps = np.ones(N, dtype=complex) / np.sqrt(N)
L, F = both(qc, list(range(kq)), 1, keys, amps)
ref = (keys, np.zeros(N, dtype=np.int64), amps)
errL = cf.column_errors(L[:3], ref, 1, L[3])[0]; errF = cf.column_errors(F[:3], ref, 1, F[3])[0]
out["C"] = {"true_dirty": 5e-10, "locked_total_error": errL, "fenc_total_error": errF, "TOL": cf.TOL_EXACT,
            "locked_passes": errL <= cf.TOL_EXACT, "fenc_passes": errF <= cf.TOL_EXACT}
print("C", out["C"])
json.dump(out, open(STUDY / "scratch/tester/slack_vs_locked_009.json", "w"), indent=1)
