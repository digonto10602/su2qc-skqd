import sys, time, numpy as np
import harness, dev
keys = sys.argv[1:]
for ctx in harness.ctxs(0.37, keys):
    st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
    ends = dev.ends_info(ctx)
    print(ctx.case, [(e[0], e[3]) for e in ends])
    norot = [e[0] for e in ends if e[3] == 0.0]
    t = time.time()
    for lm in (('x', 'y'), ('y', 'x')):
        pols = [{}] + [{tg: 'P'} for tg in norot] + [{tg: (0, 0)} for tg in norot]
        for pol in pols:
            for vi in (dev.VARIANTS_3 if ends else dev.VARIANTS_2):
                for m in [((), ())] + [((tg,), ()) for tg in [e[0] for e in ends]]:
                    cfg = dict(lm=lm, orient={}, pol=pol, tgt={}, vi=vi, m=m)
                    try:
                        p = dev.frame_eval(ctx, cfg, st, h, light=True)
                    except Exception as ex:
                        print('ERR', cfg, ex); continue
                    if p is None: continue
                    ok = dev.verify(ctx, p, st, h)
                    print(lm, pol, vi, m, p['cost'], 'end', p['end'], ok, flush=True)
    print('time', time.time() - t)
