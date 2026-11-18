from s3 import *
nweak=24
def solve_weak(ops, ell, even=True, extra_vec=None):
    traj,ph=run_classical(ops,st)
    if extra_vec is not None: ph=(ph+extra_vec)%8
    vp=[(t,w) for t in range(len(ops)+1) for w in range(9)]
    mul=2 if even else 1
    Fv=np.zeros((80,len(vp)),dtype=np.int64)
    for j,(t,w) in enumerate(vp): Fv[:,j]=mul*((traj[t]>>w)&1)
    Amat=np.concatenate([(R[:nweak]@Fv)%8,acol[:nweak]],1)%8
    rhs=-(R[:nweak]@ph+const[:nweak])
    sg=np.array([4*(sum(int((traj[-1][cen]>>w)&1) for w in ell)%2) for cen in cens])
    return solve_mod8(Amat,(rhs+sg)%8)
for nell in range(0,3):
    for ell in itertools.combinations(LW,nell):
        print(ell, solve_weak(ops,ell) is not None, solve_weak(ops,ell,False) is not None)
