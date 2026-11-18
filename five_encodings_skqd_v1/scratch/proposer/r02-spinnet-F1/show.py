import sys
from fenc.compress import tasks
import numpy as np
np.set_printoptions(linewidth=200, precision=3, suppress=True)
t=tasks.get("spinnet-hop")
key=sys.argv[1]
for c in t.cases("full"):
    if c.key!=key: continue
    ctx=c.context(0.37)
    n=ctx.n_data
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    print(ctx.roles)
    print("states", [format(s,'0%db'%n)[::-1] for s in st])
    for i in range(len(st)):
        for j in range(i+1,len(st)):
            if abs(h[i,j])>1e-12:
                print(format(st[i],'0%db'%n)[::-1], format(st[j],'0%db'%n)[::-1], np.round(h[i,j],4))
    print("diag max", np.max(np.abs(np.diag(h))))
