import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from pipe import *
tauf=[('cx',M,X0),('cx',M,X1),('cx',MP,Y0),('cx',MP,Y1),('cx',QJ,X0),('cx',QJ,Y0),('cx',X0,X1),('cx',X0,Y0),('cx',X0,Y1)]
W=X0
G1=[('cx',M,MP),('x',X1),('ccx',X1,MP,M),('x',X1)]
J=[('cx',M,W),('ccx',QJ,W,M),('cx',M,W)]
# F_E = not(t1^t2^t3): compute into Y1: cx X1->Y1, cx Y0->Y1, x Y1
FE=[('cx',X1,Y1),('cx',Y0,Y1),('x',Y1)]
G3=FE+[('cswap',Y1,M,MP)]+FE[::-1]
ops=tauf+G1+J+G3
show(ops)
print('isolated / all states by tau:')
from collections import defaultdict
d=defaultdict(list)
for i in range(n):
    f=apply(ops,int(S[i])); tau=''.join(str(bit(f,w)) for w in (X1,Y0,Y1))
    role='C' if any(i==c for c,_ in weak) else ('L' if any(i in ls for _,ls in weak) else ('S' if len(adj[i])>0 else 'iso'))
    d[tau].append((role,''.join(str(bit(f,w)) for w in (X0,M,MP,QJ))))
for t in sorted(d): print(t, sorted(d[t]))
