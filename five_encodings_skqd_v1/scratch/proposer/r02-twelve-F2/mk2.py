from fast import *
from k3 import solve_k
W=[("cx",A1,X0),
   ("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("rccx",M,Y1,MP),("cx",MP,M),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
data,msg=prep(W); print(msg)
r=solve_k(W,data,maxcost=5); print(r)
ph=full_solution(W,data,r[1]); print(ph)
full=emit(W,ph,r[1]); print(full)
from frame import analyse
print(cxcount(full), analyse(full)[:3])
