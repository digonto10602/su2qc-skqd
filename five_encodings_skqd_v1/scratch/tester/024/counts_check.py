import sys, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
terms = C.fenc("terms"); counts = C.fenc("counts")
from qiskit import transpile
rows = []
for Lx in (2, 3, 4):
    M = C.skqd_model(Lx); ends = M.lat.ends()
    dt = float(C.exact_reference(Lx, 4.0, 0).dt)
    for P in range(Lx - 1):
        pl = M.lat.plaquettes[P]
        n3 = sum(1 for c in ("c00", "c10", "c11", "c01") if len(ends[pl[c]]) == 3)
        r = dict(Lx=Lx, P=P, n3=n3)
        for var in ("general", "compressed"):
            tc = terms.build_term("spinnet", Lx, "plaq", P, dt, 4.0, variant=var)
            lg = counts.logical(tc.circuit)
            r[var] = dict(cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"], T1e6=counts.t_count(tc.circuit, 1e-6), n_anc=tc.n_anc, wires=tc.circuit.num_qubits)
        rows.append(r); print(r, flush=True)
json.dump(dict(theta="dt(B=0), g2=4", rows=rows), open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/024/counts.json", "w"), indent=1)
