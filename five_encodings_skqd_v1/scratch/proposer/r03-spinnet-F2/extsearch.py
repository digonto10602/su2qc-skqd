import sys, ast, time, itertools, numpy as np, harness, dev
case = sys.argv[1]; cfg0 = ast.literal_eval(sys.argv[2]); depth = int(sys.argv[3]) if len(sys.argv) > 3 else 1
ctx = harness.ctxs(0.37, [case])[0]
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
L, vx, vy, ox, oy = dev.roles(ctx)
inv = [w for w in range(ctx.n_data) if w not in (L, vx, vy)]
ms = [cfg0['m']]
t = time.time()
base = dev.frame_eval(ctx, cfg0, st, h, light=True, ms=ms)
print('base', base['cost'])
res = []
for pos in (0, 1):
    for a, b in itertools.permutations(inv, 2):
        cfg = dict(cfg0, ext=((pos, a, b),))
        p = dev.frame_eval(ctx, cfg, st, h, light=True, ms=ms)
        if p is None: continue
        res.append((p['cost'], (pos, a, b)))
res.sort()
print(case, res[:8], '%.0fs' % (time.time() - t))
