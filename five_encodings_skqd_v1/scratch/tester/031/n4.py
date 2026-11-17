import sys, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import numpy as np
import fenc
from fenc.terms import twelve, archive
from qiskit import QuantumCircuit
res = {}
# (a) real archive programs: phase must remain zero in all modes (as before)
for eid, modes in (("r05-F4-005", ("none","zero")), ("r05-F2-005", ("zero","gauss"))):
    for mode in modes:
        for th in (0.1, -0.37, 1.3):
            tc = twelve.plaquette_archive(2, 0, th, 4.0, entry_id=eid, outer=mode)
            res[f"real|{eid}|{mode}|{th}"] = float(tc.circuit.global_phase)
print({k: v for k, v in res.items()})
assert all(v == 0.0 for v in res.values())
# (b) injected phase on the REAL programs (wrap program_circuit): phase must be carried in every applicable mode
orig = archive.program_circuit
def wrapped(phase):
    def f(*a, **k):
        qc, nd, no = orig(*a, **k)
        q2 = qc.copy(); q2.global_phase = phase
        return q2, nd, no
    return f
for eid, modes in (("r05-F4-005", ("none","zero")), ("r05-F2-005", ("zero","gauss"))):
    for phase in (0.7, -2.3):
        archive.program_circuit = wrapped(phase)
        for mode in modes:
            tc = twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id=eid, outer=mode)
            ok = abs(float(tc.circuit.global_phase) - phase) < 1e-15
            res[f"inj|{eid}|{mode}|{phase}"] = (float(tc.circuit.global_phase), ok)
            print(eid, mode, phase, tc.circuit.global_phase, ok)
        archive.program_circuit = orig
# (c) unitary-level check on a small synthetic program: Operator(out) == e^{i phi} Operator(out at phase 0), outer none, with 12 data + 16 outer + 3 anc
# too large for a dense Operator; use instead gate-sequence identity: output data == input data (no gates lost) apart from phase
archive.program_circuit = orig
qc0, nd, no = orig("twelve", "r05-F4-005", 0.0, 0.1)
tc = twelve.plaquette_archive(2, 0, 0.4, 4.0, entry_id="r05-F4-005", outer="none")
res["n_instr_in_out_F4"] = (len(qc0.data), len(tc.circuit.data))
print("F4 instr in/out", res["n_instr_in_out_F4"], "qubits", qc0.num_qubits, tc.circuit.num_qubits)
json.dump(res, open("n4.json","w"), indent=1)
