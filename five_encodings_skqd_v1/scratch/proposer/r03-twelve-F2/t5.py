import numpy as np
from sim import run
from analyze import new, st, h
from mtest import *
def b(x,n): return ''.join(str(x>>i&1) for i in range(n))
ops=tauf+[('x',QJ),('ch',QJ,X0),('x',QJ),('ch',QJ,MP),('ch',QJ,M)]
V=run(ops,7,[int(s) for s in st])
G=V@h@V.conj().T   # generator in new frame (128x128)
# find pairs: rows with nonzero couplings
for r in range(128):
    for c in range(r+1,128):
        if abs(G[r,c])>1e-9: print(b(r,7),b(c,7),np.round(G[r,c],3))
