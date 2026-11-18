import numpy as np
from sim import run, load
from analyze import new, st, h
def b(x,n): return ''.join(str(x>>i&1) for i in range(n))
def show(ops,n,taus=(2,),vecs=True):
    stl=[int(s) for s in st]
    V=run(ops,n,stl)
    for i in range(80):
        if (new[i]>>1)&7 in taus:
            nz=np.nonzero(abs(V[:,i])>1e-9)[0]
            print(b(new[i],7),'->',' + '.join('%s*%s'%(np.round(V[k,i],3),b(k,n)) for k in nz))
    return V
