import numpy as np, sys
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
for c in t.cases("full"):
    ctx=c.context(0.37)
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data
    print("CASE",ctx.case,"n",n,"roles",ctx.roles,"support",ctx.support,"nstates",len(st))
    if len(sys.argv)>1 and ctx.case in sys.argv[1:]:
        for i,s in enumerate(st):
            row=[(format(st[j],f"0{n}b"),np.round(h[i,j],4)) for j in range(len(st)) if abs(h[i,j])>1e-12]
            print(format(s,f"0{n}b"),row)
