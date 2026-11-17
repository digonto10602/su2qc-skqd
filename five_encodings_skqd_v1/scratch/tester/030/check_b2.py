from common import *
from scipy.stats import kstest
res = {}
# 2x2 replicate p-values (uniformity)
codec = get_codec("twelve", 2); psi = state(2, 0, 11); A = exact_sparse(codec, psi)
pd_ = {k: abs(a)**2 for k, a in A.items()}
pv = []
for s in range(300, 340):
    got = skqd_run.sample("twelve", 2, psi, 1_000_000, np.random.default_rng(s)); pv.append(pearson(got, pd_, 1_000_000)[2])
res["2x2_replicates"] = dict(n=len(pv), seeds=[300,339], shots_each=1_000_000, ks_p_uniform=float(kstest(pv, "uniform").pvalue), min_p=min(pv), max_p=max(pv))
print(res["2x2_replicates"], flush=True)

# 2x3
Lx = 3
codec = get_codec("twelve", Lx); dim = ks.model(Lx).basis.dim
cl, mem = skqd_run._classes(Lx)
owner = {}; coll = 0; gram_dev = 0.0; multi_share = 0
for c, m in enumerate(mem):
    enc = [codec.encode(int(b)) for b in m]
    allk = np.unique(np.concatenate([k for k,_ in enc]))
    for k in allk.tolist():
        if owner.setdefault(k, c) != c: coll += 1
    T = np.zeros((len(allk), len(m)), complex)
    for i,(k,a) in enumerate(enc): T[np.searchsorted(allk,k), i] = a
    gram_dev = max(gram_dev, float(np.abs(T.conj().T@T - np.eye(len(m))).max()))
    if len(m) > 1 and any(np.count_nonzero(T[r]) > 1 for r in range(len(allk))): multi_share += 1
res["2x3_classes"] = len(mem); res["2x3_cross_class_collisions"] = coll; res["2x3_gram_dev_per_class"] = gram_dev; res["2x3_classes_with_shared_strings"] = multi_share
print({k:v for k,v in res.items() if k.startswith("2x3")}, flush=True)

SHOTS = 2_000_000; res["2x3"] = []
for tag, twoB, sseed, gseed in (("sector B=0", 0, 21, 211), ("all labels", None, 23, 213)):
    psi = state(Lx, twoB, sseed)
    A = exact_sparse(codec, psi); p = {k: abs(a)**2 for k,a in A.items()}
    inc = {}
    for b in np.nonzero(psi)[0]:
        k, a = codec.encode(int(b))
        for kk, aa in zip(k.tolist(), a.tolist()): inc[kk] = inc.get(kk,0.0) + abs(psi[b])**2*abs(aa)**2
    # the plan 3.2 formula: P(C) * |A(s)|^2 / sum_s |A|^2
    p_plan = {}
    for c, m in enumerate(mem):
        wC = float(np.sum(np.abs(psi[m])**2))
        if wC == 0: continue
        ks_ = [k for k in set().union(*[set(codec.encode(int(b))[0].tolist()) for b in m])]
        Asq = {k: abs(A.get(k,0))**2 for k in ks_}; z = sum(Asq.values())
        for k in ks_: p_plan[k] = wC*Asq[k]/z
    dev = max(abs(p_plan.get(s,0)-p.get(s,0)) for s in set(p)|set(p_plan))
    got = skqd_run.sample("twelve", Lx, psi, SHOTS, np.random.default_rng(gseed))
    st, dof, pvv = pearson(got, p, SHOTS); sti, dofi, pvi = pearson(got, inc, SHOTS)
    r = dict(case=tag, state_seed=sseed, rng_seed=gseed, shots=SHOTS, sum_p=sum(p.values()), n_support=len(p), max_dev_plan_formula_vs_coherent=dev,
             chi2=st, dof=dof, p_value=pvv, TV=tv(got,p,SHOTS), chi2_incoherent=sti, dof_incoherent=dofi, p_incoherent=pvi,
             outside=len([k for k in got if p.get(k,0) <= 1e-14]), total=sum(got.values()))
    res["2x3"].append(r); print(r, flush=True)

# exact cancellation: choose a class with a shared string; pick psi on 2 members such that A(s*) = 0
done = False
for c, m in enumerate(mem):
    if len(m) < 2: continue
    enc = {int(b): dict(zip(*[x.tolist() for x in codec.encode(int(b))])) for b in m}
    for i in range(len(m)):
        for j in range(i+1, len(m)):
            shared = set(enc[int(m[i])]) & set(enc[int(m[j])])
            if shared:
                s0 = sorted(shared)[0]; ai, aj = enc[int(m[i])][s0], enc[int(m[j])][s0]
                psi = np.zeros(dim, complex); psi[m[i]] = aj; psi[m[j]] = -ai; psi /= np.linalg.norm(psi)
                A = exact_sparse(codec, psi); 
                got = skqd_run.sample("twelve", Lx, psi, 1_000_000, np.random.default_rng(5))
                p = {k: abs(a)**2 for k,a in A.items()}
                res["2x3_cancellation"] = dict(class_id=int(c), labels=[int(m[i]), int(m[j])], string=int(s0), exact_prob=abs(A.get(s0,0))**2,
                    sampled_count_at_string=int(got.get(s0,0)), shots=1_000_000, rng_seed=5, chi2_p=pearson(got,{k:v for k,v in p.items() if v>1e-14},1_000_000)[2],
                    outside=len([k for k in got if p.get(k,0)<=1e-14]))
                print(res["2x3_cancellation"]); done = True; break
        if done: break
    if done: break
json.dump(res, open("check_b_2x3.json","w"), indent=1, default=float)
