# search TAU' realizations x sw x single cz extra (ell=X1) such that qj*X1 (fwd) and qj*(X1^mp or X1^A2) (bwd) are absorbable
import pickle, collections
from s5 import *
from z8 import solve_mod8
from snf import syndrome_map, syn
taus=pickle.load(open('taus7.pkl','rb'))
rows_n=30
bit=lambda x,w: (x>>w)&1
def absorbable(tr, f, mul=2):
    T=len(tr)
    vpp=[(t,w) for t in range(T) for w in range(9)]
    Amat=np.array([[mul*bit(tr[t][i],w) for (t,w) in vpp]+[1] for i in range(80)])%8
    return solve_mod8(Amat,(4*np.array(f))%8) is not None
res=[]
for ti,tv in enumerate(taus):
    T=[('cx',c,t) for c,t in tv]
    ops0=T+FLAGS+WCORE
    tr0,_=run_classical(ops0,st)
    fin=tr0[-1]
    fa=absorbable(tr0, bit(fin,QJ)*bit(fin,X1))
    fb=absorbable(tr0, bit(fin,QJ)*(bit(fin,X1)^bit(fin,MP)))
    fc=absorbable(tr0, bit(fin,QJ)*(bit(fin,X1)^bit(fin,A2)))
    if not (fa and (fb or fc)): continue
    print('tau',ti,tv,fa,fb,fc)
    vpp=[(t,w) for t in range(len(ops0)+1) for w in range(9)]
    Fv=np.zeros((80,len(vpp)),dtype=np.int64)
    for j,(t,w) in enumerate(vpp): Fv[:,j]=2*((tr0[t]>>w)&1)
    Amat=np.concatenate([(R[:rows_n]@Fv)%8, acol[:rows_n]],1)%8
    L,mods=syndrome_map(Amat)
    sg=np.zeros(rows_n,dtype=np.int64)
    for i,cen in enumerate(cens): sg[i]=4*(bit(fin[cen],X1))
    S=collections.defaultdict(list)
    for g,pos,vec in extras_list(tr0,len(ops0),kinds=('cz',)): S[syn(L,mods,(R[:rows_n]@vec)%8)].append((g,pos))
    for sw in itertools.product([0,1],repeat=5):
        ops=T+FLAGS+variant(('rccx',)*5,sw)
        _,ph=run_classical(ops,st)
        tgt=syn(L,mods,(-(R[:rows_n]@ph+const[:rows_n])+sg)%8)
        if all(v==0 for v in tgt): print('  ZERO-extra',sw); res.append((ti,sw,None))
        elif tgt in S: res.append((ti,sw,S[tgt][:3])); print('  ',sw,S[tgt][:3])
print(len(res))
