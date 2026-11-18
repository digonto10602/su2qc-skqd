from frame import *
from model import other
W=[("x",X1),("x",Y0),("rccx",Y0,X1,X0),("x",X1),("x",Y0),("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("rccx",M,Y1,MP),("cx",MP,M),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
for i in other:
    x,_=run(PRE+W,int(S[i]))
    inreg = ((x>>M)&1)==0 and (((x>>QJ)&1)==1 or ((x>>MP)&1)==0)
    print(''.join(str((x>>w)&1) for w in range(7)), "y0=",(x>>Y0)&1, "IN" if inreg else "")
