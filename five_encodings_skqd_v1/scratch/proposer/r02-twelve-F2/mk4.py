import pickle,sys
from fast8 import *
W,r=pickle.load(open(sys.argv[1],"rb"))
print("W:",W)
data,msg=prep(W)
r=solve8(W,data)
print("fix",r[0],r[1])
full=emit8(W,r[2],r[1])
names={0:"X0",1:"X1",2:"Y0",3:"Y1",4:"MP",5:"M",6:"QJ",8:"A2"}
def fmt(g):
    if g[0] in ("cs","csdg"):
        return f"*_cs({names[g[1]]}, {names[g[2]]})" if g[0]=="cs" else f"*_csdg({names[g[1]]}, {names[g[2]]})"
    return "("+", ".join([repr(g[0])]+[names[a] for a in g[1:]])+")"
print("[" + ", ".join(fmt(g) for g in full) + "]")
from frame import analyse
print(cxcount(full), analyse(full)[:3])
