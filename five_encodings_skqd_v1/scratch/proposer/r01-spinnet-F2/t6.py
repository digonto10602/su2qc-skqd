from tool import *
from fsim import *
ctx=ctx_of('2x2-hop1'); n=ctx.n_data; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
g=[('cx', 0, 1), ('cx', 0, 2), ('cx', 4, 3), ('ch', 3, 4), ('x', 1), ('x', 2), ('ccx', 1, 2, 3), ('x', 1), ('x', 2)]
for gg in [g,[x if x[0]!='ccx' else ('marg',)+x[1:] for x in g]]:
    V=images(st,n,gg); r=pivot_D(V,h,1)
    print(r[0] if r else None)
    if r:
        others,Dr=compress_bits(r[1],n,1); sup=sparse_D(Dr,n-1); print(len(sup),walk_cost(list(sup))[0])
