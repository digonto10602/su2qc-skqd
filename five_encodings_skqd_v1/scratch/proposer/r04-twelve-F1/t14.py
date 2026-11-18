from feas import *
import itertools
ctx = ctxs()[0]
S = np.asarray(ctx.states, dtype=np.int64)
ops = PAR.P_ops(PAR.HINTS[0]['kinds'], PAR.HINTS[0]['sw'])
pos, _ = trace2(ops, S)
fin = pos[-1]
an = ((1 - (fin >> 1) & 1) & (1 - (fin >> 3) & 1)).astype(np.uint8)
funcs = {}
for p in range(len(pos)):
    for w in range(7):
        v = tuple(((pos[p] >> w) & 1).astype(np.uint8))
        funcs.setdefault(v, (p, w))
print('distinct wire-time functions', len(funcs))
one = tuple([1] * len(S))
keys = list(funcs)
A = tuple(an)
for k in range(1, 4):
    found = []
    for comb in itertools.combinations(keys, k):
        v = np.bitwise_xor.reduce(np.array(comb), axis=0)
        if tuple(v) == A or tuple(v ^ 1) == A:
            found.append([funcs[c] for c in comb])
    print(k, len(found), found[:5])
    if found: break
for i, op in enumerate(ops):
    if op[0] != 'tof': continue
    _, c1, p1, c2, p2, t, kd = op
    a = ((pos[i] >> c1) & 1) ^ (1 - p1); b = ((pos[i] >> c2) & 1) ^ (1 - p2)
    prod = (a & b).astype(np.uint8)
    print(i, op, 'equal an:', np.array_equal(prod, an), 'diff count', int(np.sum(prod != an)))
