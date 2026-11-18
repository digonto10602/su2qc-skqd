import sys; sys.path.insert(0,'.')
import gsearch as g
import numpy as np
for k in [0,8,11,12,14,15,17,19,20]:
    vp,vm,Q,hb=g.block_vectors(k)
    span=np.abs(Q)**2@np.ones(8)+np.abs(vp)**2+np.abs(vm)**2
    occ=[f"{l&1}{(l>>1)&1}{(l>>2)&1}{(l>>3)&1}" for l in range(16) if span[l]>1e-9]
    print(k, g.WF[k-1] if k else None, len(occ), occ)
