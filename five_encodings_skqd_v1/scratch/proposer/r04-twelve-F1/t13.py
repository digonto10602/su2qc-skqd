from feas import *
import itertools, time, json, sys
ctx = ctxs()[0]
S, h1, comps, cent = prep(ctx)
t0 = time.time(); res = []
for odd in (False, True):
  for j in range(5):
    for kj in ('rel4', 'rel4c'):
        for kinds0 in itertools.product(['rccx', 'rccxc'], repeat=4):
            kinds = list(kinds0); kinds.insert(j, kj)
            for sw in itertools.product([0, 1], repeat=5):
                if sw[j]: continue
                ops = PAR.P_ops(kinds, sw)
                A, Sg, r, _ = system2(ops, S, comps, cent, odd)
                k = PAR.solve_mod8(np.concatenate([A, Sg], axis=1), r)
                if k is not None:
                    res.append((odd, tuple(kinds), sw))
  print('odd', odd, 'feasible', sum(1 for x in res if x[0] == odd), time.time() - t0, flush=True)
json.dump(res, open('feas_rel4.json', 'w'))
print(res[:10])
