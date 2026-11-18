import numpy as np
from sim import run
from analyze import new, st, h
from mtest import *
def b(x,n): return ''.join(str(x>>i&1) for i in range(n))
F2,G=7,8
ops=tauf+[('rccx',X1,Y1,F2),('x',F2),('rccx',QJ,F2,G),('x',F2),
          ('cx',F2,QJ),('x',QJ),('ch',QJ,X0),('x',QJ),('cx',F2,QJ),('ch',G,MP),('ch',G,M)]
n=9
V=run(ops,n,[int(s) for s in st])
G_=V@h@V.conj().T
print('rows x0 x1 y0 y1 mp m qj F2 G')
for r in range(2**n):
    for c in range(r+1,2**n):
        if abs(G_[r,c])>1e-9: print(b(r,n),b(c,n),np.round(G_[r,c],3))
