from parentP import *
from z8 import smith_left, v2
import sys
cost={'ccx':6,'rccx':3,'rccxc':3,'r4':4,'r4p':4}
KS=['rccx','rccxc','r4','r4p','ccx']
def modvec(d): return np.array([8 if x%8==0 else 2**v2(x) for x in d])
VCCZ=('vph', lambda c: 4*(1-bit(c,1))*bit(c,3)*bit(c,4))
VCZ=('vph', lambda c: 4*bit(c,6)*bit(c,0))
mode=sys.argv[1]
tail={'both':[VCCZ,VCZ],'ccz':[VCCZ],'cz':[VCZ],'none':[]}[mode]
maxc=int(sys.argv[2])
res=[]
for kinds in itertools.product(KS,repeat=5):
  c0=sum(cost[x] for x in kinds)
  if c0>maxc: continue
  for sw in itertools.product([0,1],repeat=5):
    if any(sw[j] and kinds[j] not in ('rccx','rccxc') for j in range(5)): continue
    ops=P_ops(kinds)
    ti=[i for i,o in enumerate(ops) if o[0]=='tof']
    for j,i in enumerate(ti):
        if sw[j]: ops[i]=swapc(ops[i])
    A,r,names=system2(ops+tail)
    U,d=smith_left(A); mv=modvec(d)
    Ur=(U@r)%8
    if ((Ur%mv)==0).all(): res.append((c0,kinds,sw))
res.sort(key=lambda x:x[0])
print(mode,len(res))
for x in res[:10]: print(x)
