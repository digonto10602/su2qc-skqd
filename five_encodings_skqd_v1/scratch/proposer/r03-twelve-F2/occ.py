from strongvec import *; from mtest import *
import collections
def occupancy(ops,n,wires,cond=None):
    V=run(ops,n,[int(s) for s in st])
    Cp,L=strong_vecs()
    P=np.stack([Cp,L],1)
    # orthonormal complement within the 80-dim space
    Q,_=np.linalg.qr(np.concatenate([P,np.eye(80)],1))
    J=Q[:,2:80]
    VP=V@P; VJ=V@J
    occ=collections.defaultdict(lambda:[0,0])
    for r in range(2**n):
        if cond and not cond(r): continue
        key=tuple((r>>q)&1 for q in wires)
        occ[key][0]+=np.linalg.norm(VP[r])**2
        occ[key][1]+=np.linalg.norm(VJ[r])**2
    for k in sorted(occ):
        p,j=occ[k]
        if p>1e-9 or j>1e-9: print(k,'P=%.2f J=%.2f'%(p,j))
