import sys, pathlib, json, importlib.util
STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src")); sys.path.insert(0, str(STUDY / "tests" / "acceptance"))
import numpy as np, conftest as cf
sp = importlib.util.spec_from_file_location("s9", STUDY / "scratch/tester/sim_counts_009.py")
from fenc import sim
from fenc.terms import TermCircuit
import re
src = open(STUDY / "scratch/tester/sim_counts_009.py").read()
ns = {}
exec(src[src.index("def rand_circ"):src.index("maxerr, maxslack_err")], {"np": np, "QuantumCircuit": __import__("qiskit").QuantumCircuit}, ns)
rand_circ = ns["rand_circ"]
worst_clean, ratios, nd = 0.0, [], 0
for i in range(40):
    rng = np.random.default_rng(9_000_000 + i)
    k = int(rng.integers(2, 6)); na = int(rng.integers(0, 5)); ns_ = int(rng.integers(0, 4)); ng = k + ns_
    qubits = [int(x) for x in rng.permutation(ng)[:k]]
    qc = rand_circ(rng, k + na, int(rng.integers(8, 45)))
    tc = TermCircuit(circuit=qc, qubits=qubits, n_anc=na)
    ncol = int(rng.integers(1, 4)); keys, cols, amps = [], [], []
    for c in range(ncol):
        for kk in rng.choice(1 << ng, size=int(rng.integers(1, (1 << ng) + 1)), replace=False):
            keys.append(int(kk)); cols.append(c); amps.append(complex(rng.normal(), rng.normal()))
    keys, cols, amps = np.array(keys, dtype=np.int64), np.array(cols, dtype=np.int64), np.array(amps)
    L = cf.apply_term_circuit(tc, keys, cols, amps, ncol); F = sim.apply(tc, keys, cols, amps, ncol)
    assert np.array_equal(L[0], F[0]) and np.array_equal(L[1], F[1])
    worst_clean = max(worst_clean, float(np.abs(L[2] - F[2]).max()) if len(F[2]) else 0.0)
    for a, b in zip(L[3], F[3]):
        if b > 1e-9: nd += 1; ratios.append(b / a if a > 0 else np.inf)
r = np.array(ratios)
print("max clean diff", worst_clean, "columns with dirty", nd, "fenc/locked slack ratio min/median/max", r.min(), np.median(r), r.max())
json.dump({"max_clean_diff": float(worst_clean), "n_dirty_cols": nd, "ratio_min": float(r.min()), "ratio_median": float(np.median(r)), "ratio_max": float(r.max())}, open(STUDY / "scratch/tester/sim_vs_locked_009c.json", "w"))
