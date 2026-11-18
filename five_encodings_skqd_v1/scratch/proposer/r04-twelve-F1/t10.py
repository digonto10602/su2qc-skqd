from feas import *
import itertools, time, json
ctx = ctxs()[0]
S, h1, comps, cent = prep(ctx)
t0 = time.time(); res = {}
for kinds in itertools.product(['rccx', 'rccxc'], repeat=5):
    for sw in itertools.product([0, 1], repeat=5):
        ops = PAR.P_ops(kinds, sw)
        A, Sg, r = system(ops, S, comps, cent)
        ss = sign_set(A, Sg, r, fixed0=0)
        if ss: res[str((kinds, sw))] = ss
print(len(res), time.time() - t0)
json.dump(res, open('feas_noextra.json', 'w'))
for k, v in list(res.items())[:5]: print(k, v)
