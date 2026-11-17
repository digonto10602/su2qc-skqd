import sys, json, time
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np, scipy.sparse as sp
from fenc import skqd_run as R, ks
M=ks.model(4); sec=np.asarray(M.basis.sector(2)); full=R._H(4,4.0,0.75)
om=np.abs(ks._reference(4,4.0,2,0.75).ground)**2
sub=np.sort(np.random.default_rng(3).choice(sec,2300,replace=False))
H=full[sub][:,sub].real.tocsr(); H=((H+H.T)/2).tocsr()
import scipy.linalg as sla
EL=np.linalg.eigvalsh(H.toarray())[:4]
w_ref=np.sort(np.linalg.eigvalsh(R._H(4,4.0,0.75)[sec[:0]][:,sec[:0]].toarray())) if False else None
n=H.shape[0]; E0=EL
print("base dim",n,"lowest",E0)
res=[]
for tag,delta in (("exact",0.0),("1e-12",1e-12),("1e-11",1e-11),("1e-10",1e-10),("5e-9",5e-9),("2e-8",2e-8),("1e-7",1e-7),("1e-6",1e-6),("1e-4",1e-4),("1e-3",1e-3)):
    D=sp.block_diag([H,H+delta*sp.identity(n)],format="csr")
    t=time.time(); w,v,deg=R._lowest_two_sparse(D); dt=time.time()-t
    res_=float(np.linalg.norm(D@v-w[0]*v))
    true=(E0[0],E0[0]+delta) # lowest two: E0 (copy1), min(E0+delta, E1) (copy2 or next level)
    tr=np.sort(np.concatenate([E0,E0+delta])); true=(tr[0],tr[1])
    r=dict(delta=delta,w0=float(w[0]),w1=float(w[1]),err0=float(abs(w[0]-true[0])),err1=float(abs(w[1]-true[1])),gap=float(w[1]-w[0]),degenerate_flag=bool(deg),
           expected_flag=bool((true[1]-true[0])<=1e-8*max(1,abs(true[0]))),resid_v=res_,t=dt)
    print(json.dumps(r),flush=True); res.append(r)
json.dump(res,open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/033/degen_stress.json','w'),indent=1)
