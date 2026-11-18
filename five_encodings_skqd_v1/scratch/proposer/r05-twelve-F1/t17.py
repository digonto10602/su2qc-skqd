from lib import *
import collections
cnt = collections.Counter()
for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
    for sw in itertools.product((0, 1), repeat=5):
        b = P4.P_ops(kinds, sw)
        # b: 0 cx60,1 cx01,2 cx45,3 tof4,4 cx45,5 cx05,6 tof2,7 cx23,8 cx43,9 cx52,10 tof5,11 tof0,12 tof0
        for name, order in (('52first', [0, 1, 2, 3, 4, 5, 9, 6, 7, 8, 10, 11, 12]), ('52first_sw', [0, 1, 2, 3, 4, 5, 9, 6, 7, 8, 10, 12, 11])):
            ops = [b[i] for i in order]
            A, rr, names = sysm(ops, hint['sign'])
            okh = P4.solve_mod8(A, rr) is not None
            A2, Sg, r, names = sysr(ops)
            oka = P4.solve_mod8(np.concatenate([A2, Sg], axis=1), r) is not None
            cnt[(name, okh, oka)] += 1
print(cnt)
