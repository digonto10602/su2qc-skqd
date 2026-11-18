from parentP import *
import sys
cost={'ccx':6,'rccx':3,'r4':4}
CENT
print('strong middles', [s for s in CENT if any(len(c)==6 and s in c for c in COMPS)])
res=[]
for kinds in itertools.product(['ccx','rccx','r4'],repeat=5):
  if sum(cost[x] for x in kinds)>18: continue
  for sw in itertools.product([0,1],repeat=5):
    if any(sw[j] and kinds[j]!='rccx' for j in range(5)): continue
    ops=P_ops(kinds)
    ti=[i for i,o in enumerate(ops) if o[0]=='tof']
    for j,i in enumerate(ti):
        if sw[j]: ops[i]=swapc(ops[i])
    A,r,names=system2(ops)
    k=solve_mod8(A,r)
    if k is not None:
        res.append((sum(cost[x] for x in kinds),kinds,sw))
res.sort()
print(len(res)); 
for x in res[:15]: print(x)
