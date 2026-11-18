import numpy as np
from sim import *
from look import chains, lab
def L2I(t): return sum(int(ch)<<i for i,ch in enumerate(t))
A_=L2I('0011000'); B_=L2I('1100000'); N0=L2I('0000000'); N4=L2I('1111000')
idx={int(s):i for i,s in enumerate(S)}
def pairs(W,n=7,piv=6):
    V=run(W,n); K=V@H@V.conj().T
    out=[]
    for c,nb,sg in chains():
        vc=V[:,idx[c]]
        if c in (A_,B_):
            vc=(V[:,idx[A_]]+V[:,idx[B_]])/np.sqrt(2)
        nzc=np.nonzero(abs(vc)>1e-9)[0]
        u=K@vc; nzu=np.nonzero(abs(u)>1e-9)[0]
        out.append((lab(c,7),[ (lab(k,n),vc[k]) for k in nzc],[(lab(k,n),u[k]) for k in nzu]))
    return out
def inert_j0(W,n=7):
    V=run(W,n)
    res=[]
    for s in (N0,N4):
        v=V[:,idx[s]]; res.append([lab(k,n) for k in np.nonzero(abs(v)>1e-9)[0]])
    v=(V[:,idx[A_]]-V[:,idx[B_]])/np.sqrt(2); res.append([lab(k,n) for k in np.nonzero(abs(v)>1e-9)[0]])
    return res
if __name__=='__main__':
    from design1 import W
    for p in pairs(W): print(p)
    print(inert_j0(W))
