import numpy as np
from fenc.compress.tasks import get
t=get('twelve-hop')
cs=t.cases('full')
for c in cs:
    ctx=c.context(0.37)
    print(c.key if hasattr(c,'key') else c, ctx.eta, ctx.wires, ctx.n_data)
ctx=[c for c in cs][1].context(0.37)
S=np.asarray(ctx.states); H=np.asarray(ctx.h)
print(len(S))
np.save('scratch/proposer/r02-twelve-F1/S.npy',S); np.save('scratch/proposer/r02-twelve-F1/H.npy',H)
def lab(s): return ''.join(str((s>>w)&1) for w in range(7))
for i in range(len(S)):
    for k in range(i+1,len(S)):
        if abs(H[i,k])>1e-12: print(lab(S[i]),lab(S[k]),np.round(H[i,k]*2*np.sqrt(2),6))
