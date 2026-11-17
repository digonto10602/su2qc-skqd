import sys, json, struct, time, resource
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import numpy as np, scipy.sparse.linalg as spl, scipy.linalg as sla
import fenc
from fenc import ks
run1 = json.load(open("run1.json"))
f = lambda h: struct.unpack(">d", bytes.fromhex(h))[0]
res = {}
for Lx in (2,3,4):
    M = ks.model(Lx)
    for g2 in (4.0,2.0):
        m = ks.POINTS[g2]
        for twoB in (0,2):
            key=f"{Lx}|{g2}|{twoB}"
            idx = M.basis.sector(twoB)
            h = M.H(g2, m)[idx][:, idx]
            dim=len(idx)
            got = {k: f(run1[key][k]) for k in ("E0","emax","dt")}
            row={"dim":dim}
            # package route
            pk = M.reference(g2, twoB, m=m) if Lx<4 else None
            if pk is not None:
                row["pkg_exact_equal"] = bool(pk.E0==got["E0"] and pk.emax==got["emax"] and pk.dt==got["dt"])
            # independent ARPACK, v0 seeded differently, tol 1e-14
            v0 = np.random.default_rng(987654321).standard_normal(dim)
            if Lx==4:
                E0 = spl.eigsh(h,k=6,which="SA",tol=1e-14,v0=v0,return_eigenvectors=False).min()
                Em = spl.eigsh(h,k=1,which="LA",tol=1e-14,v0=v0,return_eigenvectors=False)[0]
                row["arpack_indep"]=True
                # dense check of extremes
                t=time.time()
                H = h.toarray()
                lo = sla.eigh(H, eigvals_only=True, subset_by_index=[0,0], driver="evr")[0]
                hi = sla.eigh(H, eigvals_only=True, subset_by_index=[dim-1,dim-1], driver="evr")[0]
                row["dense_t"]=time.time()-t; row["dense_dtype"]=str(H.dtype)
                del H
                row["dense_E0"]=float(lo); row["dense_emax"]=float(hi)
                row["rel_E0_dense"]=abs(got["E0"]-lo)/abs(lo); row["rel_emax_dense"]=abs(got["emax"]-hi)/abs(hi)
                dt_d = np.pi/(hi-lo)
                row["rel_dt_dense"]=abs(got["dt"]-dt_d)/dt_d
            else:
                H = h.toarray(); w=np.linalg.eigvalsh(H); lo,hi=w[0],w[-1]
                row["rel_E0_dense"]=abs(got["E0"]-lo)/abs(lo); row["rel_emax_dense"]=abs(got["emax"]-hi)/abs(hi)
                row["rel_dt_dense"]=abs(got["dt"]-np.pi/(hi-lo))/(np.pi/(hi-lo))
                E0=lo;Em=hi
            row["rel_E0_arpack"]=abs(got["E0"]-E0)/abs(E0); row["rel_emax_arpack"]=abs(got["emax"]-Em)/abs(Em)
            dta=np.pi/(Em-E0); row["rel_dt_arpack"]=abs(got["dt"]-dta)/dta
            res[key]=row
            print(key,row,flush=True)
print("maxrss GiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20)
json.dump(res,open("n3_indep.json","w"),indent=1)
