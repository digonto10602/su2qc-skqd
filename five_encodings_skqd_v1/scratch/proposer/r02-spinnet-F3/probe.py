import fenc.compress.tasks as T, numpy as np, inspect
t=T.get("spinnet-hop")
print(inspect.signature(t.cases))
cs=t.cases("full")
for c in cs:
    ctx=c.context(0.37)
    h=np.asarray(ctx.h)
    print(c.key, ctx.n_data, len(ctx.states), ctx.roles)
