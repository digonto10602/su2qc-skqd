from common import *
import scipy.sparse as sp
res = {}
# ---------------- 2x2 : dense encoded state vector (2^20 amplitudes)
Lx = 2
codec = get_codec("twelve", Lx); dim = ks.model(Lx).basis.dim; nq = codec.n_qubits
cl, mem = skqd_run._classes(Lx)
print("2x2: dim", dim, "classes", len(mem), "members per class max", max(len(m) for m in mem), "nq", nq)
# columns of the encoding isometry (sparse 2^20 x 82)
rows, cols, vals = [], [], []
for b in range(dim):
    k, a = codec.encode(b); rows += list(k); cols += [b]*len(k); vals += list(a)
V = sp.csc_matrix((vals, (rows, cols)), shape=(2**nq, dim))
G = (V.conj().T @ V).toarray()
res["2x2_gram_max_dev_from_identity"] = float(np.abs(G-np.eye(dim)).max())
print("Gram dev", res["2x2_gram_max_dev_from_identity"])
# disjointness of key sets between classes
owner = {}; coll = 0
for b in range(dim):
    for k in codec.encode(b)[0].tolist():
        c = int(cl[b])
        if owner.setdefault(k, c) != c: coll += 1
res["2x2_cross_class_key_collisions"] = coll
print("cross-class key collisions", coll)

SHOTS = 2_000_000
res["2x2"] = []
for tag, twoB, sseed, gseed in (("sector B=0", 0, 11, 201), ("sector 2B=2", 2, 12, 202), ("all labels", None, 13, 203)):
    psi = state(Lx, twoB, sseed)
    dense = V @ psi                                           # full encoded state vector
    nz = np.nonzero(np.abs(dense) > 0)[0]
    p_dense = {int(s): float(abs(dense[s])**2) for s in nz}
    # formula of section 3.2: sum_labels |psi_b|^2 * |A(s)|^2 / w_C  (class weight w_C)
    A = exact_sparse(codec, psi)
    w = {c: float(sum(abs(psi[b])**2 for b in m)) for c, m in enumerate(mem)}
    p_formula = {}
    for b in range(dim):
        if abs(psi[b]) == 0: continue
        c = int(cl[b])
        keys, a = codec.encode(b)
        Asq = {int(k): abs(sum(psi[bb]*dict(zip(codec.encode(bb)[0].tolist(), codec.encode(bb)[1]))[int(k)] if int(k) in set(codec.encode(bb)[0].tolist()) else 0 for bb in mem[c]))**2 for k in keys}
        norm = sum(Asq.values())
        for k in Asq: p_formula[k] = p_formula.get(k, 0.0) + abs(psi[b])**2 * Asq[k]/norm / (1.0 if True else 1)   # per-class weight enters via |psi_b|^2 (1 member/class at 2x2)
    tot = sum(p_dense.values())
    dev_formula = max(abs(p_formula.get(s,0)-p_dense.get(s,0)) for s in set(p_dense)|set(p_formula))
    got = skqd_run.sample("twelve", Lx, psi, SHOTS, np.random.default_rng(gseed))
    st, dof, pv = pearson(got, p_dense, SHOTS)
    outside = [k for k in got if k not in p_dense]
    r = dict(case=tag, sample_seed=sseed, rng_seed=gseed, shots=SHOTS, sum_dense=tot, n_support=len(p_dense),
             max_dev_formula_vs_dense=dev_formula, chi2=st, dof=dof, p_value=pv, TV=tv(got,p_dense,SHOTS),
             TV_expected_scale=float(np.sqrt(len(p_dense)/(2*np.pi*SHOTS))) , outside_support=len(outside), total=sum(got.values()))
    res["2x2"].append(r); print(r, flush=True)
json.dump(res, open("check_b_2x2.json","w"), indent=1)
