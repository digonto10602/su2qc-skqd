import sys, numpy as np, itertools, harness, dev
def cry(c, v, a):
    return dev.ry_ops(v, a / 2) + [('cx', c, v)] + dev.ry_ops(v, -a / 2) + [('cx', c, v)]
case = sys.argv[1]
ctx = harness.ctxs(0.37, [case])[0]
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
L, vx, vy, ox, oy = dev.roles(ctx)
ends = dev.ends_info(ctx)
for mode in ('c2', 'f', 'L', 'none'):
    orig = dev.c2ry
    def rep(f, c, v, a, mode=mode):
        if mode == 'c2': return orig(f, c, v, a)
        if mode == 'f': return cry(f, v, a)
        if mode == 'L': return cry(c, v, a)
        return []
    dev.c2ry = rep
    nok = 0
    for lm in (('x','y'),('y','x')):
        for ors in itertools.product((0,1), repeat=len(ends)):
            for vi in range(len(dev.core_variants(ctx, 0))):
                cfg = dict(lm=lm, orient=dict(zip([e[0] for e in ends], ors)), pol={}, tgt={}, vi=vi, m=((),()))
                pre, nanc, mt = dev.prefix(ctx, cfg)
                W = pre + dev.core_variants(ctx, mt)[vi]
                V = dev.simulate(st, ctx.n_data + nanc, W)
                if dev.pivot_D(V, h, L) is not None:
                    nok += 1
    dev.c2ry = orig
    print(mode, nok)
