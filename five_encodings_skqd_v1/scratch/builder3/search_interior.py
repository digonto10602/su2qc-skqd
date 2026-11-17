import sys, time, itertools
sys.path.insert(0,'scratch/builder3')
from search_site import *
rows=interior_table(); print(len(rows))
start=tuple(to_int(r[0]) for r in rows)
# assignment of (f1,f2,f3,v) to wires; wires: 0=l12 1=l2v 2=lv1 3=n_l 4=n_i 5=n_o
cands=[(2,1,3,5),(2,1,3,4),(2,1,5,3),(2,1,0,3),(2,1,3,0)]
w=float(sys.argv[1]) if len(sys.argv)>1 else 2.0
for perm in cands:
    tgt=tuple(sum(r[1][k]<<perm[k] for k in range(4)) for r in rows)
    t=time.time()
    out=search(start,tgt,6,weight=w,maxexp=400000)
    print(perm,out if out is None else (out[0],len(out[1])), round(time.time()-t,1),flush=True)
    if out: print(out[1],flush=True)
