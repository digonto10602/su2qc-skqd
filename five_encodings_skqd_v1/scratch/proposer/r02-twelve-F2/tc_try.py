from frame4 import *
base=[("cx",A1,X0),
   ("cx",M,MP),("x",X1),("rccx",MP,X1,M),("x",X1),
   ("cx",M,X0),("rccx",QJ,X0,M),("cx",M,X0),
   ("cx",X1,Y1),("x",Y1),("cx",MP,M),("ccx",Y1,M,MP),("cx",MP,M),("x",Y1),("cx",X1,Y1),
   ("x",Y0),("rccx",QJ,Y0,M),("x",Y0)]
import itertools
for va in [("rccx",MP,X1,M),("ccx",X1,MP,M),("rccx",X1,MP,M)]:
  for vc in [("rccx",Y1,M,MP),("rccx",M,Y1,MP),("ccx",Y1,M,MP)]:
    W=list(base); W[3]=va; W[11]=vc
    data,msg=prep(W)
    if data is None: print(va,vc,msg); continue
    opts=term_opts(W,coefs=((2,1),))   # CZ anywhere
    best=solve(W,data,opts,maxk=2)
    print(va,vc,"CX(W)",cxcount(W),"best",None if best is None else (best[0],best[1]))
