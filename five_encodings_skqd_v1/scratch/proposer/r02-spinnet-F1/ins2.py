import sys, time, json
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
t = tasks.get("spinnet-hop")
key = sys.argv[1]
c = [c for c in t.cases("full") if c.key == key][0]
ctx = c.context(0.37)
st = [int(s) for s in ctx.states]; hz = hnz(np.asarray(ctx.h)); L = ctx.roles['link']
d = json.load(open('scratch/proposer/r02-spinnet-F1/res5_%s.json' % key))
opt = eval(d[0][-1])
ops, nanc = gen_ops(ctx, opt)
n = ctx.n_data + nanc
base = d[0][0]
lib = []
for i in range(n):
    for j in range(n):
        if i == j: continue
        lib.append(('cx', i, j)); lib.append(('ch', i, j))
        if i < j: lib.append(('cz', i, j))
# top-level positions: indices not inside margolus (margolus = 22 ops starting at 'sdg' followed by 'h','t')
pos = [0]
k = 0
while k < len(ops):
    if ops[k][0] == 'sdg' and k + 2 < len(ops) and ops[k + 2][0] in ('t', 'tdg'):
        k += 22
    else:
        k += 1
    pos.append(k)
pos = sorted(set(pos))
print(key, base, "positions", len(pos), "lib", len(lib), flush=True)
t0 = time.time(); found = []
def ev(new):
    pf = pivot_fixed(run(start(st), new), L, n, hz, len(st))
    if pf is None: return None
    wc, terms = walsh_solve(pf[0], pf[1], 0)
    return 2 * cx_cost(new) + wc
cnt = 0
for i1, p1 in enumerate(pos):
    for g1 in lib:
        for p2 in pos[i1:]:
            for g2 in lib:
                new = ops[:p1] + [g1] + ops[p1:p2] + [g2] + ops[p2:]
                cnt += 1
                r = ev(new)
                if r is not None and r < base:
                    found.append((r, p1, g1, p2, g2)); print("FOUND", found[-1], flush=True)
print("done", cnt, "%.0fs" % (time.time() - t0), sorted(found)[:5])
