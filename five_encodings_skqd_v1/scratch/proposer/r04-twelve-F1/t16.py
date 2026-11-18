from feas import *
import itertools
ctx = ctxs()[0]
S = np.asarray(ctx.states, dtype=np.int64)
h = PAR.HINTS[0]
ops = PAR.P_ops(h['kinds'], h['sw'], h['extra'])
pos, _ = trace2(ops, S)
fin = pos[-1]
an = ((1 - (fin >> 1) & 1) & (1 - (fin >> 3) & 1))
cols = [np.ones(len(S), dtype=np.int64), an]
for p in range(len(pos)):
    for w in range(7):
        cols.append((pos[p] >> w) & 1)
for coef, name in ((1, 'odd'), (2, 'even')):
    A = (coef * np.array(cols).T) % 8
    A[:, 0] = 1  # constant: global phase, any value
    names = {1: 'x1', 2: 'y0', 3: 'y1', 5: 'qm', 7: 'an'}
    ok = []
    for k in range(1, 6):
        for sub in itertools.combinations([1, 2, 3, 5, 7], k):
            par = np.zeros(len(S), dtype=np.int64)
            for q in sub: par ^= (an if q == 7 else (fin >> q) & 1)
            g = 4 * (par & ((fin >> 6) & 1))
            if PAR.solve_mod8(A, g % 8) is not None: ok.append([names[q] for q in sub])
    print(name, ok)
