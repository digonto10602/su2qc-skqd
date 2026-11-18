import sys; sys.path.insert(0,'.')
from p3 import *
kinds=['rccx']*4+['ccx']; sw=[0]*5
ops=P_ops(kinds,sw)
A,r,names=phase_system(ops,S,comps,cent,tail,even=True)
nv=len(names); nc=len(comps); A0=A[:,:nv]; Sg=A[:,nv:]
W=(0,1,2,4,5,7)
for sv in itertools.product([0,1],repeat=nc):
    k=solve_mod8(A0,(r-Sg@np.array(sv))%8)
    if k is None: continue
    kk=(2*k)%8
    G,V=Gfor(ops,kk,names,0)
    tgt=target_on(G,V,W)
    sup,c=sparse_fit(tgt,6)
    print(sv, 'phases',[(names[i],kk[i]) for i in range(nv) if kk[i]], 'npat',len(tgt))
    print('  sup',sup, [round(c[m]/c[sup[0]],3) for m in sup], tour_cost([m for m in sup if m]), gray_order(sup))
