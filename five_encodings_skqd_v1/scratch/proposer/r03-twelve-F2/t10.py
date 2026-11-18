import numpy as np, itertools
from sim import run
from analyze import new, st, h
from mtest import *
def b(x,n): return ''.join(str(x>>i&1) for i in range(n))
A2,F2,FQ=7,8,9; n=10
sfrH=[("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ)]
fl=flagsA2(A2)+[('rccx',X1,Y1,F2),('rccx',F2,QJ,FQ)]
for v in range(4):
    fix=([('z',X0)] if v&1 else [])+[('ch',FQ,X0),('cx',MP,M)]+([('z',MP)] if v&2 else [])+[('ch',FQ,MP)]
    ops=tauf+fl+sfrH+fix
    V=run(ops,n,[int(s) for s in st])
    G=V@h@V.conj().T
    occ=np.nonzero(np.linalg.norm(V,axis=1)>1e-9)[0]
    print('variant',v,'occupied',len(occ))
    for r in occ:
        for c in occ:
            if c>r and abs(G[r,c])>1e-9: print('  ',b(r,n),b(c,n),np.round(G[r,c],3))
