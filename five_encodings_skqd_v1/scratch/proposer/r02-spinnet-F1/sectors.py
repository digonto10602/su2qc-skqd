import sys
from fenc.compress import tasks
import numpy as np
from collections import defaultdict
t=tasks.get("spinnet-hop")
key=sys.argv[1]
for c in t.cases("full"):
    if c.key!=key: continue
    ctx=c.context(0.37)
    r=ctx.roles; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    n=ctx.n_data
    spect=[w for w in range(n) if w not in (L,vx,vy)]
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
    print(r, "spect", spect)
    sec=defaultdict(list)
    for i,s in enumerate(st):
        sec[tuple((s>>w)&1 for w in spect)].append(i)
    def lab(s): return "L%d v%d%d"%((s>>L)&1,(s>>vx)&1,(s>>vy)&1)
    for k in sorted(sec):
        idx=sec[k]
        print(" spect",k, [lab(st[i]) for i in idx])
        for i in idx:
            for j in idx:
                if j>i and abs(h[i,j])>1e-12:
                    print("    ",lab(st[i]),"<->",lab(st[j]), np.round(h[i,j],4))
