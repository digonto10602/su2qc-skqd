import time
from fast import *
from k3 import solve_k
W=[("x",X1),("x",Y0),("rccx",Y0,X1,X0),("x",X1),("x",Y0),("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("rccx",M,Y1,MP),("cx",MP,M),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
t=time.time(); data,msg=prep(W); print("prep",time.time()-t)
t=time.time(); r=solve_k(W,data,maxcost=4); print("solve",time.time()-t,r)
t=time.time(); r=fast_solve(W,data,maxk=2); print("fast2",time.time()-t,r)
