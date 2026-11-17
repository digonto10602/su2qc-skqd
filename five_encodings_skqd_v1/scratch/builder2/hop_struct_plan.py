import sys, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as csgraph
sys.path[:0]=["src","../src","vendor/su2qc-encoding-0eb4b72/src"]
from fenc.terms import twelve_hop_structured as S
from skqd.circuits_ir import _block_rounds, _real_gauge
states,T=S._local_problem(); eta=1j; theta=0.245
K=-0.5*eta*T; K=K+K.conj().T
A=np.abs(K)>1e-12; np.fill_diagonal(A,False)
nc,lab=csgraph.connected_components(sp.csr_matrix(A),directed=False)
f,Aop=_real_gauge(states,K)
blocks=[]
for c in range(nc):
    idx=np.where(lab==c)[0]
    r=_block_rounds(Aop[np.ix_(idx,idx)],theta)
    if r: blocks.append([[(int(states[idx[i]]),int(states[idx[j]]),V) for (i,j,V) in rd] for rd in r]); 
print("blocks",len(blocks),"rounds per block",[len(b) for b in blocks])
valid=[int(s) for s in states]
tot=0
for step in range(max(len(b) for b in blocks)):
    by={}
    for b in blocks:
        if step<len(b):
            for a,bb,V in b[step]: by.setdefault(a^bb,[]).append((a,bb,V))
    for d in sorted(by):
        p=S._plan_stage(d,by[d],valid,7)
        print(step,format(d,'07b')[::-1],len(by[d]),"pairs; cost",p[0],"pivot",p[1],"groups",[(len(c),[len(x) for x in c]) for V,c in p[3]])
        tot+=p[0]
print(tot)
