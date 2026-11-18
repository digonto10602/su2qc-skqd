import sys, time, itertools, numpy as np
import harness, dev
keys = sys.argv[1:]
for ctx in harness.ctxs(0.37, keys):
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
    used = {L, vx, vy, *ox, *oy}
    btw = [w for w in range(ctx.n_data) if w not in used]
    t = time.time()
    res = []
    polopts = [(0, 0), (0, 1), (1, 0), (1, 1), 'P']
    for lm in (('x', 'y'), ('y', 'x')):
        for ors in itertools.product((0, 1), repeat=len(tags3)):
            orient = dict(zip(tags3, ors))
            for pols in itertools.product(polopts, repeat=len(norot)):
                for tg in itertools.product([None] + btw, repeat=len(norot)):
                    if any(p == 'P' and x is not None for p, x in zip(pols, tg)):
                        continue
                    for vi in (dev.VARIANTS_3 if ends else dev.VARIANTS_2):
                        cfg = dict(lm=lm, orient=orient, pol=dict(zip(norot, pols)), tgt=dict(zip(norot, tg)), vi=vi, m=((), ()))
                        p = dev.frame_eval(ctx, cfg, st, h, light=True, ms=ms)
                        if p is None: continue
                        res.append((p['cost'], repr(p['cfg'])))
    res.sort()
    print(ctx.case, 'time %.1f' % (time.time() - t), 'n', len(res))
    for r in res[:6]:
        print('  ', r)
    sys.stdout.flush()
