import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np, itertools
from sim import *; from circ import *
from pipe import weak, S, bit
n=9
def ph(ops):
    out={}
    for i in range(len(S)):
        w=apply(ops,np.eye(2**n)[:,[S[i]]].astype(complex),n)[:,0]
        k=np.nonzero(np.abs(w)>1e-9)[0]; assert len(k)==1
        out[i]=(k[0],w[k[0]])
    return out
base=ph(tauf+flag+W)
pos=[i for i,o in enumerate(W) if o[0] in ('ccx','cswap')]
for mask in itertools.product((0,1),repeat=len(pos)):
    W2=list(W)
    for p,mk in zip(pos,mask):
        if mk: W2[p]=({'ccx':'rccx','cswap':'rcswap'}[W2[p][0]],)+W2[p][1:]
    new=ph(tauf+flag+W2)
    rows=[]
    for c,ls in weak:
        k=base[c][0]; tau=''.join(str(bit(k,w)) for w in (X1,Y0,Y1)); cc=bit(k,X0)
        rr=[np.round(new[l][1]/new[c][1]/(base[l][1]/base[c][1]),3) for l in ls]
        # order leaves by mp bit in frame
        rr=[r for _,r in sorted(zip([bit(base[l][0],MP) for l in ls],rr))]
        rows.append((tau,cc,rr))
    print(mask, sorted((t,c,[complex(x) for x in r]) for t,c,r in rows))
