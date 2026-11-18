from feas import *
import itertools, json, time
ctx = ctxs()[0]
S, h1, comps, cent = prep(ctx)
sup = json.load(open('support_by_sign.json'))
def reorder(ops):
    o = list(ops); x = o.pop(6); o.insert(8, x); return o
t0 = time.time(); good = []
for kinds in itertools.product(['rccx', 'rccxc'], repeat=5):
    for sw in itertools.product([0, 1], repeat=5):
        ops = reorder(PAR.P_ops(kinds, sw))
        A, Sg, r, names = system2(ops, S, comps, cent, odd=True)
        if PAR.solve_mod8(np.concatenate([A, Sg], axis=1), r) is None: continue
        ss = sign_set(A, Sg, r, fixed0=0)
        best = min(sup[''.join(map(str, s))][0] for s in ss)
        good.append((best, kinds, sw, len(ss), [''.join(map(str, s)) for s in ss if sup[''.join(map(str, s))][0] == best]))
good.sort()
print(time.time() - t0)
import collections
print(collections.Counter(g[0] for g in good))
for g in good[:6]: print(g)
json.dump(good, open('good_reorder.json', 'w'))
