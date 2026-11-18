from feas import *
import itertools
ctx = ctxs()[0]
S, h1, comps, cent = prep(ctx)
def reorder(ops):
    # move op index 6 (cx(4,3)) after op index 8 (cx(2,3))
    o = list(ops); x = o.pop(6); o.insert(8, x); return o
cnt = 0
for kinds in itertools.product(['rccx', 'rccxc'], repeat=5):
    for sw in itertools.product([0, 1], repeat=5):
        ops = reorder(PAR.P_ops(kinds, sw))
        A, Sg, r, names = system2(ops, S, comps, cent, odd=True)
        k = PAR.solve_mod8(np.concatenate([A, Sg], axis=1), r)
        if k is not None:
            cnt += 1
            if cnt <= 5: print('feasible', kinds, sw)
print('feasible count', cnt)
