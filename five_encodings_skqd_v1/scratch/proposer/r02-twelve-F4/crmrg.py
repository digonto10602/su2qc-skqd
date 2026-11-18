import sys,itertools,time; sys.path.insert(0,".")
from fast import search
from f2mrg import Wk, pre, wires
from f2var import MP, QJ
lo,hi=int(sys.argv[1]),int(sys.argv[2])
allc=list(itertools.product(itertools.product(["mrg","rccx"],repeat=4),itertools.product((0,1),repeat=4)))
for kinds,sw in allc[lo:hi]:
    t=time.time()
    r=search(pre,Wk(kinds,sw),9,MP,QJ,wires,max_extra=1)
    if isinstance(r,str): print(kinds,sw,r,flush=True); continue
    tag=r[0]
    hit = tag=="free" or bool(r[1])
    print(kinds,sw,tag,"HIT" if hit else "-", (r[1][:1] if tag=="one" and r[1] else ""), round(time.time()-t,1),flush=True)
