from t2 import *
import numpy as np
ctx = ctxs()[0]; hint = PAR.HINTS[0]
S = np.asarray(ctx.states, dtype=np.int64)
ops = PAR.P_ops(hint['kinds'], hint['sw'], hint.get('extra', ()))
pos, ph = PAR.trace(ops, S)
fin = pos[-1]
an = (1 - (fin >> 1) & 1) & (1 - (fin >> 3) & 1)
vecs = [np.ones(len(S), dtype=np.uint8), an.astype(np.uint8)]
for p in pos:
    for w in range(7):
        vecs.append(((p >> w) & 1).astype(np.uint8))
def rank(vs):
    M = np.array(vs, dtype=np.uint8) % 2; r = 0; M = M.copy()
    rows, cols = M.shape
    for c in range(cols):
        piv = None
        for i in range(r, rows):
            if M[i, c]: piv = i; break
        if piv is None: continue
        M[[r, piv]] = M[[piv, r]]
        for i in range(rows):
            if i != r and M[i, c]: M[i] ^= M[r]
        r += 1
    return r
r0 = rank(vecs); print('span rank', r0)
w = lambda k: ((fin >> k) & 1) if k < 7 else an
names = {1: 'x1', 2: 'y0', 3: 'y1', 5: 'qm', 7: 'an'}
import itertools
for k in range(1, 6):
    for sub in itertools.combinations([1, 2, 3, 5, 7], k):
        par = np.zeros(len(S), dtype=np.int64)
        for q in sub: par ^= w(q)
        fs = (par & ((fin >> 6) & 1)).astype(np.uint8)
        ok = rank(vecs + [fs]) == r0
        if ok: print('absorbable stray CZ(parity', [names[q] for q in sub], ', qj)')
