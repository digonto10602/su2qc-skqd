exec(open('t5.py').read().split('cnt = collections')[0])
import time
t0 = time.time(); hist = collections.Counter(); found = []
for kinds in itertools.product(('rccx', 'rccxc'), repeat=5):
    for sw in itertools.product((0, 1), repeat=5):
        ops = P4.P_ops(kinds, sw)
        A, Sg, r, names = sysm(ops, hint['sign'])
        par = r % 2
        cols = np.nonzero(((A % 2) == par[:, None]).all(axis=0))[0]
        hist[len(cols)] += 1
        if len(cols): found.append((kinds, sw, [names[c] for c in cols]))
print(hist, time.time() - t0)
print(found[:5])
