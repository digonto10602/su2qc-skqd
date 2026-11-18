from s5 import *
import collections
from z8 import gf2_solve
rows_n=30
def make_fixed_ell(ell, even=True):
    mul=2 if even else 1
    Fv=np.zeros((80,len(vp)),dtype=np.int64)
    for j,(t,w) in enumerate(vp): Fv[:,j]=mul*((traj[t]>>w)&1)
    Amat=np.concatenate([(R[:rows_n]@Fv)%8, acol[:rows_n]],1)%8
    L,mods=syndrome_map(Amat)
    sg=np.zeros(rows_n,dtype=np.int64)
    for i,cen in enumerate(cens): sg[i]=4*(sum(int((traj[-1][cen]>>w)&1) for w in ell)%2)
    return L,mods,sg,Amat
ex=extras_list(traj,len(ops0),kinds=('cz',))
ELLS=[e for n in range(0,4) for e in itertools.combinations(LW,n)]
res=collections.defaultdict(list)
for ell in ELLS:
    L,mods,sg,_=make_fixed_ell(ell)
    S=collections.defaultdict(list)
    for g,pos,vec in ex: S[syn(L,mods,(R[:rows_n]@vec)%8)].append((g,pos))
    for kinds in [('rccx',)*5]:
        for sw in itertools.product([0,1],repeat=5):
            ops=base+variant(kinds,sw)
            _,ph=run_classical(ops,st)
            tgt=syn(L,mods,(-(R[:rows_n]@ph+const[:rows_n])+sg)%8)
            if all(v==0 for v in tgt): res[ell].append((sw,'none'))
            elif tgt in S: res[ell].append((sw,S[tgt][:4]))
for ell in res: print(ell, len(res[ell]), res[ell][:3])
