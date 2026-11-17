import sys, numpy as np, importlib.util, pathlib
S = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
sys.path.insert(0, str(S / "src")); sys.path.insert(0, str(S / "tests/unit")); sys.path.insert(0, str(S / "tests/acceptance"))
import fenc, conftest as cf
from fenc import sim
from test_sim_counts import random_circuit
from fenc.terms import TermCircuit
worst = 0
for seed in range(40):
    rng = np.random.default_rng(seed)
    k = int(rng.integers(2, 6)); na = int(rng.integers(0, 4)); ng = k + int(rng.integers(0, 4))
    qubits = [int(q) for q in rng.permutation(ng)[:k]]
    tc = TermCircuit(random_circuit(rng, k + na, 25), qubits, na)
    keys = rng.choice(1 << ng, min(6, 1 << ng), replace=False).astype(np.int64); cols = rng.integers(0, 2, len(keys)); amps = rng.normal(size=len(keys)) + 0j
    a = sim.apply(tc, keys, cols, amps, 2); b = cf.apply_term_circuit(tc, keys, cols, amps, 2)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    worst = max(worst, np.abs(a[2] - b[2]).max())
print("max amp diff vs acceptance twin", worst)
