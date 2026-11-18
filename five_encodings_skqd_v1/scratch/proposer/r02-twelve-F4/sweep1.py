import sys,time,itertools; sys.path.insert(0,".")
from fast2 import search2
from f2mrg import Wk, pre, wires
from f2var import MP, QJ
C={"ccx":6,"rccx":3,"mrg":3}
res=[]
for kinds in itertools.product(["ccx","rccx","mrg"],repeat=4):
  if sum(C[k] for k in kinds)>=18: continue
  for sw in itertools.product((0,1),repeat=4):
    r=search2(pre,Wk(kinds,sw),9,MP,QJ,wires)
    if isinstance(r,tuple):
        cost=sum(C[k] for k in kinds)+(r[1][0] if r[0]=="found" else 0)
        print(cost,kinds,sw,r,flush=True)
print("done")
