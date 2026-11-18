from fenc.compress import tasks
import numpy as np
t=tasks.get("spinnet-hop")
for c in t.cases("full"):
    ctx=c.context(0.37)
    print(c.key, ctx.n_data, ctx.support, ctx.roles, len(ctx.states))
