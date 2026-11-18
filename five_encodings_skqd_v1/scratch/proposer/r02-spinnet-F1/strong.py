import sys, json, glob, time
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
from eng import walsh_exhaust, walsh_improve
t = tasks.get("spinnet-hop")
cases = {c.key: c for c in t.cases("full")}
for key in sys.argv[1:]:
    f = 'scratch/proposer/r02-spinnet-F1/res4_%s.json' % key
    import os
    if not os.path.exists(f): f = 'scratch/proposer/r02-spinnet-F1/res_%s.json' % key
    d = json.load(open(f))
    ctx = cases[key].context(0.37)
    st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
    best = None
    t0 = time.time()
    for x in d[:6]:
        opt = eval(x[5]) if isinstance(x[5], str) else eval(x[-1])
        ops, nanc = gen_ops(ctx, opt)
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        fixed, rest, imag = pf
        r = walsh_exhaust(fixed, rest, extra=1, cap=300000)
        wi = min(walsh_improve(fixed, rest, 1, iters=6, seed=s)[0] for s in range(3))
        we = r[0][0] if r else None
        print(key, x[0], "frame", cx_cost(ops), "walk(json)", x[2], "improve", wi, "exhaust", we, "nv", r[2] if r else None, flush=True)
    print(key, "%.0fs" % (time.time() - t0))
