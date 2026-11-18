"""usage: memo_gen.py case 'cfg-repr' [...]: full (non-light) fit of the given cfgs (with ms list), print memo entry"""
import sys, ast, time, itertools, numpy as np
import harness, dev
case = sys.argv[1]
cfgs = [ast.literal_eval(a) for a in sys.argv[2:]]
ctx = harness.ctxs(0.37, [case])[0]
st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
ends = dev.ends_info(ctx)
for cfg in cfgs:
    t = time.time()
    p = dev.frame_eval(ctx, cfg, st, h, light=False, prune=True)
    lab = dev._lab(ctx, cfg)
    lab0 = dev.label_map(ctx, ends)
    others = p['others']
    sup_l = ['+'.join(lab[others[i]] for i in range(len(others)) if S >> i & 1) for S in sorted(p['sup'])]
    entry = (list(cfg['lm']), dict(cfg['orient']), {k: (v if v == 'P' else list(v)) for k, v in cfg['pol'].items()},
             {k: lab0[w] for k, w in cfg['tgt'].items() if w is not None}, cfg['vi'],
             (list(cfg['m'][0]), [lab0[w] for w in cfg['m'][1]]), sup_l)
    print(case, p['cost'], dev.verify(ctx, p, st, h), '%.1fs' % (time.time() - t))
    print('SIG', repr(dev.signature(ctx, ends, lab0)))
    print('ENTRY', repr(entry))
