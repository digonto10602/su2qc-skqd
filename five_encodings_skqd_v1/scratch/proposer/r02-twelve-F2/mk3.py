from fast8 import *
W=[("x",X1),("x",Y0),("rccx",Y0,X1,X0),("x",X1),("x",Y0),("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("rccx",M,Y1,MP),("cx",MP,M),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
data,msg=prep(W)
r=solve8(W,data)
full=emit8(W,r[2],r[1])
names={0:"X0",1:"X1",2:"Y0",3:"Y1",4:"MP",5:"M",6:"QJ",8:"A2"}
def fmt(g):
    if g[0] in ("cs","csdg"):
        return f"*_cs({names[g[1]]}, {names[g[2]]})" if g[0]=="cs" else f"*_inv(_cs({names[g[1]]}, {names[g[2]]}))"
    return "("+", ".join([repr(g[0])]+[names[a] for a in g[1:]])+")"
print("[" + ", ".join(fmt(g) for g in full) + "]")
from frame import analyse
print(cxcount(full), analyse(full)[:3])
