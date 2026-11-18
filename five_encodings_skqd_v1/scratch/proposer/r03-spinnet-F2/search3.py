"""search3.py case mode lm ors vis : one chunk; appends lines to out_<case>.txt"""
import sys, time, itertools, numpy as np
import harness, dev
case, mode, lmS, orS, viS = sys.argv[1:6]
lm = tuple(lmS.split(','))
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
used = {L, vx, vy, *ox, *oy}
btw = [w for w in range(ctx.n_data) if w not in used]
if mode == 'P':
    pols = [({t: 'P' for t in norot}, {})]
elif mode == 'F':
    pols = []
    for pp in itertools.product([(0, 0), (0, 1), (1, 0), (1, 1)], repeat=len(norot)):
        for tg in itertools.product([None] + btw, repeat=len(norot)):
            pols.append((dict(zip(norot, pp)), dict(zip(norot, tg))))
else:
    pols = [({}, {})]
ors_list = [dict(zip(tags3, map(int, o))) for o in orS.split(',')] if tags3 else [{}]
f = open('out_%s.txt' % case, 'a')
t = time.time()
for orient in ors_list:
    for vi in map(int, viS.split(',')):
        for pol, tgt in pols:
            cfg = dict(lm=lm, orient=orient, pol=pol, tgt=tgt, vi=vi, m=((), ()))
            p = dev.frame_eval(ctx, cfg, st, h, light=True, ms=ms)
            if p is None: continue
            f.write('%s %r %.0f\n' % (p['cost'], p['cfg'], time.time() - t)); f.flush()
