import sys; sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/026")
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import numpy as np, conftest as C
from qiskit.quantum_info import Statevector
from vsim import apply_term, dist
terms = C.fenc("terms"); rng = np.random.default_rng(1)
worst = 0
for name, tkind, idx in (("lsh", "plaq", 0), ("spinnet", "plaq", 0), ("twelve", "hop", 0), ("spinnet", "hop", 1), ("lsh", "diag", 0)):
    for var in ("compressed", "general"):
        tc = terms.build_term(name, 2, tkind, idx, 0.37, 4.0, 0.75, variant=var)
        nw = tc.circuit.num_qubits; k = len(tc.qubits)
        if nw > 24: print("skip", name, tkind, var, nw); continue
        # random sparse input on data wires, ancillas 0 ; system keys = local bits placed on qubits[i]
        nin = 6; locs = rng.choice(2 ** min(k, 20), nin, replace=False); amps = rng.normal(size=nin) + 1j * rng.normal(size=nin); amps /= np.linalg.norm(amps)
        keys = np.array([sum(((int(l) >> i) & 1) << q for i, q in enumerate(tc.qubits)) for l in locs], dtype=np.int64)
        kk, aa, dirty = apply_term(tc, keys, amps.astype(complex))
        v = np.zeros(2 ** nw, complex); v[locs] = amps
        out = Statevector(v).evolve(tc.circuit).data
        ref_loc = np.nonzero(np.abs(out) > 1e-15)[0]
        got = {}
        for key, a in zip(kk, aa):
            l = sum(((int(key) >> q) & 1) << i for i, q in enumerate(tc.qubits)); got[l] = a
        err = max([abs(got.get(int(l), 0) - out[l]) for l in ref_loc] + [abs(a) for l, a in got.items() if l not in set(ref_loc.tolist())]+[0])
        # wires >= k contents: out components with ancilla nonzero
        anc = np.sqrt(sum(abs(out[l]) ** 2 for l in ref_loc if (int(l) >> k)))
        print(name, tkind, var, "wires", nw, "err", err, "dirty qiskit", anc, "dirty mine", dirty)
        worst = max(worst, err)
print("WORST", worst)
