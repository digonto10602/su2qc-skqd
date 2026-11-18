import fenc.compress.tasks as T, numpy as np, sys
t=T.get("spinnet-hop")
cs={c.key:c for c in t.cases("full")}
c=cs[sys.argv[1]]
ctx=c.context(0.37)
h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data
print(ctx.roles)
fmt=lambda s: format(s,'0%db'%n)[::-1]
print("states (bit w = wire w, printed wire0 first):")
for i,s in enumerate(st):
    nz=[(fmt(st[j]), np.round(h[i,j],4)) for j in range(len(st)) if abs(h[i,j])>1e-12]
    print(i, fmt(s), nz)
