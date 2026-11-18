import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
ctx=load('2x2-hop1'); P=Prob(ctx)
L,a,b,vx,vy=1,0,2,3,4
base=[('cx',a,L),('cx',a,b),('cx',vx,vy),('ch',vy,vx)]
ops=base+[('x',b),('ccx',L,b,vy),('x',b)]
rest,idx,g=P.pivot(ops)
print(walsh_min(idx,g,len(rest)))
