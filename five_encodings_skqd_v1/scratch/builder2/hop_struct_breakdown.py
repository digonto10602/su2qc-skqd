import sys, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as csgraph
sys.path[:0]=["src","../src","vendor/su2qc-encoding-0eb4b72/src"]
from fenc.terms import twelve_hop_structured as S
from skqd.circuits_ir import _block_rounds, _real_gauge
states,T=S._local_problem(); K=-0.5j*T; K=K+K.conj().T
fr=S._frame_stages(states); F=S._frame_matrix(states,fr); Kp=F@K@F.conj().T
valid=[int(s) for s in states]
for d,items in fr:
    p=S._plan_stage(d,items,valid,7); print("frame",format(d,'07b')[::-1],len(items),"pairs cost",p[0],[(len(c),[len(x) for x in c]) for V,c in p[3]])
A=np.abs(Kp)>1e-12; np.fill_diagonal(A,False)
nc,lab=csgraph.connected_components(sp.csr_matrix(A),directed=False)
f,Aop=S._real_gauge(states,Kp) if hasattr(S,'_real_gauge') else _real_gauge(states,Kp)
blocks=[]
for c in range(nc):
    idx=np.where(lab==c)[0]; r=_block_rounds(Aop[np.ix_(idx,idx)],0.245)
    if r: blocks.append([[(int(states[idx[i]]),int(states[idx[j]]),V) for (i,j,V) in rd] for rd in r])
for step in range(max(len(b) for b in blocks)):
    by={}
    for b in blocks:
        if step<len(b):
            for a,bb,V in b[step]: by.setdefault(a^bb,[]).append((a,bb,V))
    for d in sorted(by):
        p=S._plan_stage(d,by[d],valid,7); print("mid",step,format(d,'07b')[::-1],len(by[d]),"pairs cost",p[0],"pivot",p[1],[(len(c),[len(x) for x in c]) for V,c in p[3]])
