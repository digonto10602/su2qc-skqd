import sys,time
from common import *
from harness import load
m=load(sys.argv[1])
tot=0
for c in TASK.cases('full'):
    if len(sys.argv)>2 and c.key not in sys.argv[2:]: continue
    ctx=c.context(0.37); t0=time.time(); best=m.plan(ctx); dt=time.time()-t0
    sc,pre,fops,terms,imag,nanc=best; tot+=sc[0]
    print(f"{c.key:10s} total {sc[0]:3d} pre {m.cx_cost(pre)} frame {m.cx_cost(fops):3d} R {m.pp_cx(terms):3d} terms {len(terms):2d} anc {nanc} t={dt:.1f}s")
print('TOTAL',tot)
