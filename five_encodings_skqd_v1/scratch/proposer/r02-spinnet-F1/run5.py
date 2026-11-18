import sys, time, json
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")

def tcount(ops):
    n = 0
    for o in ops:
        if o[0] in ('t', 'tdg'): n += 1
        if o[0] == 'ch': n += 2
    return n

for key in sys.argv[1:]:
    c = [c for c in t.cases("full") if c.key == key][0]
    ctx = c.context(0.37)
    dims = space(ctx)
    nrot = len(dims['ryp'][0])
    three = len(dims['fl'][0]) > 0
    fixes = []
    if three:
        for oq in ((1, 2) if any(len(o) == 2 for o in ([analyse(ctx)[3], analyse(ctx)[4]])) else (0,)):
            fixes.append(dict(nL=0, nM=0, kc=1, sw=0, pf=1, rres=tuple([None]*nrot), ryp=tuple([0]*nrot), oq=oq))
    else:
        fixes.append(dict(rres=(), ryp=(), oq=0))
    st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
    t0 = time.time(); res = []; cnt = 0
    for fx in fixes:
      for opt, ops, nanc in variants(ctx, fix=fx):
        if any(f[0] == 'xor' and len(f) == 4 for f in opt['fl']): continue
        if any(f[0] == 'anc' and len(f) == 3 for f in opt['fl']): continue
        cnt += 1
        pf = pivot_fixed(run(start(st), ops), L, ctx.n_data + nanc, hz, len(st))
        if pf is None: continue
        fixed, rest, imag = pf
        wc, terms = walsh_solve(fixed, rest, 0)
        res.append((2 * cx_cost(ops) + wc, len(terms), nanc, opt, fixed, rest, ops))
    res.sort(key=lambda r: (r[0], r[1], r[2]))
    out = []
    seen = 0
    for r in res[:40]:
        wc, terms = walsh_improve(r[4], r[5], 1)
        cx = 2 * cx_cost(r[6]) + wc
        out.append((cx, len(terms), 2 * tcount(r[6]), r[2], repr(r[3])))
    out.sort()
    print(key, cnt, len(res), "%.0fs" % (time.time() - t0), out[0][:4], out[0][4], flush=True)
    json.dump(out, open('scratch/proposer/r02-spinnet-F1/res5_%s.json' % key, 'w'))
