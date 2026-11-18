from frame import *
W=[("cx",A1,X0),
   ("cx",M,MP),("x",X1),("ccx",X1,MP,M),("x",X1),
   ("cx",M,X0),("ccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
from model import T as TT, other
def loc(x): return f"w{x&1} mp{(x>>MP)&1} m{(x>>M)&1} q{(x>>QJ)&1} tau{(x>>1)&1}{(x>>2)&1}{(x>>3)&1} A{(x>>7)&1}{(x>>8)&1}"
for i in other:
    x,_=run(PRE+W,int(S[i]))
    inreg = ((x>>M)&1)==0 and (((x>>QJ)&1)==1 or ((x>>MP)&1)==0)
    print(loc(x), "IN REGION" if inreg else "")
