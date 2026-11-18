import sys,itertools,time; sys.path.insert(0,".")
from fast import search
from f2mrg import Wk, pre, wires
from f2var import MP, QJ
for kinds in [("mrg","rccx","mrg","rccx"),("mrg","rccx","ccx","rccx"),("ccx","rccx","mrg","rccx")]:
  for s0,s2 in itertools.product((0,1),repeat=2):
    sw=(s0,0,s2,0); t=time.time()
    r=search(pre,Wk(kinds,sw),9,MP,QJ,wires,max_extra=1)
    if isinstance(r,str): print(kinds,sw,r,flush=True); continue
    tag=r[0]; hit = tag=="free" or bool(r[1])
    print(kinds,sw,tag,"HIT" if hit else "-", (r[1][:2] if tag=="one" and r[1] else ""), round(time.time()-t,1),flush=True)
