import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3')
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-twelve-F3')
from fast import *
import muxfit
from tsp import opt
OPTK = {'ccx': ['rccx', 'rccx2', 'rel4', 'rel4c', 'ccx'], 'cch': ['rel4', 'rel4c', 'ccx'], 'rccx': ['rccx', 'rccx2', 'rel4', 'rel4c', 'ccx']}
def best_assign(ops, maxextra=0):
    tofi = [i for i, o in enumerate(ops) if o[0] in ('ccx', 'cch', 'rccx')]
    kopts = {i: OPTK[ops[i][0]] for i in tofi}
    sy = System(ops, kopts)
    best = None
    for assign in itertools.product(*[kopts[i] for i in tofi]):
        a = dict(zip(tofi, assign))
        c = sum(op_cx(o, a.get(i)) for i, o in enumerate(ops))
        if best is not None and c > best[0] + maxextra: continue
        s = sy.solve(a)
        if s is None: continue
        if best is None or c < best[0]: best = (c, a, s)
    return sy, best
def lam_for(ops, sy, a, x0):
    kinds = [a.get(i, exact_kind(o)) for i, o in enumerate(ops)]
    V = frame_U(ops, kinds, phases_of(x0, sy.var))
    lam, bad, occ = pivot(V)
    assert bad < 1e-9
    ph = cmath.phase(max(lam.values(), key=abs)); lam = {s: (v*np.exp(-1j*ph)) for s, v in lam.items()}
    assert max(abs(v.imag) for v in lam.values()) < 1e-9
    return {s: v.real for s, v in lam.items()}
def patterns(sy, sb):
    seen = set(); out = []
    for bits in itertools.product((0,1), repeat=len(sb)):
        flip = np.zeros(len(sy.bright), int)
        for b, v in zip(bits, sb):
            if b: flip = (flip + v) % 2
        key = tuple(int(f) for f in flip)
        if key in seen or tuple(1-f for f in key) in seen: continue
        seen.add(key); out.append((key, bits))
    return out
def sup_size(lam, sy, key, restarts=1):
    l2 = {s: complex(v) for s, v in lam.items()}
    for s, f in zip(sy.bright, key):
        if f: l2[s] = -l2[s]
    return muxfit.irl1(l2, restarts=restarts, seed=1)
def evaluate(ops, tour=True, verbose=False):
    sy, best = best_assign(ops)
    if best is None: return None
    c, a, (x0, gens, s0, sb) = best
    lam = lam_for(ops, sy, a, x0)
    res = []
    for key, bits in patterns(sy, sb):
        sup = sup_size(lam, sy, key)
        res.append((len(sup), key, bits, sup))
    res.sort(key=lambda r: r[0])
    out = []
    if tour:
        for n, key, bits, sup in res[:6]:
            cc, p = opt(sup, restarts=15, seed=1)
            out.append((cc, n, key, bits, sup, p))
        out.sort(key=lambda r: r[0])
    return c, a, res[0][0], out, len(sb)
