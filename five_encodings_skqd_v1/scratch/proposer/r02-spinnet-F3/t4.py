import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
from walsh import walsh_best
import time
ctx=load('2x2-hop1'); P=Prob(ctx)
L,a,b,vx,vy=1,0,2,3,4
ops=[('cx',a,L),('cx',a,b),('cx',vx,vy),('ch',vy,vx),('x',L),('x',b),('mg',L,b,vy),('x',L),('x',b)]
rest,idx,g=P.pivot(ops)
t=time.time(); r=walsh_best(idx,g,len(rest)); print(r[0], len(r[2]), time.time()-t)
