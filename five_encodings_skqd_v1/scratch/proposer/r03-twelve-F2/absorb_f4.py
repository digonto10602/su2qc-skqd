import numpy as np
from absorb import collect, gf2_solve
from mtest import tauf, X0,X1,Y0,Y1,MP,M,QJ
A1,A2,A3=7,8,9
WFRAME = [('s', 0),('s', 5),('cz', 0, 2),('cz', 1, 6),('cx', 4, 0),('rccx', 0, 6, 5),('s', 5),('rccx', 1, 5, 0),('cx', 2, 0),('x', 0),('x', 6),('rccx', 6, 0, 4),('x', 0),('x', 6),('rccx', 6, 'A1', 0),('x', 3),('rccx', 3, 5, 4),('x', 3),('cx', 0, 4)]
WF=[tuple(A1 if x=='A1' else x for x in o) for o in WFRAME]
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
funcs,labels,out=collect(tauf+flags,WF,10)
F=np.array(funcs).T; F=np.concatenate([F,np.ones((80,1),np.uint8)],1)
qj=out[:,QJ]
for c,name in ((MP,'MP'),(M,'M'),(A2,'A2'),(X0,'X0'),(A1,'A1')):
    x=gf2_solve(F,out[:,c]&qj)
    print(name,'solvable' if x is not None else 'NO','' if x is None else [labels[i] if i<len(labels) else 'const' for i in np.nonzero(x)[0]])
