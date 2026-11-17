import sys, json, struct; sys.path.insert(0,"../../../src")
import numpy as np, scipy.sparse.linalg as spl
import fenc; from fenc import ks
M=ks.model(4); idx=M.basis.sector(2); h=M.H(2.0,0.375)[idx][:,idx]
f=lambda x: struct.unpack(">d",bytes.fromhex(x))[0]; E0=f(json.load(open("run1.json"))["4|2.0|2"]["E0"])
w,v=spl.eigsh(h,k=1,which="SA",tol=1e-14,v0=np.random.default_rng(5).standard_normal(h.shape[0]))
v=v[:,0]; rq=np.vdot(v,h@v).real; res=np.linalg.norm(h@v-rq*v)
print("RQ",rq,"resid",res,"fenc E0",E0,"RQ-E0 (rel)",abs(rq-E0)/abs(E0))
# Rayleigh quotient is exact to O(resid^2); dense value:
d=-4.624266295401842
print("dense-RQ rel",abs(d-rq)/abs(rq), "fenc-RQ rel", abs(E0-rq)/abs(rq))
