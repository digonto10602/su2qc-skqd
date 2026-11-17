import sys, json, time
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np, scipy.sparse.linalg as spl
from fenc import skqd_run as R, ks
out=[]
for g2 in (4.0,2.0):
  for tb in (0,2):
    sec=np.asarray(ks.model(4).basis.sector(tb)); m=ks._mass(g2,None)
    hs=R._H(4,g2,m)[sec][:,sec]; hs=hs.real.tocsr() if not np.any(hs.data.imag) else hs; hs=((hs+hs.conj().T)/2).tocsr()
    t=time.time(); s=R.solve(4,g2,tb,sec); ts=time.time()-t
    t=time.time(); w2=np.sort(spl.eigsh(hs,k=4,which="SA",tol=1e-14,ncv=120,v0=np.random.default_rng(99).standard_normal(len(sec)),return_eigenvectors=False)); t2=time.time()-t
    w,v,deg=R._lowest_two_sparse(hs)
    ref=ks.reference(4,g2,tb)["energies"]
    r=dict(g2=g2,twoB=tb,dim=len(sec),route=s["route"],t_solve_s=round(ts,3),ER_minus_E0=s["ER"]-s["E0"],rH=s["rH"],recall=s["recall"],variational=s["variational_ok"],weinstein_ok=s["weinstein_contains_E0"],
           w0=float(w[0]),w1=float(w[1]),independent_w0=float(w2[0]),independent_w1=float(w2[1]),dw0=float(abs(w[0]-w2[0])),dw1=float(abs(w[1]-w2[1])),ref_E1=ref[1],dE1_vs_ref=float(abs(w[1]-ref[1])),
           gap=float(w[1]-w[0]),degenerate=deg,ritz_residual=float(np.linalg.norm(hs@v-w[0]*v)),t_independent_s=round(t2,1))
    print(json.dumps(r),flush=True); out.append(r)
json.dump(out,open('whole_sector2.json','w'),indent=1)
