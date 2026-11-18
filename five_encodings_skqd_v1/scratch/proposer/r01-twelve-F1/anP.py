import numpy as np, itertools
from common import *
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
P=[('cx', (6, 0), 1), ('cx', (0, 1), 1), ('ccx', (0, 1, 6, 1, 4), 6.0), ('cx', (4, 3), 1), ('ccx', (4, 0, 6, 1, 2), 6.0), ('ccx', (0, 1, 6, 0, 5), 6.0), ('cx', (2, 3), 1), ('cx', (5, 2), 1), ('ccx', (0, 1, 1, 0, 5), 6.0), ('ccx', (2, 0, 6, 1, 0), 6.0), ('ccx', (3, 1, 4, 1, 0), 6.0)]
def ap(v):
    for k,args,_ in P:
        if k=='cx':
            a,t=args; v^=((v>>a)&1)<<t
        else:
            a,pa,b,pb,t=args
            if ((v>>a)&1)==pa and ((v>>b)&1)==pb: v^=1<<t
    return v
J=64
for q in range(6):
    ok=all({ap(l1)^ap(cc), ap(l2)^ap(cc)}=={J,J|(1<<q)} for cc,l1,l2,_,_ in weak)
    if ok: print('q=',q)
cent=sorted(ap(cc) for cc,_,_,_,_ in weak)
print('centers', [bs(x) for x in cent])
A,B=strong[0]; print('A',bs(ap(A)),'B',bs(ap(B)), 'M',[bs(ap(m)) for m in strong[1]])
allc=[ap(int(s)) for s in c.states]
print('j0 codes',sorted(bs(x) for x in allc if not x&J))
