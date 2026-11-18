import numpy as np
from sim import run
from analyze import st
from absorb import gf2_solve
from mtest import tauf, X0,X1,Y0,Y1,MP,M,QJ
A1,A2,A3=7,8,9; n=10
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
sflag=[('rccx',A2,Y0,A3)]
chl=[("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ)]
tail=[("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
V=run(tauf+flags+sflag+chl,n,[int(s) for s in st])
rows=np.nonzero(np.linalg.norm(V,axis=1)>1e-9)[0]
print('support rows',len(rows))
# functions at times: before tail (t0), after tail (t1): bits of row index r (before tail) and of tail(r)
def tailmap(r):
    b=[(r>>w)&1 for w in range(n)]
    if b[M] and not b[MP]: b[QJ]^=1
    return sum(v<<w for w,v in enumerate(b))
R0=np.array([[ (r>>w)&1 for w in range(n)] for r in rows],np.uint8)
R1=np.array([[ (tailmap(r)>>w)&1 for w in range(n)] for r in rows],np.uint8)
F=np.concatenate([R0,R1,np.ones((len(rows),1),np.uint8)],1)
for c,name in ((X0,'X0'),(QJ,'QJ'),(A3,'A3')):
    tgt=R1[:,c]&R1[:,M]
    x=gf2_solve(F,tgt)
    print(name, 'solvable' if x is not None else 'NO', None if x is None else np.nonzero(x)[0])
print('--- residual tests')
for (c1,n1) in ((Y0,'Y0'),(A2,'A2')):
    for (c2,n2) in ((QJ,'QJ'),(X0,'X0')):
        tgt=R1[:,c1]&R1[:,c2]
        x=gf2_solve(F,tgt)
        print(n1,n2,'solvable' if x is not None else 'NO', None if x is None else np.nonzero(x)[0])
