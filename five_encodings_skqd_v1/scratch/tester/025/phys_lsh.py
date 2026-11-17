"""Tester 025 check 3: lsh compressed plaquette vs exact exp(-i theta H_plaq) (expm_multiply on the package operator) and vs the general
lsh circuit; own sparse simulator (sparse_sim.py).  Usage: phys_lsh.py <ncols> <Lx>:<P> ..."""
import sys, os, json, subprocess, time
import numpy as np, scipy.sparse.linalg as spl
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/025")
import conftest as C
from sparse_sim import evolve
terms = C.fenc("terms"); codecs = C.fenc("codecs"); counts = C.fenc("counts")
NC = int(sys.argv[1]); specs = [tuple(map(int, a.split(":"))) for a in sys.argv[2:]]
GEN = os.environ.get("GEN", "1") == "1"

def run_col(tc, col):
    k = len(tc.qubits); mask = 0
    for q in tc.qubits: mask |= 1 << q
    st = {}; envs = set()
    for key, a in col:
        env = key & ~mask; envs.add(env)
        loc = sum(((key >> q) & 1) << i for i, q in enumerate(tc.qubits))
        st[loc] = st.get(loc, 0) + a
    assert len(envs) == 1; env = envs.pop()
    out = evolve(tc.circuit, st)
    res = {}; dirty2 = 0.0
    for i, a in out.items():
        if i >> k: dirty2 += abs(a) ** 2; continue
        key = env
        for j, q in enumerate(tc.qubits): key |= ((i >> j) & 1) << q
        res[key] = res.get(key, 0) + a
    return res, dirty2 ** 0.5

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

def to_ref(codec, V, j):
    r = {}
    for b in np.nonzero(np.abs(V[:, j]) > 1e-15)[0]:
        kk, aa = codec.encode(int(b))
        for k_, a_ in zip(kk, aa): r[int(k_)] = r.get(int(k_), 0) + V[b, j] * a_
    return r

results = []
points = [(4.0, 0.75), (2.0, 0.375)]
for Lx, P in specs:
    codec = codecs.get_codec("lsh", Lx); M = C.skqd_model(Lx)
    cover = C.local_cover(Lx, "plaq", P, cap=None)
    rng = np.random.default_rng(20261117)
    sel = sorted(rng.choice(len(cover), min(NC, len(cover)), replace=False).tolist())
    cols = [cover[i] for i in sel]
    sec0 = set(M.basis.sector(0).tolist())
    print("cover", Lx, P, len(cover), "sim cols", len(cols), "in sector 0:", sum(c in sec0 for c in cols), flush=True)
    for g2, m in points:
        dt = float(M.reference(g2, 0, m=m).dt)
        O = C.term_operator(Lx, "plaq", P, g2, m).tocsr()
        herm = abs(O - O.getH()).max()
        for lab, fac in (("dt", 1.0), ("0.37dt", 0.37)):
            theta = fac * dt
            E = np.zeros((M.basis.dim, len(cols)), complex); E[np.asarray(cols), np.arange(len(cols))] = 1.0
            V = spl.expm_multiply(-1j * theta * O, E); Vn = spl.expm_multiply(+1j * theta * O, E)
            refs = [to_ref(codec, V, j) for j in range(len(cols))]; refn = [to_ref(codec, Vn, j) for j in range(len(cols))]
            ins = []
            for c in cols:
                kk, aa = codec.encode(int(c)); ins.append([(int(k_), complex(a_)) for k_, a_ in zip(kk, aa)])
            row = dict(Lx=Lx, plaq=P, g2=g2, m=m, theta_label=lab, theta=theta, n_cover=len(cover), n_sim=len(cols),
                       n_sector0=sum(c in sec0 for c in cols), n_sector2=sum(c not in sec0 for c in cols), herm_Hplaq=float(herm))
            outs = {}
            for var in (("compressed", "general") if GEN else ("compressed",)):
                tc = terms.build_term("lsh", Lx, "plaq", P, theta, g2, m, variant=var)
                t0 = time.time(); o = []; dmax = 0
                for col in ins:
                    oo, d = run_col(tc, col); o.append(oo); dmax = max(dmax, d)
                outs[var] = o
                row[f"{var}_err_vs_exact"] = dist_phase(o, refs)
                row[f"{var}_err_vs_exact_minus_theta"] = dist_phase(o, refn)
                row[f"{var}_dirty_anc"] = float(dmax)
                row[f"{var}_cx"] = counts.logical(tc.circuit)["cx"]
                row[f"{var}_wires"] = tc.circuit.num_qubits; row[f"{var}_n_anc"] = tc.n_anc
                row[f"{var}_secs"] = time.time() - t0
                # unitarity of the realised map on the columns: output norm
                row[f"{var}_norm_dev"] = float(max(abs(sum(abs(a) ** 2 for a in oo.values()) - 1) for oo in o))
            if "general" in outs: row["compressed_vs_general"] = dist_phase(outs["compressed"], outs["general"])
            print({k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in row.items()}, flush=True)
            results.append(row)
json.dump(dict(commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"]).decode().strip(), tree="uncommitted step 4.4",
               seed="rng 20261117 subset of conftest local_cover (cap=None, default seed 20261116)", rows=results),
          open("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/025/phys%s_%s.json" % (os.environ.get("TAG", ""), "_".join(f"{a}x{b}" for a, b in specs)), "w"), indent=1, default=str)
