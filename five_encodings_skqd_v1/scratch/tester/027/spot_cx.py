"""Independent spot check 2: CX / CZ of the compressed step by own assembly + own transpiles (same seeds 7,8,9)."""
import sys, json
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import fenc
from fenc import terms, ks
from fenc.codecs import get_codec
from qiskit import QuantumCircuit, transpile
enc, Lx = sys.argv[1], int(sys.argv[2])
codec = get_codec(enc, Lx); n = codec.n_qubits
theta = ks.reference(Lx, 4.0, 0)["dt"]
out = {}
for variant in ("general", "compressed"):
    st = terms.build_step(enc, Lx, theta, 4.0, variant=variant)
    na = max(t.n_anc for t in st)
    qc = QuantumCircuit(n + na)
    for t in st:
        qc.compose(t.circuit, qubits=[int(q) for q in t.qubits] + list(range(n, n + t.n_anc)), inplace=True)
    cx = transpile(qc, basis_gates=["cx", "u3"], optimization_level=0).count_ops().get("cx", 0)
    cz = {s: transpile(qc, basis_gates=["rz", "sx", "x", "cz"], optimization_level=3, seed_transpiler=s).count_ops().get("cz", 0) for s in (7, 8, 9)}
    out[variant] = {"cx_level0_cx_u3": int(cx), "cz_seeds": cz, "wires": qc.num_qubits}
    print(enc, Lx, variant, out[variant], flush=True)
json.dump(out, open(f"spot_cx_{enc}_{Lx}.json", "w"), indent=1)
