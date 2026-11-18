from search import *
import collections
def P_ops_sw(kinds, sw, swap45):
    ops = P4.P_ops(kinds, sw)
    if swap45: ops[11], ops[12] = ops[12], ops[11]
    return ops
cnt = collections.Counter(); ex = []
for swap45 in (0, 1):
    for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
        for sw in itertools.product((0, 1), repeat=5):
            ops = P_ops_sw(kinds, sw, swap45)
            A, rr, names = sysm(ops, hint['sign'])
            if P4.solve_mod8(A, rr) is None: cnt[(swap45, 'unsolv')] += 1; continue
            c12 = names.index((12, 0)); keep = [i for i in range(A.shape[1]) if i != c12]
            ok0 = P4.solve_mod8(A[:, keep], rr) is not None
            ok4 = P4.solve_mod8(A[:, keep], (rr - 4 * A[:, c12]) % 8) is not None
            cnt[(swap45, ok0, ok4)] += 1
            if ok0 or ok4: ex.append((swap45, kinds, sw, ok0, ok4))
print(cnt); print(ex[:4])
