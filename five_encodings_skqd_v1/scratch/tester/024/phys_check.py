"""Tester 024 check 3: spinnet compressed plaquette (r02-F1-002 in the wrapper) vs exact exp(-i theta H_plaq) (expm_multiply on the package
operator, sector blocks) and vs the general wrapped circuit; Qiskit Statevector with idle wires dropped (independent of the vendored
sparse simulator).  Usage: phys_check.py <ncols> <Lx>:<P> ..."""
import sys, os, json, subprocess, time
import numpy as np, scipy.sparse.linalg as spl
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
terms = C.fenc("terms"); codecs = C.fenc("codecs"); counts = C.fenc("counts")
NC = int(sys.argv[1]); specs = [tuple(map(int, a.split(":"))) for a in sys.argv[2:]]

def reduce_circuit(tc):
    qc = tc.circuit; k = len(tc.qubits)
    used = sorted({qc.find_bit(q).index for inst in qc.data for q in inst.qubits} | set(range(k)))
    mp = {w: i for i, w in enumerate(used)}
    out = QuantumCircuit(len(used), global_phase=qc.global_phase)
    for inst in qc.data:
        out.append(inst.operation, [mp[qc.find_bit(q).index] for q in inst.qubits], [])
    return out

def run_local_sv(tc, red, key_amps):
    k = len(tc.qubits); n = red.num_qubits
    mask = 0
    for q in tc.qubits: mask |= 1 << q
    acc = {}
    for key, a in key_amps:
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
    codec = codecs.get_codec("spinnet", Lx); M = C.skqd_model(Lx)
    cover = C.local_cover(Lx, "plaq", P, cap=None)
    # seeded subset for the Qiskit simulation, spread over both sectors
    rng = np.random.default_rng(20261117)
    sel = sorted(rng.choice(len(cover), min(NC, len(cover)), replace=False).tolist())
    cols = [cover[i] for i in sel]
    print("cover", Lx, P, len(cover), "sim cols", len(cols), flush=True)
    for g2, m in points:
        dt = float(M.reference(g2, 0, m=m).dt)
        O = C.term_operator(Lx, "plaq", P, g2, m).tocsr()
        for lab, fac in (("dt", 1.0), ("0.37dt", 0.37)):
            theta = fac * dt
            E = np.zeros((M.basis.dim, len(cols)), complex); E[np.asarray(cols), np.arange(len(cols))] = 1.0
            V = spl.expm_multiply(-1j * theta * O, E)   # exact columns, full label space (H_plaq preserves the sector)
            refs = []; ins = []
            for j, c in enumerate(cols):
                r = {}
                for b in np.nonzero(np.abs(V[:, j]) > 1e-15)[0]:
                    kk, aa = codec.encode(int(b))
                    for k_, a_ in zip(kk, aa): r[int(k_)] = r.get(int(k_), 0) + V[b, j] * a_
                refs.append(r)
                kk, aa = codec.encode(int(c)); ins.append([(int(k_), complex(a_)) for k_, a_ in zip(kk, aa)])
            row = dict(Lx=Lx, plaq=P, g2=g2, m=m, theta_label=lab, theta=theta, n_cover=len(cover), n_sim=len(cols),
                       sectors=sorted({0 if c in set(M.basis.sector(0).tolist()) else 2 for c in cols}))
            outs = {}
            for var in (("compressed", "general") if os.environ.get("GEN", "1") == "1" else ("compressed",)):
                tc = terms.build_term("spinnet", Lx, "plaq", P, theta, g2, m, variant=var)
                red = reduce_circuit(tc); t0 = time.time()
                o = []; dmax = 0
                for col in ins:
                    oo, d = run_local_sv(tc, red, col); o.append(oo); dmax = max(dmax, d)
                outs[var] = o
                row[f"{var}_err_vs_exact"] = dist_phase(o, refs)
                row[f"{var}_dirty_anc"] = float(dmax)
                row[f"{var}_cx"] = counts.logical(tc.circuit)["cx"]
                row[f"{var}_wires"] = [tc.circuit.num_qubits, red.num_qubits]; row[f"{var}_n_anc"] = tc.n_anc
                row[f"{var}_secs"] = time.time() - t0
                if var == "compressed":
                    # sign / angle negative controls (same circuit, wrong exact references)
                    Vn = spl.expm_multiply(+1j * theta * O, E)
                    rn = []
                    for j, c in enumerate(cols):
                        r = {}
                        for b in np.nonzero(np.abs(Vn[:, j]) > 1e-15)[0]:
                            kk, aa = codec.encode(int(b))
                            for k_, a_ in zip(kk, aa): r[int(k_)] = r.get(int(k_), 0) + Vn[b, j] * a_
                        rn.append(r)
                    row["compressed_err_vs_exact_minus_theta"] = dist_phase(o, rn)
            if "general" in outs: row["compressed_vs_general"] = dist_phase(outs["compressed"], outs["general"])
            print({k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in row.items()}, flush=True)
            results.append(row)
json.dump(dict(commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip(), tree="uncommitted step 4.3",
               seed="rng 20261117 subset of conftest local_cover (cap=None)", rows=results),
          open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/024/phys%s_%s.json" % (os.environ.get("TAG", ""), "_".join(f"{a}x{b}" for a, b in specs)), "w"), indent=1, default=str)
