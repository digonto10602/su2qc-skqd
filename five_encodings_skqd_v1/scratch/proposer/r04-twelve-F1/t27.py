from common import *
import itertools
prog = load(ROOT + 'compress/programs/twelve-hop/F1/004-free-cs-exact-tour.py', 'p4')
ctx = ctxs()[0]
S = np.asarray(ctx.states, dtype=np.int64)
h = prog.HINTS[0]
ops = prog.P_ops(h['kinds'], h['sw'])
pos, _ = prog.trace(ops, S)
fin = pos[-1]
an = ((1 - (fin >> 1) & 1) & (1 - (fin >> 3) & 1))
cols = [np.ones(len(S), dtype=np.int64), an]
for p in range(len(pos)):
    for w in range(7):
        cols.append((pos[p] >> w) & 1)
A = np.array(cols).T % 8
names = {1: 'x1', 2: 'y0', 3: 'y1', 5: 'qm', 7: 'an'}
for k in range(1, 6):
    for sub in itertools.combinations([1, 2, 3, 5, 7], k):
        par = np.zeros(len(S), dtype=np.int64)
        for q in sub: par ^= (an if q == 7 else (fin >> q) & 1)
        g = 4 * (par & ((fin >> 6) & 1))
        if prog.solve_mod8(A, g % 8) is not None: print('absorbable', [names[q] for q in sub])
