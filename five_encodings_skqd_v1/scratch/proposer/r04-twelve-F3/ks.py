import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from ev import *
from drive import FOLD_L, FOLD_R, CORE
import time, pickle
from scipy.optimize import linprog
part = int(sys.argv[1]); nparts = int(sys.argv[2])
ops = [('cx', 6, 7)] + FOLD_L + FOLD_R + CORE
tofi = [i for i, o in enumerate(ops) if o[0] in ('ccx', 'cch', 'rccx')]
a = dict(zip(tofi, ('rccx', 'rel4', 'rccx', 'rel4', 'rel4', 'rccx')))
sy = System(ops, {i: [a[i]] for i in tofi})
x0, gens, s0, sb = sy.solve(a)
kinds = [a.get(i, exact_kind(o)) for i, o in enumerate(ops)]
V = frame_U(ops, kinds, phases_of(x0, sy.var))
lam, bad, occ = pivot(V)
ph = cmath.phase(max(lam.values(), key=abs)); lam = {s: (v*np.exp(-1j*ph)).real for s, v in lam.items()}
pats = patterns(sy, sb)
W = [0, 2, 3, 4, 5, 6, 7]
def idx(s): return sum(((s >> w) & 1) << k for k, w in enumerate(W))
Afull = np.array([[(-1) ** bin(m & idx(s)).count('1') for m in range(128)] for s in range(256)], float)
def perm(gt):
    _, a_, pa, c, pc, t = gt
    return lambda s: s ^ (1 << t) if ((s >> a_) & 1) == pa and ((s >> c) & 1) == pc else s
def support(lamd, iters=1):
    spec = sorted(lamd); A = Afull[spec]; r = np.array([lamd[s] for s in spec])
    n = 128; w = np.ones(n); best = 999
    for it in range(iters):
        res = linprog(np.concatenate([w, w]), A_eq=np.hstack([A, -A]), b_eq=r, bounds=(0, None), method='highs')
        if res.status != 0: return 999
        c = res.x[:n] - res.x[n:]; best = min(best, int(np.sum(np.abs(c) > 1e-7))); w = 1 / (np.abs(c) + 1e-3)
    return best
lamp = []
for key, bits in pats:
    l2 = dict(lam)
    for s, f in zip(sy.bright, key):
        if f: l2[s] = -l2[s]
    lamp.append(l2)
def apply(l2, kills):
    fs = [perm(k) for k in kills]; out = {}
    for s, v in l2.items():
        x = s
        for f in fs: x = f(x)
        out[x] = v
    return out
res, ref = pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-twelve-F3/ks5.pkl', 'rb'))
cands = [(g1, g2) for k, g1, g2 in res[:1500]]
cands = cands[part::nparts]
t0 = time.time(); out = []
for g1, g2 in cands:
    best = min((support(apply(l2, [g1, g2])), pi) for pi, l2 in enumerate(lamp))
    out.append((best[0], best[1], g1, g2))
    if time.time() - t0 > 100: break
out.sort()
pickle.dump(out, open(f'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3/ks_{part}.pkl', 'wb'))
print(len(out), out[:8], time.time()-t0)
