from gmodel import *
import itertools, time
pos, _ = PAR.trace(ops, S)
funcs = {}
for p in range(len(pos)):
    for w in range(7):
        v = tuple(((pos[p] >> w) & 1).astype(int))
        funcs.setdefault(v, (p, w))
keys = [None] + list(funcs)
prods = []
for i, op in enumerate(ops):
    if op[0] != 'tof': continue
    _, c1, p1, c2, p2, t, kd = op
    a = ((pos[i] >> c1) & 1) ^ (1 - p1); b = ((pos[i] >> c2) & 1) ^ (1 - p2)
    prods.append((i, a & b))
for i, pr in prods:
    for k in keys:
        for neg in (0, 1):
            g = pr ^ (0 if k is None else np.array(k)) ^ neg
            if pivot_table(frame_V(g)) is not None: print('HIT', i, funcs.get(k), neg)
print('done')
