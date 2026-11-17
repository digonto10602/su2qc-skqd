"""Independent re-derivation of run_cell at 2x3 (one cell per encoding) from ks.coarse_states + sample + circuit_rng."""
import sys, json, hashlib
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
from fenc import ks, skqd_run as R
from fenc.codecs import get_codec, Reject
from skqd.krylov import references
Lx=3; res=[]
# independent solve: dense eigh of the sector Hamiltonian restricted to B
def solve_ind(g2,tb,idx):
    M=ks.model(Lx); m={4.0:0.75,2.0:0.375}[g2]
    H=M.H(g2,m).toarray(); sec=np.asarray(M.basis.sector(tb)); ref=ks.reference(Lx,g2,tb)
    hb=H[np.ix_(idx,idx)]; w,v=np.linalg.eigh((hb+hb.conj().T)/2)
    psi=np.zeros(H.shape[0],complex); psi[idx]=v[:,0]; r=H@psi-w[0]*psi
    return w[0],float(np.linalg.norm(r)),ref['E0'],w[0]-ref['E0']
for (g2,tb,shots,seed) in [(4.0,0,300,20261116),(2.0,2,1000,20261118),(4.0,2,100,20261120)]:
  M=ks.model(Lx)
  # references and states
  refs,states=ks.coarse_states(Lx,g2,tb,None,4)
  refs2=[int(r) for r in references(M.basis,tb)]; assert refs==refs2
  for name in ("twelve","spinnet","lsh"):
    codec=get_codec(name,Lx); counts={}; c=0
    for i,r in enumerate(refs):
      for k in range(1,5):
        c=4*i+(k-1)
        rng=np.random.default_rng([seed,shots,c])
        for key,n in R.sample(name,Lx,states[(r,k)],shots,rng).items(): counts[key]=counts.get(key,0)+n
    idxs=set(refs); acc=0; rej=0
    for key,n in counts.items():
      try: d=codec.decode(int(key),tb)
      except Reject: rej+=n; continue
      acc+=n; idxs.update(int(x) for x in d.indices)
    idx=np.array(sorted(idxs),dtype=np.int64)
    ER,rH,E0,err=solve_ind(g2,tb,idx)
    rec=R.run_cell(name,Lx,g2,tb,shots,seed,keep=True)
    ok=dict(n_circuits=rec["n_circuits"]==4*len(refs), shots_total=rec["shots_total"]==shots*4*len(refs)==sum(counts.values()), accepted=rec["accepted"]==acc==rec["shots_total"],
            rejected0=sum(rec["rejected"].values())==0==rej, idx=np.array_equal(rec["indices"],idx), sha=rec["indices_sha256"]==hashlib.sha256(idx.astype('<i8').tobytes()).hexdigest(),
            strings=rec["strings"]==len(counts),
            ER=abs(rec["ER"]-ER), rH=abs(rec["rH"]-rH), err=abs(rec["error"]-err), variational=rec["variational_ok"], route=rec["route"])
    ok["rec_err"]=rec["error"]; ok["size"]=rec["size"]; ok["nrefs"]=len(refs)
    r=dict(name=name,g2=g2,twoB=tb,shots=shots,seed=seed,check={k:(bool(v) if isinstance(v,(bool,np.bool_)) else (float(v) if not isinstance(v,str) else v)) for k,v in ok.items()},sha=rec["indices_sha256"][:12])
    print(json.dumps(r),flush=True); res.append(r)
    rec.pop("indices"); json.dumps(rec)
json.dump(res,open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/033/indep_cell.json','w'),indent=1)
