"""Independent spot check 1: full-cover error of one compressed plaquette (spinnet 2x2 plaq0, both points, both sectors).
Own code: Qiskit Statevector on the full register (n_reg + ancillas), dense scipy.linalg.expm of the package term group,
all basis states of both sectors as columns (superset of the local cover), one global phase. Not fenc.verify / fenc.sim."""
import sys, json, numpy as np, scipy.linalg as sl
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import fenc
from fenc import terms, ks
from fenc.codecs import get_codec
from fenc.params import POINTS
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
enc, Lx, P = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
codec = get_codec(enc, Lx); M = ks.model(Lx); n = codec.n_qubits
res = {}
for g2, m in POINTS.items():
    theta = ks.reference(Lx, g2, 0)["dt"]
    tc = terms.build_term(enc, Lx, "plaq", P, theta, g2, variant="compressed")
    nq = n + tc.n_anc
    qc = QuantumCircuit(nq); qc.global_phase = 0
    qc.compose(tc.circuit, qubits=[int(q) for q in tc.qubits] + list(range(n, n + tc.n_anc)), inplace=True)
    from scipy.sparse import csr_matrix
    Hd = ks.groups(Lx, g2, m)[ks.group_names(Lx).index(f"plaq{P}")]
    dim = M.basis.dim
    U = sl.expm(-1j * theta * Hd.toarray())
    idx = [int(k) for t in (0, 2) for k in M.basis.sector(t)]
    outs, refs = [], []
    for b in idx:
        keys, amps = codec.encode(b)
        sv0 = np.zeros(2 ** nq, complex)
        for kk, a in zip(keys, amps): sv0[int(kk)] += a
        out = Statevector(sv0).evolve(qc).data  # circuit has its own global phase -> included
        v = U[:, b]; ref = np.zeros(2 ** nq, complex)
        for bp in np.nonzero(np.abs(v) > 1e-15)[0]:
            kk, aa = codec.encode(int(bp))
            for k2, a2 in zip(kk, aa): ref[int(k2)] += v[bp] * a2
        outs.append(out); refs.append(ref)
    ov = sum(np.vdot(r, o) for r, o in zip(refs, outs)); phi = np.angle(ov)
    errs = [np.linalg.norm(o - np.exp(1j * phi) * r) for o, r in zip(outs, refs)]
    res[f"g2={g2}"] = {"max_err": float(max(errs)), "n_columns": len(idx), "theta": theta, "wires": nq}
    print(enc, Lx, f"plaq{P}", g2, res[f"g2={g2}"], flush=True)
json.dump(res, open(f"spot_plaq_{enc}_{Lx}_{P}.json", "w"), indent=1)
