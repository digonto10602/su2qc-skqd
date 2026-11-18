from parentP import *
from z8 import smith_left, v2
cost={'ccx':6,'rccx':3,'rccxc':3,'r4':4,'r4p':4}
KS=['rccx','rccxc','r4','r4p','ccx']
PAIRS=[]
for comp in COMPS:
    for s in comp[1:]: PAIRS.append((s,comp[0]))
PA=np.array([p[0] for p in PAIRS]); PB=np.array([p[1] for p in PAIRS])
def extras(ops):
    pos,_=trace(ops)
    names=[];cols=[];ecs=[]
    for p,codes in enumerate(pos):
        for a in range(7):
            for b in range(a+1,7):
                q=bit(codes,a)*bit(codes,b)
                names.append(('cz',p,a,b)); cols.append(4*q); ecs.append(1)
                names.append(('cs',p,a,b)); cols.append(2*q); ecs.append(2)
    C=np.array(cols).T
    return names,(C[PA]-C[PB])%8,np.array(ecs)
def modvec(d):
    return np.array([8 if x%8==0 else 2**v2(x) for x in d])
res=[]
import sys
maxc=int(sys.argv[1]) if len(sys.argv)>1 else 17
for kinds in itertools.product(KS,repeat=5):
  c0=sum(cost[x] for x in kinds)
  if c0>maxc: continue
  for sw in itertools.product([0,1],repeat=5):
    if any(sw[j] and kinds[j] not in ('rccx','rccxc') for j in range(5)): continue
    ops=P_ops(kinds)
    ti=[i for i,o in enumerate(ops) if o[0]=='tof']
    for j,i in enumerate(ti):
        if sw[j]: ops[i]=swapc(ops[i])
    A,r,names=system2(ops)
    U,d=smith_left(A); mv=modvec(d)
    Ur=(U@r)%8
    if ((Ur%mv)==0).all(): res.append((c0,kinds,sw,None)); continue
    if c0+1>maxc: continue
    en,E,ecs=extras(ops)
    UE=(U@E)%8
    for t in range(1,8):
        ok=(((Ur[:,None]-t*UE)%8)%mv[:,None]==0).all(axis=0)
        for idx in np.nonzero(ok)[0]:
            if c0+ecs[idx]<=maxc: res.append((c0+ecs[idx],kinds,sw,en[idx],t))
res.sort(key=lambda x:x[0])
print(len(res))
seen=set()
for x in res[:60]: print(x)
