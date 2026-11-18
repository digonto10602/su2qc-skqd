import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from ev import *
from drive import OPS
import pickle
res, bright = pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/gen.pkl', 'rb'))
ops = OPS
tofi = [i for i, o in enumerate(ops) if o[0] in ('ccx', 'cch', 'rccx')]
cheap = {'ccx': ['rccx', 'rccx2'], 'cch': ['rel4', 'rel4c'], 'rccx': ['rccx', 'rccx2']}
sy = System(ops, {i: cheap[ops[i][0]] for i in tofi})
assert list(sy.bright) == list(bright)
best = None
for r in res[:3]:
    cost, n, rel, a, f, sup, (pc_, path, s_, e_) = r
    # try every assignment giving this pattern (f), pick min T
    for assign in itertools.product(*[cheap[ops[i][0]] for i in tofi]):
        aa = dict(zip(tofi, assign))
        out = solve_pattern(sy, aa, list(f))
        if out is None: continue
        x, sc = out
        tcount = sc[0] + sum(1 for i in tofi if True) * 0
        key = (cost, sc)
        if best is None or key < best[0]: best = (key, aa, x, r)
print(best[0])
key, aa, x, r = best
kinds = [aa.get(i, exact_kind(o)) for i, o in enumerate(ops)]
ph = phases_of(x, sy.var)
V = frame_U(ops, kinds, ph)
lam, bad, occ = pivot(V)
p0 = cmath.phase(max(lam.values(), key=abs)); lam = {s: v*np.exp(-1j*p0) for s, v in lam.items()}
print('bad', bad, 'imag', max(abs(v.imag) for v in lam.values()))
print('KINDS', [aa[i] for i in tofi])
print('PHASES', sorted((p, w, k) for p, l in ph.items() for w, k in l))
cost, n, rel, a, f, sup, (pc_, path, s_, e_) = r
print('MASKS', sorted(sup)); print('PATH', path, 'cost', pc_, s_, e_)
