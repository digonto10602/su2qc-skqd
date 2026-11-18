import fenc.compress.tasks as T, inspect, numpy as np
t=T.get("twelve-hop")
cs=t.cases("full")
for c in cs:
    print(c.key, c.kind, inspect.signature(c.context) if callable(c.context) else type(c.context))
c=cs[0]
ctx=c.context(0.37) if callable(c.context) else c.context
print([n for n in dir(ctx) if not n.startswith("_")])
S=np.asarray(ctx.states); H=np.asarray(ctx.h)
print(len(S), ctx.eta)
np.save("scratch/proposer/r02-twelve-F4/S.npy",S)
for k,cc in enumerate(cs):
    x=cc.context(0.37) if callable(cc.context) else cc.context
    np.save(f"scratch/proposer/r02-twelve-F4/H{k}.npy",np.asarray(x.h)); print(cc.key, x.eta, np.array_equal(np.asarray(x.states),S))
