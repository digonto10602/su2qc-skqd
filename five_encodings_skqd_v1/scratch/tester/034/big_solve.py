import sys, json, time, numpy as np, scipy.linalg as sla, scipy.sparse.linalg as spl
sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
from fenc import skqd_run, ks
r=skqd_run.run_cell("twelve",4,2.0,0,30000,20261119,keep=True)
idx=r["indices"]; print("production record size",r["size"],"route",r["route"],"ER",r["ER"],"rH",r["rH"])
g=[x for x in json.load(open("out/skqd/twelve_2x4_g2.json"))["records"] if x["twoB"]==0 and x["shots"]==30000 and x["seed"]==20261119][0]
print("same as grid record:",r["indices_sha256"]==g["indices_sha256"], r["ER"]==g["ER"], r["rH"]==g["rH"])
H=ks.model(4).H(2.0,0.375); hb=H[idx][:,idx]; hb=((hb+hb.conj().T)/2).tocsr()
t=time.time(); wd,vd=sla.eigh(hb.toarray(),subset_by_index=[0,1]); td=time.time()-t
psi=np.zeros(H.shape[0],complex); psi[idx]=vd[:,0]; rHd=np.linalg.norm(H@psi-wd[0]*psi)
w,v=spl.eigsh(hb,k=2,which="SA",tol=1e-13,ncv=80,v0=np.random.default_rng(5).standard_normal(len(idx)))
print("independent dense eigh(evr): ER %.15f rH %.12f (%.0f s)"%(wd[0],rHd,td))
print("independent eigsh tol1e-13:  ER %.15f"%w.min())
print("diff ER dense-own vs production: %.2e ; rH rel diff %.2e"%(wd[0]-r["ER"],abs(rHd-r["rH"])/r["rH"]))
