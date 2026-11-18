from search import *
ops = P4.P_ops(hint['kinds'], hint['sw'])
for i, o in enumerate(ops): print(i, o)
A, rr, names = sysm(ops, hint['sign'])
odd = [(4, 4, 5), (8, 3, 1)]
u = np.zeros(A.shape[1], dtype=np.int64)
for p, w, v in odd: u[names.index((p, w))] = v
rem = (rr - A @ u) % 8
c12 = names.index((12, 0))
keep = [i for i in range(A.shape[1]) if i != c12]
print('force (12,0)=0 :', P4.solve_mod8((2 * A[:, keep]) % 8, rem) is not None)
rem4 = (rem - 4 * A[:, c12]) % 8
print('force (12,0)=4 :', P4.solve_mod8((2 * A[:, keep]) % 8, rem4) is not None)
# generic: is column (12,0) even needed? check any-config
cnt = collections.Counter() if False else {}
import collections
cnt = collections.Counter()
for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
    for sw in itertools.product((0, 1), repeat=5):
        ops = P4.P_ops(kinds, sw)
        A, rr, names = sysm(ops, hint['sign'])
        okany = P4.solve_mod8(A, rr) is not None
        if not okany: continue
        c12 = names.index((12, 0)); keep = [i for i in range(A.shape[1]) if i != c12]
        cnt[P4.solve_mod8(A[:, keep], rr) is not None] += 1
print(cnt)
