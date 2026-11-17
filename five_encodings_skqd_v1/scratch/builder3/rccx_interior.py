import sys
sys.path.insert(0,'scratch/builder3')
from search_site import interior_table, to_int
from rccx_opt import *
path=[('cx',(0,2)),('cx',(0,1)),('cx',(4,5)),('ccx',(3,5,0)),('ccx',(4,5,3)),('ccx',(3,5,4)),('cx',(3,5)),('cx',(2,5)),('cx',(1,5)),('ccx',(1,2,0))]
rows=interior_table(); codes=[to_int(r[0]) for r in rows]
res0=run(path,codes)
tg=[sum(r[1][k]<<w for k,w in enumerate((2,1,3,4))) for r in rows]
print('classical ok',[a for a,_ in res0]==tg, cost(path))
best=None
for ch,gl in variants(path):
    res=run(gl,codes)
    for mx in (0,1):
        f=fixable(res,6,maxcz=mx) if (mx==0 or True) else None
        if f is not None:
            c=cost(gl)+len(f[0])
            if best is None or c<best[0]: best=(c,ch,gl,f); print(c,ch,f,flush=True)
            break
print(best)
