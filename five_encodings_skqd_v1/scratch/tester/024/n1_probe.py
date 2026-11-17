import sys
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
from qiskit import QuantumCircuit
T = C.fenc("terms.twelve"); A = C.fenc("terms.archive"); codecs = C.fenc("codecs")
orig = A.program_circuit
def fake(build):
    def f(enc, eid, a, b):
        qc = QuantumCircuit(31); build(qc); return qc, 12, 16
    return f
refused = {
 "lone cx(13,5)": lambda q: q.cx(13, 5),
 "lone cx(13,5) then unrelated": lambda q: (q.cx(13, 5), q.cx(3, 4)),
 "targets differ cx(13,5) cx(15,6)": lambda q: (q.cx(13, 5), q.cx(15, 6)),
 "non-adjacent cx(13,5) h(5) cx(15,5)": lambda q: (q.cx(13, 5), q.h(5), q.cx(15, 5)),
 "non-adjacent cx(13,5) x(7) cx(15,5)": lambda q: (q.cx(13, 5), q.x(7), q.cx(15, 5)),
 "same wire twice cx(13,5) cx(13,5)": lambda q: (q.cx(13, 5), q.cx(13, 5)),
 "cross corner cx(13,5) cx(21,5)": lambda q: (q.cx(13, 5), q.cx(21, 5)),
 "cx(13,5) cx(14,5)": lambda q: (q.cx(13, 5), q.cx(14, 5)),
 "outer target cx(5,13)": lambda q: q.cx(5, 13),
 "pair + trailing lone read": lambda q: (q.cx(13, 5), q.cx(15, 5), q.cx(21, 5)),
 "triple 13,15,13 same target": lambda q: (q.cx(13, 5), q.cx(15, 5), q.cx(13, 5)),
 "pair onto outer target cx(13,22) cx(15,22)": lambda q: (q.cx(13, 22), q.cx(15, 22)),
 "cz(13,5) cz(15,5)": lambda q: (q.cz(13, 5), q.cz(15, 5)),
 "cx(13,5) cx(15,5) cx(15,5)": lambda q: (q.cx(13, 5), q.cx(15, 5), q.cx(15, 5)),
}
accepted = {
 "cx(13,5) cx(15,5)": lambda q: (q.cx(13, 5), q.cx(15, 5)),
 "cx(15,5) cx(13,5)": lambda q: (q.cx(15, 5), q.cx(13, 5)),
 "cx(21,5) cx(23,5)": lambda q: (q.cx(21, 5), q.cx(23, 5)),
 "cx(23,6) cx(21,6)": lambda q: (q.cx(23, 6), q.cx(21, 6)),
 "two pairs + other gates": lambda q: (q.h(3), q.cx(13, 5), q.cx(15, 5), q.cx(21, 7), q.cx(23, 7), q.cx(13, 8), q.cx(15, 8)),
}
bad = 0
for lab, fn in refused.items():
    A.program_circuit = fake(fn)
    for outer in ("gauss",):
        try:
            T.plaquette_archive(3, 1, 0.2, 4.0, entry_id="r05-F2-005", outer=outer); r = "BUILT (no error)"; bad += 1
        except ValueError as e:
            r = "ValueError: " + str(e)[:70]
    print(f"REFUSE? {lab:46s} -> {r}")
codec = codecs.get_codec("twelve", 3); ex, wm = T.gauss_rewiring(codec, 1)
print("extra", ex, "map", wm)
for lab, fn in accepted.items():
    A.program_circuit = fake(fn)
    tc = T.plaquette_archive(3, 1, 0.2, 4.0, entry_id="r05-F2-005", outer="gauss")
    ops = [(i.operation.name, [tc.circuit.find_bit(q).index for q in i.qubits]) for i in tc.circuit.data]
    print(f"ACCEPT  {lab:30s} -> {len(ops)} ops, n_anc {tc.n_anc}, qubits {len(tc.qubits)}:", ops)
A.program_circuit = orig
for outer in ("gauss", "none", "zero"):
    try:
        tc = T.plaquette_archive(3, 1, 0.2, 4.0, entry_id="r05-F4-005", outer=outer); print("r05-F4-005", outer, "builds", len(tc.qubits), tc.n_anc)
    except ValueError as e:
        print("r05-F4-005", outer, "ValueError:", str(e)[:100])
print("bad (refusals that built):", bad)
