from frame import *
W=[("cx",A1,X0),
   ("cx",M,MP),("x",X1),("ccx",X1,MP,M),("x",X1),
   ("cx",M,X0),("ccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
print(cxcount(W), analyse(W))
