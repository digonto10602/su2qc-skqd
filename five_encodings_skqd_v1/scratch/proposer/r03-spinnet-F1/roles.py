import sys
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
for c in t.cases("full"):
    ctx=c.context(0.37)
    print(c.key, ctx.n_data, len(ctx.states), ctx.roles)
