import sys,time
from common import *
from harness import load
m=load(sys.argv[1])
for c in TASK.cases('full'):
    if c.key.startswith('2x4') and c.key not in ('2x4-hop4',): continue
    ctx=c.context(0.37); best=m.plan(ctx)
    L,vx,vy,xo,yo=m.analyse(ctx)
    vecs=m.intertwiner_vecs(ctx)
    print(c.key, best[0], m.CHOICE[c.key], 'vx',vx,'vy',vy,'vecs',{v:(None if x is None else abs(x[1])>1e-12) for v,x in vecs.items()})
