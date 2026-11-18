import numpy as np
from sim import run
from analyze import new, st, h
from mtest import *
F2,G=7,8
def b(x,n): return ''.join(str(x>>i&1) for i in range(n))
FLAGS=[('rccx',X1,Y1,F2),('x',F2),('rccx',QJ,F2,G),('x',F2)]
HST=[('cx',F2,QJ),('x',QJ),('ch',QJ,X0),('x',QJ),('cx',F2,QJ),('ch',G,MP),('ch',G,M)]
def config(ops,n):
    """returns list of (pos, label) for 80 basis images (must be basis), pairs list, coupling"""
    V=run(ops,n,[int(s) for s in st])
    Gm=V@h@V.conj().T
    occ=np.nonzero(np.linalg.norm(V,axis=1)>1e-9)[0]
    assert len(occ)==80, len(occ)
    pairs=[]
    for r in occ:
        for c in occ:
            if c>r and abs(Gm[r,c])>1e-9: pairs.append((int(r),int(c),Gm[r,c]))
    return [int(o) for o in occ], pairs
if __name__=='__main__':
    ops=tauf+FLAGS+HST+[('x',F2),('rccx',QJ,F2,G),('x',F2)]
    occ,pairs=config(ops,9)
    for p in pairs: print(b(p[0],9),b(p[1],9),np.round(p[2],3))
