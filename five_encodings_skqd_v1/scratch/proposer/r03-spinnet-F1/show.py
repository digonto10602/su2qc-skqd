import sys
import numpy as np
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
key=sys.argv[1]
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); n=ctx.n_data
print(ctx.roles)
fmt=lambda s: ''.join(str((s>>w)&1) for w in range(n))
for i,s in enumerate(st):
    nz=[(fmt(st[j]), np.round(h[i,j],4)) for j in range(len(st)) if abs(h[i,j])>1e-12]
    print(fmt(s), nz)
