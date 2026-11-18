from feas import *
import itertools, json, time
cs = ctxs()
hs = [prep(c)[1] for c in cs]
print('h1 identical across cases:', all(np.allclose(hs[0], h) for h in hs[1:]))
ctx = cs[0]
S, h1, comps, cent = prep(ctx)
def reorder(ops):
    o = list(ops); x = o.pop(6); o.insert(8, x); return o
sign = tuple(map(int, '0111110111110'))
def min_odd(kinds, sw, maxw=4, tlim=60):
    ops = reorder(PAR.P_ops(kinds, sw))
    A, Sg, r, names = system2(ops, S, comps, cent, odd=True)
    rr = (r - Sg @ np.array(sign)) % 8
    if PAR.solve_mod8(A, rr) is None: return None
    # distinct columns
    cols = {}
    for j in range(A.shape[1]):
        cols.setdefault(tuple(A[:, j]), j)
    idx = list(cols.values())
    t0 = time.time()
    for w in range(0, maxw + 1):
        for sub in itertools.combinations(idx, w):
            for signs in itertools.product([1, 7], repeat=w):  # T or Tdg
                u = np.zeros(A.shape[1], dtype=np.int64)
                for j, s in zip(sub, signs): u[j] = s
                rem = (rr - A @ u) % 8
                if (rem % 2).any(): continue
                k2 = PAR.solve_mod8((2 * A) % 8, rem)
                if k2 is not None:
                    k = (u + 2 * k2) % 8
                    return w, {names[j]: int(k[j]) for j in range(len(k)) if k[j]}, ops
            if time.time() - t0 > tlim: return ('timeout', w)
    return None
par_kinds = ('rccxc', 'rccxc', 'rccxc', 'rccxc', 'rccx')
res = min_odd(par_kinds, (0, 0, 0, 0, 0))
print(res[0], res[1] if res else None)
