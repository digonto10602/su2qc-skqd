from gmodel import *
import itertools, time
pos, _ = PAR.trace(ops, S)
funcs = {}
for p in range(len(pos)):
    for w in range(7):
        v = tuple(((pos[p] >> w) & 1).astype(int))
        funcs.setdefault(v, (p, w))
keys = list(funcs); print(len(keys))
t0 = time.time(); hits = []
for k in range(1, 4):
    for comb in itertools.combinations(keys, k):
        v = np.bitwise_xor.reduce(np.array(comb), axis=0)
        for neg in (0, 1):
            g = v ^ neg
            tb = pivot_table(frame_V(g))
            if tb is not None:
                hits.append((k, [funcs[c] for c in comb], neg)); print('HIT', k, [funcs[c] for c in comb], neg, flush=True)
    print('k', k, 'done', time.time() - t0, flush=True)
    if time.time() - t0 > 90: break
