"""mk_memo.py case cfg...: append verified memo entries to memo_entries.txt as 'SIG\tENTRY\tCOST'"""
import sys, ast, numpy as np, harness, dev
case = sys.argv[1]
ctx = harness.ctxs(0.37, [case])[0]
st = [int(s) for s in ctx.states]; h = np.asarray(ctx.h)
ends = dev.ends_info(ctx)
lab0 = dev.label_map(ctx, ends)
sig = dev.signature(ctx, ends, lab0)
f = open('memo_entries.txt', 'a')
for a in sys.argv[2:]:
    cfg = ast.literal_eval(a)
    p = dev.frame_eval(ctx, cfg, st, h, light=False)
    if p is None:
        print('NONE', a); continue
    cfg = p['cfg']
    lab = dev._lab(ctx, cfg)
    others = p['others']
    sup_l = ['+'.join(lab[others[i]] for i in range(len(others)) if S >> i & 1) for S in sorted(p['sup'])]
    entry = (list(cfg['lm']), dict(cfg['orient']), {k: (v if v == 'P' else list(v)) for k, v in cfg['pol'].items()},
             {k: lab0[w] for k, w in cfg['tgt'].items() if w is not None}, cfg['vi'],
             (list(cfg['m'][0]), [lab0[w] for w in cfg['m'][1]]), sup_l)
    ok = dev.verify(ctx, p, st, h)
    print(case, p['cost'], ok)
    if ok:
        f.write('%r\t%r\t%r\n' % (sig, entry, p['cost']))
