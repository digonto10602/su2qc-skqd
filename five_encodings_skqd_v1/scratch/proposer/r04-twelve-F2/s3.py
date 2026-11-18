from s2 import *
base=TAUp+FLAGS; ops=base+WCORE
traj,ph=run_classical(ops,st)
fin=traj[-1]
cens=[]
for c in weak:
    cen=[i for i in c if np.sum(abs(h[i,c])>1e-12)==2][0]
    for l in [i for i in c if i!=cen]: cens.append(cen)
LW=[X0,X1,Y0,Y1,A1]
def solve_with(ops, ell, extras=(), even=True):
    traj,ph=run_classical(ops,st)
    vp=[(t,w) for t in range(len(ops)+1) for w in range(9)]
    mul=2 if even else 1
    Fv=np.zeros((80,len(vp)),dtype=np.int64)
    for j,(t,w) in enumerate(vp): Fv[:,j]=mul*((traj[t]>>w)&1)
    Amat=np.concatenate([(R@Fv)%8,acol],1)%8
    rhs=-(R@ph+const)
    # sign pattern rows (weak rows first: 24)
    sg=np.zeros(len(rhs),dtype=np.int64)
    for i,cen in enumerate(cens):
        sg[i]=4*(sum(int((traj[-1][cen]>>w)&1) for w in ell)%2)
    rhs=(rhs+sg)%8
    k=solve_mod8(Amat,rhs)
    return k, vp
if __name__=="__main__":
   for nell in range(0,4):
      for ell in itertools.combinations(LW,nell):
          k,vp=solve_with(ops,ell)
          k2,_=solve_with(ops,ell,even=False)
          print(ell, k is not None, k2 is not None)
