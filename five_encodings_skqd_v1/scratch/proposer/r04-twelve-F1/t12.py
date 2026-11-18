from feas import *
import itertools, time, json, sys
ctx = ctxs()[0]
S, h1, comps, cent = prep(ctx)
t0 = time.time(); res = {}
part = int(sys.argv[1]); nparts = int(sys.argv[2])
allv = list(itertools.product(itertools.product(['rccx', 'rccxc'], repeat=5), itertools.product([0, 1], repeat=5)))
nf = 0
for idx, (kinds, sw) in enumerate(allv):
    if idx % nparts != part: continue
    ops = PAR.P_ops(kinds, sw)
    A, Sg, r = system(ops, S, comps, cent)   # A has coefficient 2*bit
    pos, _ = PAR.trace(ops, S)
    # odd phases: columns bit (coefficient 1) -> A/2
    A1 = A.copy()
    # recompute rows with coefficient 1
    names = [(p, w) for p in range(len(pos)) for w in range(7)]
    Ac = np.array([PAR.bit(pos[p], w) for p, w in names]).T
    rows = []
    for ci, comp in enumerate(comps):
        s0 = comp[0]
        for s in comp[1:]:
            rows.append(Ac[s] - Ac[s0])
    A1 = np.array(rows) % 8
    ss = sign_set(A1, Sg, r, fixed0=0)
    if ss:
        nf += 1; res[str((kinds, sw))] = ss
print('feasible with T phases, no extra:', nf, time.time() - t0)
json.dump(res, open(f'feasT_{part}.json', 'w'))
