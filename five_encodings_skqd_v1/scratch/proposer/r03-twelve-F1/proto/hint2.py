import sys; sys.path.insert(0,'.')
import numpy as np, itertools
import draft2 as D
from explore import sign_space, sparse_fit, tour, evalG, pivot_ok, target, S, H, comps, cent
kinds=('rccxc',)*4+('rccx',); sw=(0,)*5; extra=((13,('cs',3,4,1)),)
ops=D.P_ops(kinds,sw,extra)
print(ops[-2:])
sp=sign_space(ops,D.landing_phase)
print(len(sp))
for sv in sp:
    ph=D.solve_phases(ops,S,comps,cent,sv)
    if ph is None: print('none'); continue
    odd=sum(1 for v in ph.values() if v%2)
    g=D.frame_gates(ops,ph)
    G,V=evalG(g)
    print(sv,pivot_ok(G),odd,len(ph))
    W=(0,1,2,4,5,7)
    tgt=target(G,V,W); sup,c=sparse_fit(tgt,6); print(' ',tour([m for m in sup if m]),sup)
