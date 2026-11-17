"""Independent check of the compressed twelve plaquette (plan 003 step 4.1).  Tester 022.
(a) compressed circuit simulated by qiskit Statevector (16 wires, independent of the vendored sparse simulator)
    vs dense scipy.linalg.expm(-i theta H_plaq|sector) on a local cover of B=0 and B=1;
(b) general twelve plaquette (34 wires) vs compressed via the vendored sparse simulator, same cover;
(c) CX counts."""
import sys, json, subprocess, itertools
import numpy as np, scipy.linalg as sl, scipy.sparse as sp
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import conftest as C
from qiskit.quantum_info import Statevector
fenc = C.fenc
terms = fenc("terms"); codecs = fenc("codecs"); counts = fenc("counts")

def sector_block_exact(Lx, P, theta, g2, m, twoBs=(0, 2)):
    M = C.skqd_model(Lx)
    O = C.term_operator(Lx, "plaq", P, g2, m).tocsr()
    res = {}
    for t in twoBs:
        s = np.asarray(M.basis.sector(t))
        B = O[s][:, s].toarray()
        leak = abs(O[s][:, :]).sum() - abs(O[s][:, s]).sum()  # rows outside never matter; check columns
        Ocols = O[:, s].tocsr()
        outside = np.setdiff1d(np.arange(M.basis.dim), s)
        leak = abs(Ocols[outside]).sum() if len(outside) else 0.0
        U = sl.expm(-1j * theta * B)
        res[t] = (s, U, float(leak))
    return M, res

def run_local_sv(tc, keys_amps):
    """keys_amps: list of (key, amp) = one input column; returns dict key->amp of output with ancillas |0>, and dirty norm."""
    qc = tc.circuit; k = len(tc.qubits); n = qc.num_qubits
    mask = 0
    for q in tc.qubits: mask |= 1 << q
    out = {}; dirty2 = 0.0
    # group by env (inputs within one encoded column share env in twelve? handle general)
    acc = {}
    for key, a in keys_amps:
        env = key & ~mask
        loc = sum(((key >> q) & 1) << i for i, q in enumerate(tc.qubits))
        acc.setdefault(env, np.zeros(2 ** n, complex))[loc] += a
    for env, vec in acc.items():
        sv = Statevector(vec).evolve(qc).data
        idx = np.nonzero(np.abs(sv) > 1e-18)[0]
        for i in idx:
            if i >> k:
                continue
            key = env
            for j, q in enumerate(tc.qubits):
                key |= ((int(i) >> j) & 1) << q
            out[key] = out.get(key, 0) + sv[i]
        dirty2 += float(np.sum(np.abs(sv[2 ** k:]) ** 2))
    return out, dirty2 ** 0.5

def dist_phase(outs, refs):
    """outs, refs: lists of dict key->amp; one global phase; returns max column distance."""
    ov = sum(np.vdot(np.array([r.get(k, 0) for k in set(o) | set(r)]), np.array([o.get(k, 0) for k in set(o) | set(r)])) for o, r in zip(outs, refs))
    phi = np.angle(ov)
    worst = 0
    for o, r in zip(outs, refs):
        ks = set(o) | set(r)
        d = np.sqrt(sum(abs(o.get(k, 0) - np.exp(1j * phi) * r.get(k, 0)) ** 2 for k in ks))
        worst = max(worst, d)
    return float(worst)

results = []
cases = [(2, 0), (3, 0), (3, 1)]
points = [(4.0, 0.75, "dt", 1.0), (4.0, 0.75, "0.37dt", 0.37), (2.0, 0.375, "dt", 1.0)]
for Lx, P in cases:
    codec = codecs.get_codec("twelve", Lx)
    cover = C.local_cover(Lx, "plaq", P, cap=60); print("cover", Lx, P, len(cover), flush=True)
    for g2, m, lab, fac in points:
        dt = float(C.skqd_model(Lx).reference(g2, 0, m=m).dt)
        theta = fac * dt
        M, ex = sector_block_exact(Lx, P, theta, g2, m)
        # exact image of each column
        refs = []; ins = []
        for c in cover:
            t = 0 if c in set(M.basis.sector(0)) else 2
            s, U, leak = ex[t]
            j = int(np.nonzero(s == c)[0][0])
            col = U[:, j]
            r = {}
            for b, v in zip(s, col):
                if abs(v) < 1e-15: continue
                keys, amps = codec.encode(int(b))
                for kk, aa in zip(keys, amps):
                    r[int(kk)] = r.get(int(kk), 0) + v * aa
            refs.append(r)
            keys, amps = codec.encode(int(c))
            ins.append([(int(kk), complex(aa)) for kk, aa in zip(keys, amps)])
        tcc = terms.build_term("twelve", Lx, "plaq", P, theta, g2, m, variant="compressed")
        tcg = terms.build_term("twelve", Lx, "plaq", P, theta, g2, m, variant="general")
        outs = []; dmax = 0
        for col in ins:
            o, d = run_local_sv(tcc, col); outs.append(o); dmax = max(dmax, d)
        err_a = dist_phase(outs, refs)
        # (b) general vs compressed via vendored sparse sim
        k0, c0, a0 = C.encode_columns(codec, cover)
        kc, cc, ac, sc = C.apply_term_circuit(tcc, k0, c0, a0, len(cover))
        kg, cg, ag, sg = C.apply_term_circuit(tcg, k0, c0, a0, len(cover))
        err_gen_vs_comp, _ = C.column_errors((kc, cc, ac), (kg, cg, ag), len(cover), None)
        # general vs exact via locked helper
        ref_t = C.encode_superpositions(codec, sp.csc_matrix(np.zeros((1, 1)))) if False else None
        err_gen_exact, _ = C.term_error(codec, tcg, Lx, "plaq", P, theta, g2, m, cover)
        cx_c = counts.logical(tcc.circuit)["cx"]; cx_g = counts.logical(tcg.circuit)["cx"]
        row = dict(Lx=Lx, plaq=P, g2=g2, m=m, theta_label=lab, theta=theta, n_cover=len(cover),
                   err_compressed_vs_dense_expm_qiskitSV=err_a, max_dirty_anc_norm=float(dmax),
                   err_general_vs_compressed_sparse=err_gen_vs_comp, err_general_vs_exact=err_gen_exact,
                   cx_compressed=cx_c, cx_general=cx_g, n_wires_c=tcc.circuit.num_qubits, n_anc_c=tcc.n_anc,
                   sector_leak_of_Hplaq=max(ex[t][2] for t in ex), meta=tcc.meta)
        print({k: v for k, v in row.items() if k != "meta"}, flush=True)
        results.append(row)
json.dump(dict(commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip(), dirty=True,
               seed="local_cover default (conftest SEED), cap=60", rows=results),
          open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/022/phys_check.json", "w"), indent=1, default=str)
