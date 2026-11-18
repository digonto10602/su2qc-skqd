import sys, time, json
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
key = sys.argv[1]; fl = eval(sys.argv[2])
c = [c for c in t.cases("full") if c.key == key][0]
ctx = c.context(0.37)
dims = space(ctx)
nrot = len(dims['ryp'][0])
fx = dict(fl=fl, rres=tuple([None]*nrot), ryp=tuple([0]*nrot))
st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
t0 = time.time(); res = []; cnt = 0
for opt, ops, nanc in variants(ctx, fix=fx):
    cnt += 1
    pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
    if pf is None: continue
    wc, terms = walsh_solve(pf[0], pf[1], 0)
    res.append((2 * cx_cost(ops) + wc, len(terms), nanc, opt, pf[0], pf[1], ops))
res.sort(key=lambda r: (r[0], r[1]))
out = []
for r in res[:30]:
    wc, terms = walsh_improve(r[4], r[5], 1)
    out.append((2 * cx_cost(r[6]) + wc, len(terms), 0, r[2], repr(r[3])))
out.sort()
print(key, cnt, len(res), "%.0fs" % (time.time() - t0), out[0][:4], out[0][4], flush=True)
json.dump(out, open('scratch/proposer/r02-spinnet-F1/res7_%s.json' % key, 'w'))
