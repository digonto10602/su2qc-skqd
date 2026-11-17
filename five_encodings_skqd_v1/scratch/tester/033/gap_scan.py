import sys, json, time
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
from fenc import skqd_run as R, ks
g2=float(sys.argv[1]); tb=int(sys.argv[2]); m=ks._mass(g2,None); H=R._H(4,g2,m)
out=[]
for shots in (3000,30000,100000):
  for name in ("spinnet","twelve"):
    for seed in (20261116,20261117):
      t=time.time(); o=R.run_cell(name,4,g2,tb,shots,seed,keep=True); tt=time.time()-t
      idx=o["indices"]; hs=H[idx][:,idx]
      hs=hs.real.tocsr() if not np.any(hs.data.imag) else hs; hs=((hs+hs.conj().T)/2).tocsr()
      if len(idx)>4000: w,v,deg=R._lowest_two_sparse(hs)
      else: w,v,deg=R._lowest_two(hs.toarray())
      ref=ks.reference(4,g2,tb)["energies"]
      r=dict(g2=g2,twoB=tb,name=name,shots=shots,seed=seed,size=int(len(idx)),route=o["route"],w0=float(w[0]),w1=float(w[1]),gap=float(w[1]-w[0]),relgap=float((w[1]-w[0])/abs(w[0])),exact_gap=ref[1]-ref[0],error=o["error"],rH=o["rH"],t=round(tt,1))
      if len(idx)>4000:   # cross-check the sparse pair with a dense two-lowest eigensolve of the same block (evr subset)
          import scipy.linalg as sla
          wd=sla.eigh(hs.toarray(),subset_by_index=[0,1],driver="evr",check_finite=False,eigvals_only=True)
          r["dense_w0"]=float(wd[0]); r["dense_w1"]=float(wd[1]); r["dw0"]=abs(wd[0]-w[0]); r["dw1"]=abs(wd[1]-w[1])
      print(json.dumps(r),flush=True); out.append(r)
json.dump(out,open(f'gap_scan_{g2}_{tb}.json','w'),indent=1)
