from s3 import *
from snf import syndrome_map, syn
nweak=24
TOFI=[i for i,o in enumerate(WCORE) if o[0]=='rccx']
def variant(kinds, sw):
    w=list(WCORE)
    for j,i in enumerate(TOFI):
        o=w[i]; c1,c2,t=o[1:]
        if sw[j]: c1,c2=c2,c1
        w[i]=(kinds[j],c1,c2,t)
    return w
base=TAUp+FLAGS
ops0=base+WCORE
traj,_=run_classical(ops0,st)
vp=[(t,w) for t in range(len(ops0)+1) for w in range(9)]
def make(rows_n, even, ell_unknown=True):
    mul=2 if even else 1
    Fv=np.zeros((80,len(vp)),dtype=np.int64)
    for j,(t,w) in enumerate(vp): Fv[:,j]=mul*((traj[t]>>w)&1)
    cols=[(R[:rows_n]@Fv)%8, acol[:rows_n]]
    if ell_unknown:
        E=np.zeros((rows_n,len(LW)),dtype=np.int64)
        for i,cen in enumerate(cens[:min(rows_n,24)]):
            for j,w in enumerate(LW): E[i,j]=4*((traj[-1][cen]>>w)&1)
        cols.append(E)
    Amat=np.concatenate(cols,1)%8
    return syndrome_map(Amat)
import sys
rows_n=24
for even in ([True,False] if __name__=="__main__" else []):
    L,mods=make(rows_n,even)
    sols=[]
    for kinds in itertools.product(['rccx','rccxc'],repeat=5):
        for sw in itertools.product([0,1],repeat=5):
            ops=base+variant(kinds,sw)
            _,ph=run_classical(ops,st)
            tgt=(-(R[:rows_n]@ph+const[:rows_n]))%8
            if all(v==0 for v in syn(L,mods,tgt)): sols.append((kinds,sw))
    print('even',even,'rows',rows_n,'solutions',len(sols),sols[:6])
