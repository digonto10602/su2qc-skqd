from feas import *
import itertools, time, json, sys
ctx = ctxs()[0]
S, h1, comps, cent = prep(ctx)
t0 = time.time(); res = {}
part = int(sys.argv[1]); nparts = int(sys.argv[2])
allv = list(itertools.product(itertools.product(['rccx', 'rccxc'], repeat=5), itertools.product([0, 1], repeat=5)))
for idx, (kinds, sw) in enumerate(allv):
    if idx % nparts != part: continue
    ops = PAR.P_ops(kinds, sw)
    A, Sg, r = system(ops, S, comps, cent)
    pos, _ = PAR.trace(ops, S)
    # extra columns: CZ(a,b) at every position (coefficient 4 * a b), CS: 2 * a b
    ext = []; names = []
    for p in range(len(pos)):
        for a, b in itertools.combinations(range(7), 2):
            v = PAR.bit(pos[p], a) * PAR.bit(pos[p], b)
            ext.append(v); names.append((p, a, b))
    ext = np.array(ext).T  # codes x extras
    rows = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            rows.append(ext[s] - ext[s0])
    E = np.array(rows) % 8
    k4 = PAR.solve_mod8(np.concatenate([A, Sg, 4 * E % 8], axis=1), r)
    k2 = PAR.solve_mod8(np.concatenate([A, Sg, 2 * E % 8], axis=1), r)
    res[str((kinds, sw))] = (k4 is not None, k2 is not None)
print(sum(v[0] for v in res.values()), sum(v[1] for v in res.values()), len(res), time.time() - t0)
json.dump(res, open(f'screen_{part}.json', 'w'))
