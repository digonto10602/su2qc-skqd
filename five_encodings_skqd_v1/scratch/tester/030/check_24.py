from common import *
import time
Lx=4; codec=get_codec("twelve",Lx)
psi = state(Lx, 2, 41); SHOTS=2_000_000
t=time.time(); got = skqd_run.sample("twelve", Lx, psi, SHOTS, np.random.default_rng(401)); ts=time.time()-t
print("sample 2x4 sector 2B=2:", len(got), "strings, ", ts, "s, tables", len(skqd_run._tables), skqd_run._table_bytes/2**20, "MiB", flush=True)
# class counts vs label draw
cl, mem = skqd_run._classes(Lx)
lab = sample_counts(psi, SHOTS, np.random.default_rng(401))
# exact distribution (own implementation)
t=time.time(); A = exact_sparse(codec, psi); print("exact built", len(A), time.time()-t, flush=True)
p = {k: abs(a)**2 for k,a in A.items()}
st, dof, pv = pearson(got, p, SHOTS)
res = dict(Lx=4, twoB=2, state_seed=41, rng_seed=401, shots=SHOTS, sum_p=sum(p.values()), n_support=len(p), chi2=st, dof=dof, p_value=pv, outside=len([k for k in got if p.get(k,0)<=1e-14]), total=sum(got.values()), sample_seconds=ts)
print(res); json.dump(res, open("check_24.json","w"), indent=1, default=float)
