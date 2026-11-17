"""Tester 026 check 3.  usage: phys.py <enc> <Lx> <nref|all> <ks comma> [points idx comma] [out.json]"""
import sys, json, time, subprocess
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/026")
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/tests/acceptance")
import numpy as np, conftest as C
from vsim import apply_term, dist, merge
from skqd.krylov import apply_groups, basis_vector, term_groups, references
terms = C.fenc("terms"); counts = C.fenc("counts")
name, Lx = sys.argv[1], int(sys.argv[2]); nref = None if sys.argv[3] == "all" else int(sys.argv[3])
ks = [int(x) for x in sys.argv[4].split(",")]
pts = [int(x) for x in (sys.argv[5] if len(sys.argv) > 5 else "0,1").split(",")]
out_json = sys.argv[6] if len(sys.argv) > 6 else None
M = C.skqd_model(Lx); codec = C.fenc("codecs").get_codec(name, Lx)
seq = terms.term_sequence(Lx)

def ops_of(qc): return [(i.operation.name, tuple(qc.find_bit(q).index for q in i.qubits), tuple(round(float(p), 15) for p in i.operation.params)) for i in qc.data]
def same_step(a, b):
    if len(a) != len(b): return False
    return all(x.qubits == y.qubits and x.n_anc == y.n_anc and ops_of(x.circuit) == ops_of(y.circuit)
               and abs(x.circuit.global_phase - y.circuit.global_phase) < 1e-15 for x, y in zip(a, b))

def run(step, key0, amp0):
    k, a = np.asarray(key0, dtype=np.int64), np.asarray(amp0, dtype=complex); dm = 0.0
    for tc in step:
        k, a, d = apply_term(tc, k, a); dm = max(dm, d)
    return k, a, dm

def enc_ref(V):
    K = []; A = []
    for b in np.nonzero(np.abs(V) > 1e-15)[0]:
        kk, aa = codec.encode(int(b)); K.append(np.asarray(kk, dtype=np.int64)); A.append(V[b] * np.asarray(aa, dtype=complex))
    return merge(np.concatenate(K), np.concatenate(A))

rows = []
for pi in pts:
    g2, m = C.POINTS[pi]
    groups = term_groups(M.terms, g2, m)
    for twoB in (0, 2):
        refs = [int(r) for r in references(M.basis, twoB)]
        nall = len(refs)
        if nref is not None and nref < nall:
            rng = np.random.default_rng(20261117); refs = sorted(rng.choice(refs, nref, replace=False).tolist())
        dt = float(M.reference(g2, twoB, m=m).dt)
        for kk_ in ks:
            theta = kk_ * dt
            t0 = time.time()
            sc = terms.build_step(name, Lx, theta, g2, m, variant="compressed")
            sg = terms.build_step(name, Lx, theta, g2, m, variant="general")
            if name == "lsh":   # product of the per-term lsh compressed circuits T^dag C T, one per term, in term order
                sp_ = [terms.build_term("lsh", Lx, kd, ix, theta, g2, m, variant="compressed") for kd, ix in seq]
            else:               # product of the terms built one at a time
                sp_ = [terms.build_term(name, Lx, kd, ix, theta, g2, m, variant="compressed") for kd, ix in seq]
            same_prod = same_step(sc, sp_) if name != "lsh" else None
            # for lsh: the T / terms / T^dag step must have the same op list in the middle as the spin-network step
            cx_c = sum(counts.logical(t.circuit)["cx"] for t in sc); cx_g = sum(counts.logical(t.circuit)["cx"] for t in sg)
            e_ref = e_gen = e_prod = 0.0; dm = 0.0; nk = 0
            for r in refs:
                k0, a0 = codec.encode(int(r))
                Vr = apply_groups(groups, basis_vector(M.basis.dim, int(r)), theta); Vr = np.where(np.abs(Vr) < 1e-15, 0, Vr)
                kr, ar = enc_ref(Vr)
                kc, ac, d1 = run(sc, k0, a0); kg, ag, d2 = run(sg, k0, a0)
                e_ref = max(e_ref, dist(kc, ac, kr, ar)); e_gen = max(e_gen, dist(kc, ac, kg, ag)); dm = max(dm, d1, d2); nk = max(nk, len(kc))
                if name == "lsh":
                    kp, ap, d3 = run(sp_, k0, a0); e_prod = max(e_prod, dist(kc, ac, kp, ap), dist(kp, ap, kr, ar)); dm = max(dm, d3)
                else:
                    kp, ap, d3 = run(sp_, k0, a0); e_prod = max(e_prod, dist(kc, ac, kp, ap))
            # negative control: wrong angle 1.5 theta on the compressed step against the reference at theta (first ref)
            neg = None
            if Lx == 2 and kk_ == ks[0]:
                st2 = terms.build_step(name, Lx, 1.5 * theta, g2, m, variant="compressed")
                r = refs[0]; k0, a0 = codec.encode(int(r))
                Vr = apply_groups(groups, basis_vector(M.basis.dim, int(r)), theta); kr, ar = enc_ref(np.where(np.abs(Vr) < 1e-15, 0, Vr))
                kk2, aa2, _ = run(st2, k0, a0); neg = dist(kk2, aa2, kr, ar)
            row = dict(enc=name, Lx=Lx, g2=g2, m=m, twoB=twoB, k=kk_, theta=theta, n_refs=len(refs), n_refs_sector=nall, cx_compressed=cx_c, cx_general=cx_g,
                       err_vs_package_coarse_step=e_ref, err_vs_general_step=e_gen, err_vs_product_of_terms=e_prod, same_ops_step_vs_product=same_prod,
                       dirty_ancilla_max=dm, max_out_keys=nk, negative_control_1p5theta=neg, seconds=time.time() - t0)
            rows.append(row); print(json.dumps(row), flush=True)
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd="/home/digimonk/Projects/su2qc-skqd").stdout.strip()
if out_json: json.dump(dict(commit=commit, tree="uncommitted step-4.5 changes", argv=sys.argv, seed=20261117, rows=rows), open(out_json, "w"), indent=1)
import resource
print("PEAK_RSS_GiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, flush=True)
