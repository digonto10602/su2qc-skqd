from frame2 import *
import itertools
W=[("cx",A1,X0),
   ("cx",M,MP),("x",X1),("ccx",X1,MP,M),("x",X1),
   ("cx",M,X0),("ccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1),
   ("x",Y0),("ccx",QJ,Y0,M),("x",Y0)]
tof=[i for i,g in enumerate(W) if g[0]=="ccx"]
for combo in itertools.product(range(3),repeat=len(tof)):
    W2=list(W)
    for i,c in zip(tof,combo):
        _,a,b,t=W[i]
        W2[i]=[("ccx",a,b,t),("rccx",a,b,t),("rccx",b,a,t)][c]
    r=analyse2(W2)
    print(combo, cxcount(W2), r)
