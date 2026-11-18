from feas import *
import itertools
ctx = ctxs()[0]
S, h1, comps, cent = prep(ctx)
def reorder(ops):
    o = list(ops); x = o.pop(6); o.insert(8, x); return o
sign = np.array(list(map(int, '0111110111110')))
cnt = 0; w1 = 0
for kinds in itertools.product(['rccx', 'rccxc'], repeat=5):
    for sw in itertools.product([0, 1], repeat=5):
        ops = reorder(PAR.P_ops(kinds, sw))
        A, Sg, r, names = system2(ops, S, comps, cent, odd=False)
        if PAR.solve_mod8(np.concatenate([A, Sg], axis=1), r) is not None: cnt += 1
        # weight-1 odd solutions with the parent sign
        A1, Sg1, r1, _ = system2(ops, S, comps, cent, odd=True)
        rr = (r1 - Sg1 @ sign) % 8
        cols = {}
        for j in range(A1.shape[1]): cols.setdefault(tuple(A1[:, j]), j)
        for j in cols.values():
            for v in (1, 7):
                rem = (rr - v * A1[:, j]) % 8
                if (rem % 2).any(): continue
                if PAR.solve_mod8((2 * A1) % 8, rem) is not None: w1 += 1; print('weight1', kinds, sw, names[j], v)
print('even-only feasible', cnt, 'weight-1 hits', w1)
