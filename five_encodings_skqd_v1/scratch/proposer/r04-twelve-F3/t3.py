import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3')
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-twelve-F3')
from fast import *
from drive import OPS, TOFI, OPT
import muxfit
from tsp import opt
kopts = {i: OPT[OPS[i][0]] for i in TOFI}
sy = System(OPS, kopts)
assign = dict(zip(TOFI, ('rccx', 'rel4', 'rccx', 'rel4', 'rel4', 'rccx', 'rccx', 'rccx')))
x0, gens, s0, sb = sy.solve(assign)
kinds = [assign.get(i, exact_kind(o)) for i, o in enumerate(OPS)]
V = frame_U(OPS, kinds, phases_of(x0, sy.var))
lam, bad, occ = pivot(V)
a = cmath.phase(max(lam.values(), key=abs)); lam = {s: (v*np.exp(-1j*a)).real for s, v in lam.items()}
print('sign basis', len(sb))
res = []
seen = set()
for bits in itertools.product((0,1), repeat=len(sb)):
    flip = np.zeros(len(sy.bright), int)
    for b, v in zip(bits, sb):
        if b: flip = (flip + v) % 2
    key = tuple(flip)
    if key in seen or tuple(1-flip) in seen: continue
    seen.add(key)
    l2 = dict(lam)
    for s, f in zip(sy.bright, flip):
        if f: l2[s] = -l2[s]
    l2 = {s: complex(v) for s, v in l2.items()}
    sup = muxfit.irl1(l2, restarts=3, seed=1)
    c, p = opt(sup, restarts=15, seed=1)
    res.append((c, len(sup), key))
    print(c, len(sup), key, flush=True)
res.sort(); print(res[:5])
