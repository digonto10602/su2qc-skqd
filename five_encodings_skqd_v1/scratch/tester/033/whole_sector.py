import sys, json, time
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from fenc import skqd_run as R, ks
out=[]
for g2 in (4.0,2.0):
  for tb in (0,2):
    M=ks.model(4); sec=np.asarray(M.basis.sector(tb)); m=ks._mass(g2,None); ref=ks.reference(4,g2,tb)
    t=time.time(); s=R.solve(4,g2,tb,sec); ts=time.time()-t
    # raw Ritz via the private routine
    hs=R._H(4,g2,m)[sec][:,sec]; hs=((hs.real if not np.any(hs.data.imag) else hs)); hs=((hs+hs.conj().T)/2).tocsr()
    t=time.time(); w,v,deg=R._lowest_two_sparse(hs); tr=time.time()-t
    # independent: shift-invert, different v0, k=4
    t=time.time()
    lu=spl.splu((hs-sp.identity(hs.shape[0])*(ref["E0"]-1.0)).tocsc())
    op=spl.LinearOperator(hs.shape,matvec=lu.solve,dtype=hs.dtype)
    mu,vv=spl.eigsh(op,k=4,which="LM",tol=1e-14,v0=np.random.default_rng(5).standard_normal(hs.shape[0]))
    ws=np.sort(1/mu+ref["E0"]-1.0); tsi=time.time()-t
    # residual of Ritz pair 0,1 of eigsh (true)
    r=dict(g2=g2,twoB=tb,dim=len(sec),route=s["route"],t_solve=ts,t_ritz=tr,ER_minus_E0=s["ER"]-s["E0"],rH=s["rH"],error=s["error"],size=s["size"],
           w0=w[0],w1=w[1],shiftinv=ws[:3].tolist(),dw0=abs(w[0]-ws[0]),dw1=abs(w[1]-ws[1]),ref_E1=ref["energies"][1],dE1_ref=abs(w[1]-ref["energies"][1]),
           ritzres=[float(np.linalg.norm(hs@v-w[0]*v))],gap=w[1]-w[0],degenerate=deg,E1_solve=s["E1"],
           kt_exactE1=s["kato_temple_exact_E1"],kt=s["kato_temple"],variational=s["variational_ok"],weinstein_ok=s["weinstein_contains_E0"],gap_assumption=s["gap_assumption_holds"],recall=s["recall"])
    print(json.dumps(r),flush=True); out.append(r)
json.dump(out,open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/033/whole_sector.json','w'),indent=1)
