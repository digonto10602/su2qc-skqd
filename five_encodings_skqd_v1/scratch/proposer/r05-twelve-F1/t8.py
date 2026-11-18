exec(open('t5.py').read().split('cnt = collections')[0])
import time
t0 = time.time()
for kinds, sw in [(hint['kinds'], hint['sw']), (('rccx',)*5, (0,)*5)]:
    ops = P4.P_ops(kinds, sw)
    A, Sg, r, names = sysm(ops, hint['sign'])
    par = r % 2
    cols = np.nonzero(((A % 2) == par[:, None]).all(axis=0))[0]
    M = np.concatenate([(2 * A) % 8, Sg], axis=1)
    for c in cols:
        for v in (1, 3, 5, 7):
            u = np.zeros(A.shape[1], dtype=np.int64); u[c] = v
            rem = (r - A @ u) % 8
            a = P4.solve_mod8(M, rem) is not None
            rr = (rem - Sg @ np.array(hint['sign'])) % 8
            b = P4.solve_mod8((2 * A) % 8, rr) is not None
            if a or b: print(kinds, sw, names[c], v, 'anysign', a, 'hintsign', b)
print(time.time() - t0)
