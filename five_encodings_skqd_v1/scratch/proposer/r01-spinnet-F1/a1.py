from common import *
for ctx in ctxs():
    r=ctx.roles; print(ctx.case, ctx.n_data, list(ctx.support), r, len(ctx.states))
