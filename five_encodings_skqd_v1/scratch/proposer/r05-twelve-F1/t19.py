from lib import *
import pickle
best = pickle.load(open('best_2.pkl', 'rb'))
g3 = best[-1]
d = [0] * 8; lay = []
for g in g3:
    ws = wires(g); m = max(d[w] for w in ws) + 1
    for w in ws: d[w] = m
    lay.append(m)
hs = [lay[i] for i, g in enumerate(g3) if g == ('h', 6)]
rz = [lay[i] for i, g in enumerate(g3) if g[0] == 'rz']
print('h6 layers', hs, 'rz first/last', min(rz), max(rz))
# wire occupancy timeline
L = max(lay)
grid = [['.'] * (L + 1) for _ in range(8)]
for g, l in zip(g3, lay):
    for w in wires(g): grid[w][l] = {'cx': 'X' if w == g[-1] else 'o'}.get(g[0], g[0][0])
for w in range(8): print(w, ''.join(grid[w][1:]))
