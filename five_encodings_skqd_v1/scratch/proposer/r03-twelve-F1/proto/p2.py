import sys; sys.path.insert(0,'.')
from lib import *
from p1helpers import *
from scipy.optimize import linprog
kinds=sys.argv[1].split(','); sw=[int(x) for x in sys.argv[2]]
ops=P_ops(kinds,sw)
A,r,names=phase_system(ops,S,comps,cent,tail,even=True)
nv=len(names); nc=len(comps)
A0=A[:,:nv]; Sg=A[:,nv:]
feas=[]
for sv in itertools.product([0,1],repeat=nc):
    rr=(r-Sg@np.array(sv))%8
    k=solve_mod8(A0,rr)
    if k is not None: feas.append((sv,k))
print('feasible sign vectors',len(feas))
WAL=np.array([[(-1)**bin(p&m).count('1') for m in range(32)] for p in range(32)],float)
def sparse_fit(tgt):
    pats=sorted(tgt); Wm=WAL[pats]; t=np.array([tgt[p] for p in pats])
    # L1: c = u - v
    n=32
    res=linprog(np.ones(2*n),A_eq=np.hstack([Wm,-Wm]),b_eq=t,bounds=[(0,None)]*(2*n),method='highs')
    c=res.x[:n]-res.x[n:]
    sup=[m for m in range(n) if abs(c[m])>1e-9]
    # greedy prune
    changed=True
    while changed:
        changed=False
        for m in sorted(sup,key=lambda m:abs(c[m])):
            s2=[x for x in sup if x!=m]
            cc=np.linalg.lstsq(Wm[:,s2],t,rcond=None)[0]
            if np.abs(Wm[:,s2]@cc-t).max()<1e-9:
                sup=s2; c=np.zeros(n); c[s2]=cc; changed=True; break
    return sup,c
best=[]
for sv,k in feas:
    kk=(2*k)%8
    G,V=pivotG(ops,kk,names)
    tgt,ok=mux_target(G,V)
    if not ok: continue
    sup,c=sparse_fit(tgt)
    cost=tour_cost([m for m in sup if m])
    best.append((cost,len(sup),sv,sup))
best.sort()
for b in best[:8]: print(b)
