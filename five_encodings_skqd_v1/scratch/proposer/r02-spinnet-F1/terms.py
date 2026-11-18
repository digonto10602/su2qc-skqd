import sys, json, os, time
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
from eng import walsh_improve, _wcost
t = tasks.get("spinnet-hop")
cases = {c.key: c for c in t.cases("full")}
for key in sys.argv[1:]:
    for pref in ('res7_', 'res6_', 'res5_'):
        f = 'scratch/proposer/r02-spinnet-F1/%s%s.json' % (pref, key)
        if os.path.exists(f): break
    d = json.load(open(f))
    ctx = cases[key].context(0.37)
    st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
    bestcx = d[0][0]
    res = []
    t0 = time.time()
    for x in d[:20]:
        if x[0] > bestcx: continue
        opt = eval(x[-1])
        ops, nanc = gen_ops(ctx, opt)
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        for seed in range(4):
            wc, terms = walsh_improve(pf[0], pf[1], 1, iters=8, seed=seed)
            res.append((2 * cx_cost(ops) + wc, len(terms), seed, x[-1]))
    res.sort()
    print(key, "json", d[0][:2], "best", res[0][:3], "%.0fs" % (time.time() - t0), flush=True)
