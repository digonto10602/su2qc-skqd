import pickle, numpy as np
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
out={}
for c in t.cases("full"):
    ctx=c.context(0.37)
    out[c.key]=dict(h=np.asarray(ctx.h), states=np.asarray(ctx.states), roles=ctx.roles, n=ctx.n_data, support=ctx.support)
    print(c.key, ctx.n_data, len(ctx.states), ctx.roles)
pickle.dump(out, open("scratch/proposer/r02-spinnet-F4/cases.pkl","wb"))
