import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
ctx=load('2x2-hop1'); P=Prob(ctx)
L,a,b,vx,vy=1,0,2,3,4
base=[('cx',a,L),('cx',a,b),('cx',vx,vy),('ch',vy,vx)]
for tail in ([], [('x',b),('ccx',L,b,vy),('x',b)], [('x',b),('ccx',L,b,vx),('x',b)]):
    ops=base+tail
    out=P.pivot(ops)
    print(tail, None if out is None else (out[0], [(format(int(i),'04b'), round(float(v),3)) for i,v in zip(out[1],out[2])]))
    if out: print(P.cost(ops))
