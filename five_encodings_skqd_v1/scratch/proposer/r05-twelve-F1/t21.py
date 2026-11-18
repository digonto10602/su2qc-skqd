from lib import *
import pickle
best = pickle.load(open('best_2.pkl', 'rb'))
g3 = best[-1]
i0 = g3.index(('h', 6))
seq = []
inside = False; cnt = 0
for g in g3:
    if g == ('h', 6):
        cnt += 1; continue
    if cnt == 1 and 6 in wires(g):
        if g[0] == 'cx': seq.append(g[1])
        elif g[0] == 'rz': seq.append(('R', g[2]))
print(len(seq))
# convert rz angle to mask by tracking
mw = [0, 1, 2, 4, 5, 7]
cur = 0; out = []
for x in seq:
    if isinstance(x, tuple): out.append(-cur)
    else: cur ^= 1 << mw.index(x); out.append(x)
print(out, cur)
