import sys, time, json
WT=sys.argv[1]; sys.path.insert(0, WT+"/src")
import numpy as np, scipy.linalg as sla
import fenc
from fenc import ks, skqd_run as sr
M=ks.model(4); H=sr._H(4,4.0,0.75); sec=np.nonzero(M.basis.twoB==0)[0]; rng=np.random.default_rng(20261116)
out=[]
for n in (1000,2000,3000,4000):
    idx=np.sort(rng.choice(sec,size=n,replace=False)); hs=H[idx][:,idx]; hs=((hs+hs.conj().T)/2).tocsr()
    a=hs.real.toarray() if not np.any(hs.data.imag) else hs.toarray()
    t0=time.perf_counter(); w,v=np.linalg.eigh(a); t_full=time.perf_counter()-t0
    t0=time.perf_counter(); w2,v2=sla.eigh(a,subset_by_index=[0,1],driver="evr",check_finite=False); t_evr=time.perf_counter()-t0
    out.append(dict(n=n,t_numpy_eigh_full=t_full,t_scipy_evr_two_lowest=t_evr,ratio=t_full/t_evr,dE=float(abs(w[0]-w2[0])),dtype=str(a.dtype)))
    print(out[-1],flush=True)
json.dump(out,open(sys.argv[2],"w"),indent=1)
