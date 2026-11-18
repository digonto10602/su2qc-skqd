from parentP import *
cost={'ccx':6,'rccx':3,'r4':4}
res=[]
for kinds in itertools.product(['ccx','rccx','r4'],repeat=5):
  for sw in itertools.product([0,1],repeat=5):
    ops=P_ops(kinds)
    ti=[i for i,o in enumerate(ops) if o[0]=='tof']
    if any(sw[j] and kinds[j]=='ccx' for j in range(5)): continue
    for j,i in enumerate(ti):
        if sw[j]: ops[i]=swapc(ops[i])
    A,r,names=system(ops)
    k=solve_mod8(A,r)
    if k is not None:
        res.append((sum(cost[x] for x in kinds),kinds,sw))
res.sort()
print(len(res)); 
for x in res[:15]: print(x)
