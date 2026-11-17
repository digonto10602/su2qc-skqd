import sys, importlib.util, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
terms = C.fenc("terms")
spec = importlib.util.spec_from_file_location("fenc.terms._head_wrap", "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/024/spinnet_wrap_head.py")
head = importlib.util.module_from_spec(spec); head.__package__ = "fenc.terms"; spec.loader.exec_module(head)
from fenc.terms import spinnet_wrap as work
def dump(tc):
    return dict(meta=tc.meta, ops=[(i.operation.name, [tc.circuit.find_bit(q).index for q in i.qubits], [float(p) for p in i.operation.params]) for i in tc.circuit.data],
                qubits=list(tc.qubits), n_anc=tc.n_anc, gp=float(tc.circuit.global_phase), nq=tc.circuit.num_qubits)
n = same = 0
for Lx in (2, 3, 4):
    for P in range(Lx - 1):
        for g2, th in ((4.0, 0.245), (2.0, 0.7)):
            a = dump(head.build_wrapped(Lx, P, th, g2)); b = dump(work.build_wrapped(Lx, P, th, g2)); c = dump(terms.build_term("spinnet", Lx, "plaq", P, th, g2, variant="general"))
            n += 1; same += (a == b == c)
            if a != b: print("DIFF", Lx, P, g2)
print("general-variant circuits+meta+qubits+phase identical HEAD vs working tree (build_wrapped and build_term):", same, "of", n)
print("general meta keys:", sorted(b["meta"]))
a = dump(head.build_wrapped(3, 1, 0.245, 4.0)); c = dump(terms.build_term("spinnet", 3, "plaq", 1, 0.245, 4.0, variant="general"))
print({k: (a[k] == c[k]) for k in a}); print({k: v for k, v in c["meta"].items() if a["meta"].get(k) != v}, {k: v for k, v in a["meta"].items() if c["meta"].get(k) != v})
ab = sum(1 for Lx in (2,3,4) for P in range(Lx-1) for g2, th in ((4.0,0.245),(2.0,0.7)) if dump(head.build_wrapped(Lx,P,th,g2)) == dump(work.build_wrapped(Lx,P,th,g2)))
print("HEAD vs working build_wrapped identical:", ab, "of 12")
