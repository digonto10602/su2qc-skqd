import sys,time; sys.path.insert(0,".")
from fast2 import search2
from f2mrg import Wk, pre, wires
from f2var import MP, QJ
for kinds in [("ccx","rccx","ccx","rccx"),("rccx","rccx","rccx","rccx")]:
    t=time.time(); r=search2(pre,Wk(kinds,(0,0,0,0)),9,MP,QJ,wires); print(kinds,r,round(time.time()-t,1),flush=True)
