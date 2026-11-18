import sys, time, json
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
for key in sys.argv[1:]:
    c = [c for c in t.cases("full") if c.key == key][0]
    ctx = c.context(0.37)
    dims = space(ctx)
    nrot = len(dims['ryp'][0])
    fx = dict(nL=0, nM=0, kc=1, sw=0, pf=1, rres=tuple([None]*nrot), ryp=tuple([1]*nrot))
    st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
    t0 = time.time(); res = []; cnt = 0
    for kc in (0, 1):
      fx['kc'] = kc
      for opt, ops, nanc in variants(ctx, fix=fx):
        cnt += 1
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        if pf is None: continue
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, 0)
        res.append((2 * cx_cost(ops) + wc, cx_cost(ops), wc, nanc, repr(opt)))
    res.sort()
    print(key, cnt, len(res), "%.0fs" % (time.time() - t0), res[:3], flush=True)
