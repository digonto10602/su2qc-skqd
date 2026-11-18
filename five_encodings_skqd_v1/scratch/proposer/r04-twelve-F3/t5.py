import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from ev import *
from drive import OPS
import time, pickle
from scipy.optimize import linprog
ops = OPS
tofi = [i for i, o in enumerate(ops) if o[0] in ('ccx', 'cch', 'rccx')]
a = dict(zip(tofi, ('rccx', 'rel4', 'rccx', 'rel4', 'rel4', 'rccx', 'rccx', 'rccx')))
sy = System(ops, {i: [a[i]] for i in tofi})
x0, gens, s0, sb = sy.solve(a)
lam = lam_for(ops, sy, a, x0)
A, r = muxfit.rows_of({s: complex(v) for s, v in lam.items()})
ks = sorted(lam); bidx = [ks.index(s) for s in sy.bright]
def l1sup(flip, iters=6):
    rr = r.copy()
    for i, f in zip(bidx, flip):
        if f: rr[i] = -rr[i]
    n = A.shape[1]; w = np.ones(n)
    for it in range(iters):
        res = linprog(np.concatenate([w, w]), A_eq=np.hstack([A, -A]), b_eq=rr, bounds=(0, None), method='highs')
        c = res.x[:n] - res.x[n:]; w = 1.0 / (np.abs(c) + 1e-3)
    return int((np.abs(c) > 1e-7).sum())
t0 = time.time()
print(l1sup([0]*13), time.time()-t0, flush=True)
res = {}
for k, bits in enumerate(itertools.product((0,1), repeat=12)):
    flip = (0,) + bits
    res[flip] = l1sup(flip)
    if time.time() - t0 > 100: break
pickle.dump(res, open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/allsign_part.pkl', 'wb'))
v = sorted(res.items(), key=lambda kv: kv[1])
print(len(res), v[:10], flush=True)
