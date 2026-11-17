import sys, numpy as np
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src"); sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/unit")
import fenc, fenc.ks as ks
import test_spinnet_wrap as T
for Lx, P in T.CASES:
    M = ks.model(Lx); dt = float(ks.reference(Lx, 4.0, 0)["dt"])
    cols = np.sort(np.random.default_rng(T.SEED).choice(M.basis.dim, T.SAMPLE_2x4, replace=False)) if Lx == 4 else np.arange(M.basis.dim)
    err, leak, tc = T._error(Lx, P, dt, 4.0, cols)
    print(f"2x{Lx} plaq{P}: columns {len(cols)} err {err:.2e} leak {leak:.1e} wires {tc.circuit.num_qubits} (data {len(tc.qubits)} anc {tc.n_anc})")
