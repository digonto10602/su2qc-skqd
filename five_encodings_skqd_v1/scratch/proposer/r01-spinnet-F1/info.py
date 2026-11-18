import sys,time
from common import *
from harness import load
m=load(sys.argv[1])
for c in TASK.cases('full'):
    if len(sys.argv)>2 and c.key not in sys.argv[2:]: continue
    ctx=c.context(0.37); t0=time.time(); best=m.plan(ctx); dt=time.time()-t0
    sc,fops,terms,imag=best
    it=m.intertwiner_ops(ctx)
    print(f"{c.key:10s} total {sc[0]:3d} frame {m.cx_cost(fops):3d} (intw {m.cx_cost(it)}) R {m.pp_cx(terms):3d} terms {len(terms):2d} t={dt:.1f}s", sorted([tuple(sorted(S)) for S,cc in terms],key=len)[:30])
