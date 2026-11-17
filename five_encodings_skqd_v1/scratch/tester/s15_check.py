import sys, json, time, copy, hashlib, resource, importlib.util, pathlib
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
sys.path.insert(0, str(STUDY/"src"))
import fenc
from fenc import ks, paths
import numpy as np
res = {}
# 1. full_space_check refusal
for Lx in (1, 3, 4):
    t = time.time(); rss0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    try:
        ks.full_space_check(Lx); res[f"fsc{Lx}"] = "NO ERROR"
    except ValueError as e:
        res[f"fsc{Lx}"] = f"ValueError({e}) in {time.time()-t:.4f}s, dRSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss-rss0} kB"
# 2. hashes
ref = hashlib.sha256((STUDY.parent/"data/references.json").read_bytes()).hexdigest()
scr = hashlib.sha256((STUDY/"scripts/m1_references.py").read_bytes()).hexdigest()
p = fenc.provenance.provenance(command="x", files=[STUDY/"scripts/m1_references.py"]) if hasattr(fenc,"provenance") else None
from fenc.provenance import provenance
p = provenance(command="x", files=[STUDY/"scripts/m1_references.py"])
res["sha"] = p["sha256"]; res["sha_mine"] = {"references": ref, "script": scr}
res["sha_ok"] = (p["sha256"]["data/references.json"] == ref and p["sha256"]["five_encodings_skqd_v1/scripts/m1_references.py"] == scr)
res["prov_keys"] = {k: p[k] for k in ("git_commit","git_dirty_study","git_dirty_package_src","git_dirty_data","package_commit","provenance_errors")}
res["eigensolver"] = p["eigensolver"]
# 3. cache immutability
before = {Lx: [h.copy() for h in ks.model(Lx).terms.hop] for Lx in (2,)}
tb = ks.model(2).terms
g = ks.groups(2, 4.0)
ref0 = [x.toarray().copy() for x in g]
for x in g: x.data *= 3.0
g[0] *= 2; 
g2 = ks.groups(2, 4.0)
res["copy_mut_cache_intact"] = all(np.array_equal(a.toarray(), b) for a,b in zip(g2, ref0))
cached = ks._groups(2, 4.0, 0.75)
errs = 0
for c in cached:
    for arr in (c.data, c.indices, c.indptr):
        try: arr[0] = arr[0]; 
        except ValueError: errs += 1
res["cache_buffers_readonly_count"] = errs; res["cache_buffers_total"] = 3*len(cached)
try:
    cached[0].data *= 2; res["inplace_on_cache"] = "NO ERROR"
except ValueError as e: res["inplace_on_cache"] = "ValueError"
# do the cached tuple matrices share buffers with package?
M = ks.model(2); H = M.H(4.0, 0.75)
pkgwritable = all(m.data.flags.writeable for m in M.terms.hop)
res["pkg_hop_writable"] = bool(pkgwritable)
# package shares memory with cache?
shares = []
for c in cached:
    for m in list(M.terms.hop):
        shares.append(np.shares_memory(c.data, m.data))
res["cache_shares_memory_with_pkg"] = any(shares)
# package unchanged: recompute H and compare to fresh Model
from skqd.exact import Model
M2 = Model(2)
res["H_pkg_equals_fresh"] = float(abs(M.H(4.0,0.75)-M2.H(4.0,0.75)).max())
res["step_norm"] = float(np.linalg.norm(ks.step(2,4.0,np.eye(M.basis.dim)[:,0].astype(complex),0.3)))
# ks.step vs independent dense expm product
import scipy.linalg as sl
psi = np.zeros(M.basis.dim, complex); psi[3]=1
v = psi.copy()
for gg in ks.groups(2,4.0): v = sl.expm(-1j*0.3*gg.toarray()) @ v
res["step_vs_dense_expm"] = float(np.linalg.norm(ks.step(2,4.0,psi,0.3)-v))
# 4. summarise failing cases on real cells
spec = importlib.util.spec_from_file_location("m1r", STUDY/"scripts/m1_references.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
cells = json.load(open(STUDY/"results/models/ks_references.json"))["cells"]
res["summ_real_committed"] = m.summarise(cells, [])["status"]
out = {}
def tweak(f):
    c = copy.deepcopy(cells); f(c); return m.summarise(c, [])
stk = [k for k,v in cells.items() if v["vs_stored"]]
out["perturb_W"] = tweak(lambda c: c[stk[0]]["vs_stored"].__setitem__("diff_W", 2e-6))["status"]
out["perturb_dt"] = tweak(lambda c: c[stk[1]]["vs_stored"].__setitem__("diff_dt", 2e-8))["status"]
out["perturb_dim"] = tweak(lambda c: c[stk[2]]["vs_stored"].__setitem__("dim_equal", False))["status"]
out["perturb_E"] = tweak(lambda c: c[stk[3]]["vs_stored"].__setitem__("max_diff_energies", 2e-10))["status"]
out["perturb_mass"] = tweak(lambda c: c[stk[3]]["vs_stored"].__setitem__("diff_m", 1e-6))["status"]
out["prov_error"] = m.summarise(cells, ["git rev-parse: exit 128"])["status"]
out["drop_cell"] = m.summarise({k:v for k,v in cells.items() if k!=stk[0]}, [])["status"]
out["no_stored"] = m.summarise({k:{"vs_stored":None} for k in cells}, [])["status"]
res["summ_perturb"] = out
res["summ_real_thresholds"] = {k: m.summarise(cells, [])[k] for k in ("max_abs_diff_energies","max_abs_diff_W","max_abs_diff_dt","max_abs_diff_m","n_cells_with_stored_value","all_dims_equal")}
# strict length
from fenc.util import strict_abs_diffs
try: strict_abs_diffs([1,2,3],[1,2]); res["strict"]="NO ERROR"
except ValueError: res["strict"]="ValueError"
json.dump(res, open(STUDY/"scratch/tester/s15_check.json","w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
