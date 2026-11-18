from gtsp import *
import time, itertools
sup = [2, 6, 7, 18, 22, 23, 32, 38, 39, 48, 54, 55, 67, 83, 97, 113]
I = [1 << i for i in range(7)]
def F_of(cxs):
    F = list(I)
    for a, b in cxs:   # apply CX(a->b): content of b ^= content of a
        F[b] ^= F[a]
    return F
singles = [(a, b) for a in range(7) for b in range(7) if a != b and b != 3]
t0 = time.time(); res = []
cand = [(0, 6), (6, 0), (1, 5), (5, 1), (2, 1), (1, 2), (0, 1), (5, 4), (4, 5), (0, 2)]
for c1, c2 in itertools.combinations(cand, 2):
    frames = [I, F_of([c1]), F_of([c2]), F_of([c1, c2])]
    sw = [[0, 1, 1, 2], [1, 0, 2, 1], [1, 2, 0, 1], [2, 1, 1, 0]]
    c = gtsp(sup, frames, sw)
    res.append((c, c1, c2))
    if time.time() - t0 > 100: break
res.sort(); print(res[:8], len(res), time.time() - t0)
