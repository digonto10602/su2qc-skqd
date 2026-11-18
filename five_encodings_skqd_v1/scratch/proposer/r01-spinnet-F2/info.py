from common import *
for c in TASK.cases('full'):
    ctx=c.context(0.37)
    print(c.key, ctx.n_data, ctx.support, ctx.roles, len(ctx.states))
