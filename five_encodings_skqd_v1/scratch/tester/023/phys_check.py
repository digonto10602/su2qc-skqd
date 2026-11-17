"""Tester 023 check 3b: r05-F2-005 outer="zero"/"gauss" vs dense scipy.linalg.expm(-i theta H_plaq|sector) on a local cover of B=0 and B=1;
qiskit Statevector on the circuit with idle wires dropped (independent of the vendored sparse simulator); CX counts.
Also vs the locked helper term_error as a cross-check.  Usage: phys_check.py <Lx>:<P> ..."""
import sys, json, subprocess
import numpy as np, scipy.linalg as sl
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
terms = C.fenc("terms.twelve"); codecs = C.fenc("codecs"); counts = C.fenc("counts")
import os
CAP = int(sys.argv[1]); SVN = int(os.environ.get('SVN', '1000')); specs = [tuple(map(int, a.split(":"))) for a in sys.argv[2:]]

def reduce_circuit(tc):
    qc = tc.circuit; k = len(tc.qubits)
    used = sorted({qc.find_bit(q).index for inst in qc.data for q in inst.qubits} | set(range(k)))
    mp = {w: i for i, w in enumerate(used)}
    out = QuantumCircuit(len(used))
    for inst in qc.data:
        out.append(inst.operation, [mp[qc.find_bit(q).index] for q in inst.qubits], [])
    return out

def run_local_sv(tc, red, keys_amps):
    k = len(tc.qubits); n = red.num_qubits
    mask = 0
    for q in tc.qubits: mask |= 1 << q
    acc = {}
    for key, a in keys_amps:
        env = key & ~mask
        loc = sum(((key >> q) & 1) << i for i, q in enumerate(tc.qubits))
        acc.setdefault(env, np.zeros(2 ** n, complex))[loc] += a
    out = {}; dirty2 = 0.0
    for env, vec in acc.items():
        sv = Statevector(vec).evolve(red).data
        for i in np.nonzero(np.abs(sv) > 1e-18)[0]:
            if i >> k: continue
            key = env
            for j, q in enumerate(tc.qubits): key |= ((int(i) >> j) & 1) << q
            out[key] = out.get(key, 0) + sv[i]
        dirty2 += float(np.sum(np.abs(sv[2 ** k:]) ** 2))
    return out, dirty2 ** 0.5

def dist_phase(outs, refs):
    ov = 0
    for o, r in zip(outs, refs):
        ks = sorted(set(o) | set(r))
        ov += np.vdot(np.array([r.get(k, 0) for k in ks]), np.array([o.get(k, 0) for k in ks]))
    phi = np.angle(ov); worst = 0
    for o, r in zip(outs, refs):
        ks = set(o) | set(r)
        worst = max(worst, np.sqrt(sum(abs(o.get(k, 0) - np.exp(1j * phi) * r.get(k, 0)) ** 2 for k in ks)))
    return float(worst)

results = []
points = [(4.0, 0.75), (2.0, 0.375)]
for Lx, P in specs:
    codec = codecs.get_codec("twelve", Lx); M = C.skqd_model(Lx)
    cover = C.local_cover(Lx, "plaq", P, cap=CAP); print("cover", Lx, P, len(cover), flush=True)
    s0 = set(M.basis.sector(0).tolist())
    for g2, m in points:
        dt = float(M.reference(g2, 0, m=m).dt)
        for lab, fac in (("dt", 1.0), ("0.37dt", 0.37)):
            theta = fac * dt
            O = C.term_operator(Lx, "plaq", P, g2, m).tocsr()
            ex = {}
            for t in (0, 2):
                s = np.asarray(M.basis.sector(t)); B = O[:, s][s].toarray() if False else O[s][:, s].toarray()
                ex[t] = (s, sl.expm(-1j * theta * B))
            refs, ins = [], []
            for c in cover:
                t = 0 if c in s0 else 2
                s, U = ex[t]; j = int(np.nonzero(s == c)[0][0]); r = {}
                for b, v in zip(s, U[:, j]):
                    if abs(v) < 1e-15: continue
                    kk, aa = codec.encode(int(b))
                    for k_, a_ in zip(kk, aa): r[int(k_)] = r.get(int(k_), 0) + v * a_
                refs.append(r)
                kk, aa = codec.encode(int(c)); ins.append([(int(k_), complex(a_)) for k_, a_ in zip(kk, aa)])
            row = dict(n_cover_sv=min(SVN, len(cover)), Lx=Lx, plaq=P, g2=g2, m=m, theta_label=lab, theta=theta, n_cover=len(cover))
            for outer in ("zero", "gauss"):
                tc = terms.plaquette_archive(Lx, P, theta, g2, m, entry_id="r05-F2-005", outer=outer)
                red = reduce_circuit(tc)
                outs = []; dmax = 0
                for col in ins[:SVN]:
                    o, d = run_local_sv(tc, red, col); outs.append(o); dmax = max(dmax, d)
                row[f"{outer}_err_qiskitSV_vs_dense_expm"] = dist_phase(outs, refs[:SVN])
                row[f"{outer}_dirty_anc"] = float(dmax)
                row[f"{outer}_cx"] = counts.logical(tc.circuit)["cx"]
                row[f"{outer}_wires_full"] = tc.circuit.num_qubits; row[f"{outer}_wires_simulated"] = red.num_qubits
                row[f"{outer}_n_anc"] = tc.n_anc; row[f"{outer}_n_qubits"] = len(tc.qubits)
                # cross-check with the locked helper (sparse simulator)
                row[f"{outer}_err_locked_helper"] = C.term_error(codec, tc, Lx, "plaq", P, theta, g2, m, cover)[0]
            print({k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in row.items()}, flush=True)
            results.append(row)
json.dump(dict(commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip(), tree="uncommitted step 4.2",
               seed="conftest local_cover default, cap=%d" % CAP, rows=results),
          open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/023/phys_check_%s.json" % "_".join(f"{a}x{b}" for a, b in specs), "w"), indent=1, default=str)
