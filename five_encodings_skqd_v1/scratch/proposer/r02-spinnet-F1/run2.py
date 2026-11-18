import sys, time, json
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
import search1
from search1 import *
t = tasks.get("spinnet-hop")
fix = dict(nL=0, nM=0, kc=1, sw=0)
for key in sys.argv[1:]:
    c = [c for c in t.cases("full") if c.key == key][0]
    ctx = c.context(0.37)
    dims = space(ctx)
    fx = dict(fix)
    fx['rres'] = tuple([None] * len(dims['rres'][0]))
    st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
    t0 = time.time(); res = []; cnt = 0
    for opt, ops, nanc in variants(ctx, fix=fx):
        cnt += 1
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        if pf is None: continue
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, 0)
        res.append((2 * cx_cost(ops) + wc, cx_cost(ops), wc, nanc, opt, fixed, rest))
    res.sort(key=lambda r: (r[0], r[3]))
    out = []
    for r in res[:10]:
        wc, terms = walsh_improve(r[5], r[6], 1)
        out.append((2 * r[1] + wc, r[1], wc, len(terms), r[3], repr(r[4])))
    out.sort()
    print(key, cnt, len(res), "%.0fs" % (time.time() - t0), out[0][:5], out[0][5], flush=True)
    json.dump(out, open('scratch/proposer/r02-spinnet-F1/res_%s.json' % key, 'w'))
