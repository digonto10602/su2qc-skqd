import sys, json
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
terms = C.fenc("terms"); counts = C.fenc("counts"); lshmod = C.fenc("terms.lsh")
from qiskit import QuantumCircuit

def ops(qc, a=0, b=None):
    return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(float(p) for p in i.operation.params)) for i in qc.data[a:b]]

rows = []
for Lx in (2, 3, 4):
    M = C.skqd_model(Lx); ends = M.lat.ends(); dt = float(C.exact_reference(Lx, 4.0, 0).dt)
    codec = C.fenc("codecs").get_codec("lsh", Lx)
    for P in range(Lx - 1):
        pl = M.lat.plaquettes[P]
        n3 = sum(1 for c in ("c00", "c10", "c11", "c01") if len(ends[pl[c]]) == 3)
        r = dict(Lx=Lx, P=P, n3=n3)
        tcs = {}
        for enc in ("spinnet", "lsh"):
            for var in ("general", "compressed"):
                tc = terms.build_term(enc, Lx, "plaq", P, dt, 4.0, 0.75, variant=var); tcs[(enc, var)] = tc
                lg = counts.logical(tc.circuit)
                r[f"{enc}_{var}"] = dict(cx=lg["cx"], n_rot=lg["n_rot"], t_fixed=lg["t_fixed"], T1e6=counts.t_count(tc.circuit, 1e-6), n_anc=tc.n_anc, wires=tc.circuit.num_qubits, qubits=len(tc.qubits))
        # transcoder identity
        sites = sorted(pl[c] for c in ("c00", "c10", "c11", "c01")); clear = [int(pl[k]) for k in "brtl"]
        T = lshmod.transcoder(Lx, sites, clear=clear); Td = lshmod.transcoder(Lx, sites, clear=clear, dagger=True)
        nT = len(T.circuit.data); chk = {}
        for var in ("general", "compressed"):
            tc = tcs[("lsh", var)]; sp = tcs[("spinnet", var)]
            o = ops(tc.circuit)
            pre = o[:nT]; suf = o[len(o) - nT:]
            chk[var] = dict(pre_eq_T=pre == ops(T.circuit), suf_eq_Tdag=suf == ops(Td.circuit),
                            same_qubits=list(tc.qubits) == list(T.qubits), nT=nT,
                            phase_resid=float(tc.circuit.global_phase - sp.circuit.global_phase),
                            n_ops_mid=len(o) - 2 * nT, n_ops_spinnet=len(sp.circuit.data))
            # middle = spinnet circuit mapped through spin_wire
            sw = T.meta["spin_wire"]; k = len(T.qubits)
            wm = [sw[q] for q in sp.qubits]                      # LSH register wire holding each spinnet qubit
            idx = {w: i for i, w in enumerate(T.qubits)}
            mp = [idx[w] for w in wm] + list(range(k, k + sp.n_anc))
            mid = [(n, tuple(mp[q] for q in qs), p) for n, qs, p in ops(sp.circuit)]
            chk[var]["mid_eq_spinnet_mapped"] = o[nT:len(o) - nT] == mid
        # prefix / suffix identical between general and compressed
        og = ops(tcs[("lsh", "general")].circuit); oc = ops(tcs[("lsh", "compressed")].circuit)
        chk["pre_general_eq_compressed"] = og[:nT] == oc[:nT]; chk["suf_general_eq_compressed"] = og[len(og) - nT:] == oc[len(oc) - nT:]
        r["transcoder"] = chk
        r["transcoder_cx_T_plus_Tdag"] = counts.logical(T.circuit)["cx"] + counts.logical(Td.circuit)["cx"]
        r["share_comp"] = r["lsh_compressed"]["cx"] - r["spinnet_compressed"]["cx"]; r["share_gen"] = r["lsh_general"]["cx"] - r["spinnet_general"]["cx"]
        rows.append(r); print(json.dumps(r), flush=True)
json.dump(dict(theta="dt(B=0), g2=4, m=0.75", rows=rows), open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/025/counts.json", "w"), indent=1)
