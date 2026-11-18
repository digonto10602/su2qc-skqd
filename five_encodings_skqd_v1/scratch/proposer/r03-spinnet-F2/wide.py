import sys, ast, time, itertools, numpy as np, harness, dev
case = sys.argv[1]; cfg0 = ast.literal_eval(sys.argv[2]); maxw = int(sys.argv[3]); light = sys.argv[4] == '1'
ctx = harness.ctxs(0.37, [case])[0]
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
L, vx, vy, ox, oy = dev.roles(ctx)
inv = [w for w in range(ctx.n_data) if w not in (L, vx, vy)]
tags3 = [e[0] for e in dev.ends_info(ctx)]
ms = []
for r in range(len(tags3) + 1):
    for pr in itertools.combinations(tags3, r):
        for k in range(3):
            for lin in itertools.combinations(inv, k):
                ms.append((pr, lin))
t = time.time()
p = dev.frame_eval(ctx, cfg0, st, h, light=light, ms=ms, maxw=maxw)
print(case, p['cost'], p['cfg']['m'], bin(p['end']), '%.0fs' % (time.time() - t))
