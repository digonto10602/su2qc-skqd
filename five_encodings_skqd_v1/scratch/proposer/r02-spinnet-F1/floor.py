import sys, itertools
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from eng import *
# vars order: M,b,vx,vy -> tuple
best=[]
us=[(0,0),(0,1),(1,0),(1,1)]
for u0 in us:
  for u1 in us:
    for perm in itertools.permutations(us):
      free=perm[3]; act=perm[:3]
      pat=(0.5,0.5,-0.5)
      for sg in (1,-1):
        fixed={}
        for b in (0,1):
            cb=-1.0 if b==0 else -0.5
            ub=u0 if b==0 else u1
            for u in us: fixed[(0,b)+u]= cb if u==ub else 0.0
            for u,v in zip(act,pat): fixed[(1,b)+u]= sg*v*(1 if b==0 else -1)
        c,terms=walsh_solve(fixed,[0,1,2,3],effort=2)
        best.append((c,len(terms),u0,u1,perm,sg))
best.sort()
print(best[:5])
