from fast import *
from k3 import solve_k
import frame
core=[("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("rccx",M,Y1,MP),("cx",MP,M),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
for off in [[("x",X1),("x",Y0),("rccx",X1,Y0,X0),("x",X1),("x",Y0)],
            [("x",X1),("x",Y0),("rccx",Y0,X1,X0),("x",X1),("x",Y0)],
            [("x",X1),("x",Y0),("ccx",X1,Y0,X0),("x",X1),("x",Y0)]]:
    W=off+core
    data,msg=prep(W)
    if data is None: print(msg); continue
    r=solve_k(W,data,maxcost=6)
    print(off[2],cxcount(W),r,None if r is None else cxcount(W)+r[0])
