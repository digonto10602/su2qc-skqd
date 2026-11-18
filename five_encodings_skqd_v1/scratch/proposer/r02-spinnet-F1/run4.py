import sys, time, json
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
for key in sys.argv[1:]:
    c = [c for c in t.cases("full") if c.key == key][0]
    ctx = c.context(0.37)
    dims = space(ctx)
    nrot = len(dims['ryp'][0])
    fx = dict(nL=0, nM=0, kc=1, sw=0, pf=1, rres=tuple([None]*nrot), ryp=tuple([0]*nrot), oq=1)
    st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
    t0 = time.time(); res = []; cnt = 0
    for oq in (1, 2):
      fx['oq'] = oq
      for opt, ops, nanc in variants(ctx, fix=fx):
        if any(f[0] == 'xor' and len(f) == 4 for f in opt['fl']): continue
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
    print(key, cnt, len(res), "%.0fs" % (time.time() - t0), out[0][:5] if out else None, out[0][5] if out else '', flush=True)
    if out:
        json.dump(out, open('scratch/proposer/r02-spinnet-F1/res4_%s.json' % key, 'w'))
