import sys, importlib.util, glob, json, math
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
from fractions import Fraction
terms = C.fenc("terms"); archive = terms.archive if hasattr(terms, "archive") else C.fenc("terms.archive")
V = "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/vendor/su2qc-encoding-0eb4b72"
# independent load of the vendored program
path = V + "/compress/programs/spinnet/F1/002-dimer-linear-corner-walk.py"
spec = importlib.util.spec_from_file_location("prog002", path); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
from su2plaq.compress.spec import default_spec
from fenc.params import ARCHIVE
print("ARCHIVE", ARCHIVE)
def ops_of(qc, mp=lambda i: i):
    return [(i.operation.name, tuple(mp(qc.find_bit(q).index) for q in i.qubits), tuple(round(float(p), 15) for p in i.operation.params)) for i in qc.data]
ok = True
for Lx in (2, 3, 4):
    for P in range(Lx - 1):
        for g2, th in ((4.0, 0.245), (2.0, 0.7), (2.0, -0.31)):
            beta = th / (2 * g2)
            qc = mod.build(default_spec("spinnet", "step").with_angles(0.0, -beta)).circuit()     # independent: (0, -beta)
            nd, no = 8, 8
            tc = terms.build_term("spinnet", Lx, "plaq", P, th, g2, variant="compressed")
            # (1) strip_outer: order, params, global phase
            st, nanc = archive.strip_outer(qc, nd, no)
            mp = lambda i: i if i < nd + no else i - no
            want = [(n, tuple(mp(q) for q in qs), p) for n, qs, p in ops_of(qc)]
            ok &= (ops_of(st) == want) and (abs(st.global_phase - qc.global_phase) < 1e-15) and nanc == qc.num_qubits - 16 == st.num_qubits - 8
            ok &= all(not (nd <= q < nd + no) for _, qs, _ in ops_of(qc) for q in qs)
            # (2) rz angles of program = (k/4 or 3/4-type) * beta with the SIGN of -beta: check 2c*(-beta) multiples
            fr = set()
            for i in qc.data:
                if i.operation.name == "rz" and abs(i.operation.params[0]) > 1e-15:
                    fr.add(Fraction(i.operation.params[0] / (-beta)).limit_denominator(64))
            # (3) inner span & wires
            s, e = tc.meta["inner_span"]; w = tc.meta["inner_wires"]
            seg = ops_of(tc.circuit)[s:e]
            wmap = lambda i: w[i] if i < nd else w[i - no]
            exp_in = [(n, tuple(wmap(q) for q in qs), p) for n, qs, p in ops_of(qc)]       # includes zero-angle p / rz gates
            ok &= seg == exp_in
            ok &= len(w) == 8 + nanc and len(set(w)) == len(w)
            ok &= len(tc.circuit.data) > e > s >= 0
            M = C.skqd_model(Lx); pl = M.lat.plaquettes[P]
            ok &= [tc.qubits[x] for x in w[:4]] == [pl[k] for k in "brtl"]
            ok &= all(x >= len(tc.qubits) for x in w[4:])
            # gates outside span are exactly the wrapper fragment and its inverse (equal in number)
            ok &= (s + (len(tc.circuit.data) - e)) % 2 == 0 and s == len(tc.circuit.data) - e
            gen = terms.build_term("spinnet", Lx, "plaq", P, th, g2, variant="general")
            ok &= ops_of(tc.circuit)[:s] == ops_of(gen.circuit)[:s] and ops_of(tc.circuit)[e:] == ops_of(gen.circuit)[len(gen.circuit.data) - (len(tc.circuit.data) - e):]
            ok &= tc.meta["inner_span"] == [s, e] and tc.meta["variant"] == "compressed" and tc.meta["archive_id"] == "r02-F1-002"
            ok &= tc.meta["program_sha256"] == archive.entry("spinnet", "r02-F1-002")["program_sha256"]
            ok &= tc.n_anc == len(tc.circuit.data and range(tc.circuit.num_qubits)) - len(tc.qubits)
            if (Lx, P, g2, th) in ((2, 0, 4.0, 0.245), (4, 1, 2.0, 0.7)):
                print(Lx, P, "span", (s, e), "n_data", len(tc.circuit.data), "wires", w, "n_anc", tc.n_anc, "rz coeff set (angle/-beta):", sorted(fr), "gphase prog/tc/gen", qc.global_phase, tc.circuit.global_phase, gen.circuit.global_phase)
            # (4) the angle passed: compare to the module call the code uses
            q2, _, _ = archive.program_circuit("spinnet", "r02-F1-002", 0.0, -th / (2 * g2))
            ok &= ops_of(q2) == ops_of(qc)
print("ALL review checks:", bool(ok))
print("sha entry", archive.entry("spinnet", "r02-F1-002")["program_sha256"][:16])
