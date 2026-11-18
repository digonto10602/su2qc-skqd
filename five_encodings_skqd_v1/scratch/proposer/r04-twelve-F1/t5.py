from walsh import *
from tsp import tsp
import numpy as np, itertools, time
f = np.load('f_parent.npy')
res = min_support(f)
print([len(r) for r in res])
best = None
t0 = time.time()
for combo in itertools.product(*res):
    masks = []
    for c, A, B in combo:
        masks += [m for m in A] + [m | 64 for m in B]
    c1, p1 = tsp(masks, True); c2, p2 = tsp(masks, False)
    if best is None or (c1, c2) < best[:2]:
        best = (c1, c2, sorted(masks), p1, p2); print(best, flush=True)
print(time.time()-t0)
