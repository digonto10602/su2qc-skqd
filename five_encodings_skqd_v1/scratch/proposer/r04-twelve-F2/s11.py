import pickle, sys
from s5 import *
from z8 import solve_mod8
from snf import syndrome_map, syn
taus=pickle.load(open('taus8.pkl','rb'))
lo,hi=int(sys.argv[1]),int(sys.argv[2])
rows_n=30
cnt=0
for ti in range(lo,min(hi,len(taus))):
    T=[('cx',c,t) for c,t in taus[ti]]
    ops0=T+FLAGS+WCORE
    tr0,_=run_classical(ops0,st)
    vpp=[(t,w) for t in range(len(ops0)+1) for w in range(9)]
    Fv=np.zeros((80,len(vpp)),dtype=np.int64)
    for j,(t,w) in enumerate(vpp): Fv[:,j]=2*((tr0[t]>>w)&1)
    Amat=np.concatenate([(R[:rows_n]@Fv)%8, acol[:rows_n]],1)%8
    L,mods=syndrome_map(Amat)
    for sw in itertools.product([0,1],repeat=5):
        ops=T+FLAGS+variant(('rccx',)*5,sw)
        _,ph=run_classical(ops,st)
        tgt=syn(L,mods,(-(R[:rows_n]@ph+const[:rows_n]))%8)
        if all(v==0 for v in tgt): print('FOUND',ti,taus[ti],sw,flush=True); cnt+=1
print('done',lo,hi,cnt)
