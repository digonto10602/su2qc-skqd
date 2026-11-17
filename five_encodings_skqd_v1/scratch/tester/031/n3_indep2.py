import sys, json, struct, time, resource
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import numpy as np, scipy.sparse.linalg as spl, scipy.linalg as sla
import fenc
from fenc import ks
run1 = json.load(open("run1.json"))
f = lambda h: struct.unpack(">d", bytes.fromhex(h))[0]
res = {}
def rep(key,row): res[key]=row; print(key,row,flush=True); json.dump(res,open("n3_indep.json","w"),indent=1)
M = ks.model(4)
cells=[(g2,twoB) for g2 in (4.0,2.0) for twoB in (0,2)]
hs={}
for g2,twoB in cells:                                   # stage 1: independent ARPACK (different v0, tol 1e-14), 1 thread
    m=ks.POINTS[g2]; key=f"4|{g2}|{twoB}"; idx=M.basis.sector(twoB); h=M.H(g2,m)[idx][:,idx]; dim=len(idx)
    got={k:f(run1[key][k]) for k in ("E0","emax","dt")}
    v0=np.random.default_rng(987654321).standard_normal(dim)
    E0=spl.eigsh(h,k=6,which="SA",tol=1e-14,v0=v0,return_eigenvectors=False).min()
    Em=spl.eigsh(h,k=1,which="LA",tol=1e-14,v0=v0,return_eigenvectors=False)[0]
    dta=np.pi/(Em-E0)
    rep(key,{"dim":dim,"arpack_E0":float(E0),"arpack_emax":float(Em),"rel_E0_arpack":abs(got["E0"]-E0)/abs(E0),"rel_emax_arpack":abs(got["emax"]-Em)/abs(Em),"rel_dt_arpack":abs(got["dt"]-dta)/dta})
for g2,twoB in sorted(cells,key=lambda c:c[1],reverse=True):  # stage 2: dense eigvalsh, B=2 first
    m=ks.POINTS[g2]; key=f"4|{g2}|{twoB}"; idx=M.basis.sector(twoB); h=M.H(g2,m)[idx][:,idx]
    got={k:f(run1[key][k]) for k in ("E0","emax","dt")}
    t=time.time(); w=sla.eigvalsh(h.toarray(),driver="evr" if False else None,check_finite=False,overwrite_a=True); tt=time.time()-t
    lo,hi=w[0],w[-1]
    res[key].update({"dense_E0":float(lo),"dense_emax":float(hi),"rel_E0_dense":abs(got["E0"]-lo)/abs(lo),"rel_emax_dense":abs(got["emax"]-hi)/abs(hi),
        "rel_dt_dense":abs(got["dt"]-np.pi/(hi-lo))/(np.pi/(hi-lo)),"dense_s":tt,"dense_E_low6":[float(x) for x in w[:6]]})
    print(key,"dense",res[key],flush=True); json.dump(res,open("n3_indep.json","w"),indent=1)
print("maxrss GiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20)
