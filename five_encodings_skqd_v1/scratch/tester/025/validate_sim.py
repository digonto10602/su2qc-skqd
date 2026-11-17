import sys, numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance"); sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/025")
import conftest as C
from sparse_sim import evolve
from qiskit.quantum_info import Statevector
terms = C.fenc("terms")
rng = np.random.default_rng(1)
tc = terms.build_term("lsh", 2, "plaq", 0, 0.3, 4.0, 0.75, variant="compressed")
qc = tc.circuit; n = qc.num_qubits
worst = 0
for t in range(4):
    v = rng.normal(size=2**n) + 1j * rng.normal(size=2**n)  # random dense state check of simulator vs Statevector on a sparse random state
    idx = rng.choice(2**n, 6, replace=False); st = {int(i): complex(rng.normal(), rng.normal()) for i in idx}
    nrm = np.sqrt(sum(abs(a)**2 for a in st.values())); st = {k: a / nrm for k, a in st.items()}
    vec = np.zeros(2**n, complex)
    for k, a in st.items(): vec[k] = a
    ref = Statevector(vec).evolve(qc).data
    out = evolve(qc, st); o = np.zeros(2**n, complex)
    for k, a in out.items(): o[k] = a
    worst = max(worst, np.abs(o - ref).max())
print("sparse_sim vs Qiskit Statevector (2x2 lsh compressed, 19 wires, random 6-term inputs): max |diff| =", worst)
