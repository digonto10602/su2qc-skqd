import sys, pickle
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from eng import *
from eng import _consistent
fixed,rest=pickle.load(open(sys.argv[1],'rb'))
print(rest)
nr=len(rest); V=list(range(nr))
for i in list(V):
    trial=[x for x in V if x!=i]
    if _consistent(fixed,trial) is not None: V=trial
print("needed vars", [rest[i] for i in V])
proj=_consistent(fixed,V)
for k in sorted(proj): print(k, round(proj[k],4))
c,terms=walsh_improve(fixed,rest,1)
print(sorted([(bin(m),round(v,4)) for m,v in terms]))
