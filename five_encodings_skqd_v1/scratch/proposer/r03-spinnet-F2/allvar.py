import sys, time, itertools, numpy as np
import harness, dev
case = sys.argv[1]
ctx = harness.ctxs(0.37, [case])[0]
st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
ends = dev.ends_info(ctx)
tags3 = [e[0] for e in ends]
L, vx, vy, ox, oy = dev.roles(ctx)
inv = [w for w in range(ctx.n_data) if w not in (L, vx, vy)]
ms = [((), ())] + [((), (w,)) for w in inv] + [((), (a, b)) for a, b in itertools.combinations(inv, 2)]
t = time.time()
res = []
nv = len(dev.core_variants(ctx, 0))
for lm in (('x', 'y'), ('y', 'x')):
    for vi in range(nv):
        cfg = dict(lm=lm, orient={}, pol={}, tgt={}, vi=vi, m=((), ()))
        p = dev.frame_eval(ctx, cfg, st, h, light=True, ms=ms)
        if p is None: continue
        res.append((p['cost'], repr(p['cfg'])))
res.sort()
print(case, 'time %.1f' % (time.time() - t), 'n', len(res))
for r in res[:10]:
    print('  ', r)
