from lib import *
import collections
t0 = time.time(); n = 0; found = 0
for swap45 in (0, 1):
  for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
    for sw in itertools.product((0, 1), repeat=5):
        ops = P4.P_ops(kinds, sw)
        if swap45: ops[11], ops[12] = ops[12], ops[11]
        A, Sg, r, names = sysr(ops)
        M = np.concatenate([A, Sg], axis=1)
        if P4.solve_mod8(M, r) is None: continue
        n += 1
        par = r % 2
        cols = np.nonzero(((A % 2) == par[:, None]).all(axis=0))[0]
        M2 = np.concatenate([(2 * A) % 8, Sg], axis=1)
        for c in cols:
            for v in (1, 3, 5, 7):
                u = np.zeros(A.shape[1], dtype=np.int64); u[c] = v
                if P4.solve_mod8(M2, (r - A @ u) % 8) is not None: found += 1
print('solvable configs', n, 'weight-1 odd solutions', found, round(time.time() - t0, 1))
