import sys, itertools, numpy as np, harness, dev, ast
case = sys.argv[1]; cfg = ast.literal_eval(sys.argv[2]); K = int(sys.argv[3])
ctx = harness.ctxs(0.37, [case])[0]
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
p = dev.frame_eval(ctx, cfg, st, h, light=True)
print('plan', p['cost'], len(p['sup']), p['end'])
V = dev.simulate(st, p['N'], p['W'])
typ, D = dev.pivot_D(V, h, ctx.roles['link'])
others = p['others']; k = len(others)
Dr = {}
for k_, val in D.items():
    Dr[sum(((k_ >> w) & 1) << i for i, w in enumerate(others))] = val
xs = sorted(Dr); b = np.array([Dr[x] for x in xs])
Wm = dev.walsh_matrix(k)[:, xs].T
# ends from frame_eval: recompute quickly by re-running with access -> approximate: use p's end set unknown; take all singles
best = {}
cnt = 0
for sup in itertools.combinations(range(1 << k), K):
    M = Wm[:, sup]
    sol = np.linalg.lstsq(M, b, rcond=None)[0]
    if np.max(np.abs(M @ sol - b)) > 1e-9: continue
    cnt += 1
    for e in [0] + [1 << i for i in range(k)]:
        c, o, ee = dev.open_tour(list(sup), [e])
        best.setdefault(e, []).append((c, sup))
print('feasible', cnt)
for e in sorted(best):
    l = sorted(best[e])[:3]
    print(e, l)
