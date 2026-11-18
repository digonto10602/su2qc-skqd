import pickle
from s5 import *
from z8 import solve_mod8
taus=pickle.load(open('taus7.pkl','rb'))
rows_n=30
def test(ops, ell, even=True, extra_vec=None):
    tr,ph=run_classical(ops,st)
    vpp=[(t,w) for t in range(len(ops)+1) for w in range(9)]
    mul=2 if even else 1
    Fv=np.zeros((80,len(vpp)),dtype=np.int64)
    for j,(t,w) in enumerate(vpp): Fv[:,j]=mul*((tr[t]>>w)&1)
    Amat=np.concatenate([(R[:rows_n]@Fv)%8, acol[:rows_n]],1)%8
    sg=np.zeros(rows_n,dtype=np.int64)
    for i,cen in enumerate(cens): sg[i]=4*(sum(int((tr[-1][cen]>>w)&1) for w in ell)%2)
    return solve_mod8(Amat,(-(R[:rows_n]@ph+const[:rows_n])+sg)%8)
cnt=0
for tv in taus:
    T=[('cx',c,t) for c,t in tv]
    for sw in itertools.product([0,1],repeat=5):
        ops=T+FLAGS+variant(('rccx',)*5,sw)
        for ell in [(),(1,)]:
            if test(ops,ell) is not None:
                print('FOUND',tv,sw,ell); cnt+=1
print('done',cnt)
