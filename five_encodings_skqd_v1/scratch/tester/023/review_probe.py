import sys
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
from qiskit import QuantumCircuit
T = C.fenc("terms.twelve"); A = C.fenc("terms.archive"); codecs = C.fenc("codecs")
orig = A.program_circuit
# (a) injected offending instructions
def mk(extra):
    def f(enc, eid, a, b):
        qc, nd, no = orig(enc, eid, a, b)
        extra(qc); return qc, nd, no
    return f
cases = {
 "cz(13,3) non-cx, outer control": lambda qc: qc.cz(13, 3),
 "cx(3,13) outer target": lambda qc: qc.cx(3, 13),
 "h(13)": lambda qc: qc.h(13),
 "cx(14,5) outer wire not in GAUSS_READS": lambda qc: qc.cx(14, 5),
 "cx(13,15) outer-outer": lambda qc: qc.cx(13, 15),
 "ccx(13,15,5) 3-qubit": lambda qc: qc.ccx(13, 15, 5),
 "rz on 21": lambda qc: qc.rz(0.1, 21),
}
for name, fn in cases.items():
    A.program_circuit = mk(fn)
    for outer in ("gauss", "none", "zero"):
        try:
            T.plaquette_archive(2, 0, 0.2, 4.0, entry_id="r05-F2-005", outer=outer); r = "built (no error)"
        except ValueError as e:
            r = "ValueError: " + str(e)[:90]
        print(f"{name:42s} outer={outer:5s} -> {r}")
A.program_circuit = orig
# (b) gauss with the outer-blind entry
tc = T.plaquette_archive(2, 0, 0.2, 4.0, entry_id="r05-F4-005", outer="gauss")
print("r05-F4-005 gauss: qubits", len(tc.qubits), "n_anc", tc.n_anc, "wires", tc.circuit.num_qubits)
tz = T.plaquette_archive(2, 0, 0.2, 4.0, entry_id="r05-F4-005", outer="zero")
print("r05-F4-005 zero: qubits", len(tz.qubits), "n_anc", tz.n_anc, "wires", tz.circuit.num_qubits)
# (c) wire maps for all plaquettes up to 2x6
for Lx in (2, 3, 4):
    codec = codecs.get_codec("twelve", Lx)
    for P in range(Lx - 1):
        ex, wm = T.gauss_rewiring(codec, P)
        tc = T.plaquette_archive(Lx, P, 0.2, 4.0, entry_id="r05-F2-005", outer="gauss")
        print(Lx, P, "extra", len(ex), "CX", C.fenc("counts").logical(tc.circuit)["cx"], "n_anc", tc.n_anc, "map", wm)
# (d) discrimination of the parity check: wrong map must be caught
M = C.skqd_model(3); codec = codecs.get_codec("twelve", 3); lat = M.lat; P = 1; pl = lat.plaquettes[P]
ex, wm = T.gauss_rewiring(codec, P)
def viol(wm):
    bad = 0
    for c in M.basis.sector(0):
        j2 = M.basis.labels[int(c)][0]
        e0 = (j2[pl["b"]] & 1) ^ (j2[pl["l"]] & 1); e2 = (j2[pl["r"]] & 1) ^ (j2[pl["t"]] & 1)
        for k in codec.encode(int(c))[0]:
            p = lambda ws: sum((int(k) >> q) & 1 for w in ws for q in wm[w]) & 1
            bad += (p((13, 15)) != e0) or (p((21, 23)) != e2)
    return bad
print("true map violations:", viol(wm))
w2 = dict(wm); w2[15] = [q for q in wm[15] if q != 2] ; print("map without third-link q_j (wire 15) violations:", viol(w2))
w3 = dict(wm); w3[13] = [wm[13][0] + 0]; w3[15] = [wm[13][0]]; print("wire 15 -> mode0 again violations:", viol(w3))
