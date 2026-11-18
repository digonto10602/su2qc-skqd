import sys, time, json
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
key = sys.argv[1]; nh = int(sys.argv[2]) if len(sys.argv) > 2 else 1
c = [c for c in t.cases("full") if c.key == key][0]
ctx = c.context(0.37)
st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
d = json.load(open('scratch/proposer/r02-spinnet-F1/res5_%s.json' % key))
t0 = time.time()
for x in d[:nh]:
    opt = eval(x[-1])
    ops, nanc = gen_ops(ctx, opt)
    n = ctx.n_data + nanc
    base = x[0]
    lib = []
    for i in range(n):
        for j in range(n):
            if i == j: continue
            lib.append(('cx', i, j)); lib.append(('ch', i, j))
            if i < j: lib.append(('cz', i, j))
    pos = sorted(set([0, len(ops)] + [k + 1 for k, o in enumerate(ops) if o[0] in ('cx', 'cz', 'ch')]))
    found = []
    # deletions
    for k, o in enumerate(ops):
        if o[0] in ('cx', 'cz', 'ch'):
            new = ops[:k] + ops[k + 1:]
            pf = pivot_fixed(run(start(st), new), L, n, hz, len(st))
            if pf is None: continue
            wc, terms = walsh_solve(pf[0], pf[1], 0)
            tot = 2 * cx_cost(new) + wc
            if tot < base: found.append((tot, 'del', k, o))
    for p in pos:
        for g in lib:
            new = ops[:p] + [g] + ops[p:]
            pf = pivot_fixed(run(start(st), new), L, n, hz, len(st))
            if pf is None: continue
            wc, terms = walsh_solve(pf[0], pf[1], 0)
            tot = 2 * cx_cost(new) + wc
            if tot <= base: found.append((tot, 'ins', p, g, wc))
    found.sort()
    print(key, base, "found", found[:8], "%.0fs" % (time.time() - t0), flush=True)
