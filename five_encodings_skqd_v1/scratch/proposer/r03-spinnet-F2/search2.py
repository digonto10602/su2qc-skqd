import sys, time, itertools, numpy as np
import harness, dev
case = sys.argv[1]; mode = sys.argv[2]   # mode: P (path at norot ends) or F (flag clean, pol 00)
lms = [tuple(sys.argv[3].split(','))] if len(sys.argv) > 3 else [('x', 'y'), ('y', 'x')]
ctx = harness.ctxs(0.37, [case])[0]
st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
ends = dev.ends_info(ctx)
tags3 = [e[0] for e in ends]
norot = [e[0] for e in ends if e[3] == 0.0]
L, vx, vy, ox, oy = dev.roles(ctx)
inv = [w for w in range(ctx.n_data) if w not in (L, vx, vy)]
ms = []
for r in range(len(tags3) + 1):
    for pr in itertools.combinations(tags3, r):
        ms.append((pr, ()))
        for w in inv:
            ms.append((pr, (w,)))
t = time.time()
res = []
for lm in lms:
    for ors in itertools.product((0, 1), repeat=len(tags3)):
        orient = dict(zip(tags3, ors))
        for vi in (dev.VARIANTS_3 if ends else dev.VARIANTS_2):
            pol = {tg: ('P' if mode == 'P' else (0, 0)) for tg in norot}
            cfg = dict(lm=lm, orient=orient, pol=pol, tgt={}, vi=vi, m=((), ()))
            p = dev.frame_eval(ctx, cfg, st, h, light=True, ms=ms)
            if p is None: continue
            res.append((p['cost'], repr(p['cfg'])))
            print(p['cost'], repr(p['cfg']), '%.0f' % (time.time() - t), flush=True)
res.sort()
print(case, 'time %.1f' % (time.time() - t), 'n', len(res))
for r in res[:6]:
    print('  ', r)
