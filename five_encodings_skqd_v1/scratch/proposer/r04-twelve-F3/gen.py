import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from ev import *
from drive import OPS
from openpath import opt_open
import time, pickle
t0 = time.time()
ops = OPS
tofi = [i for i, o in enumerate(ops) if o[0] in ('ccx', 'cch', 'rccx')]
cheap = {'ccx': ['rccx', 'rccx2'], 'cch': ['rel4', 'rel4c'], 'rccx': ['rccx', 'rccx2']}
sy = System(ops, {i: cheap[ops[i][0]] for i in tofi})
cosets = {}
for assign in itertools.product(*[cheap[ops[i][0]] for i in tofi]):
    a = dict(zip(tofi, assign)); s = sy.solve(a)
    if s is None: continue
    x0, gens, s0, sb = s
    key = tuple(int(v) for v in s0)
    cosets.setdefault(key, a)
print('cosets', len(cosets), 'sb', len(sb), time.time()-t0, flush=True)
# lam for the first assignment, then flips via s0 differences
a_ref = next(iter(cosets.values())); x_ref, _, s_ref, sb = sy.solve(a_ref)
lam = lam_for(ops, sy, a_ref, x_ref)
allpat = {}
for s0key, a in cosets.items():
    for bits in itertools.product((0, 1), repeat=len(sb)):
        f = (np.array(s0key) + sum(b * v for b, v in zip(bits, sb))) % 2
        rel = tuple(int(v) for v in (f - s_ref) % 2)
        if rel in allpat or tuple(1 - v for v in rel) in allpat: continue
        allpat[rel] = (a, tuple(int(v) for v in f))
print('patterns', len(allpat), flush=True)
res = []
for rel, (a, f) in allpat.items():
    l2 = {s: complex(v) for s, v in lam.items()}
    for s, r in zip(sy.bright, rel):
        if r: l2[s] = -l2[s]
    sup = muxfit.irl1(l2, restarts=2, seed=1)
    if len(sup) > 18: continue
    best = min(opt_open(sup, s_, e_, restarts=6) + (s_, e_) for s_ in (0, 2, 4, 6) for e_ in (0, 2, 4, 6))
    res.append((best[0], len(sup), rel, a, f, sup, best))
    if time.time() - t0 > 100: break
res.sort(key=lambda r: (r[0], r[1]))
print([(r[0], r[1]) for r in res[:10]], time.time()-t0)
pickle.dump((res[:10], sy.bright), open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/gen.pkl', 'wb'))
