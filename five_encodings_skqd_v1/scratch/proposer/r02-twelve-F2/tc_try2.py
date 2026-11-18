from fast import *
import itertools
base=[("cx",A1,X0),
   ("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
TOF=[3,6,11,16]
res=[]
for vs in itertools.product(range(3),repeat=4):
    W=list(base)
    for i,v in zip(TOF,vs):
        _,a,b,t=base[i]
        if base[i][0]=="rccx" and i==3: a,b=X1,MP
        W[i]=[("ccx",a,b,t),("rccx",a,b,t),("rccx",b,a,t)][v]
    data,msg=prep(W)
    if data is None: print(vs,msg); continue
    best=fast_solve(W,data,maxk=2)
    tot=None if best is None else cxcount(W)+best[0]
    print(vs,cxcount(W),best,tot,flush=True)
