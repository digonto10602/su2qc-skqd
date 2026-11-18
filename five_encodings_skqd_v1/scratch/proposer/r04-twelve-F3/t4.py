import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from ev import *
from drive import FOLD_L, FOLD_R, CORE
import time
t0=time.time()
for name, K in [('nokill', []), ('k1', [('rccx', 0, 1, 2, 0, 7)]), ('k2', [('rccx', 5, 0, 6, 0, 0)])]:
    ops = [('cx', 6, 7)] + FOLD_L + FOLD_R + CORE + K
    r = evaluate(ops)
    c, a, nmin, out, dim = r
    print(name, 'frame', c, 'signdim', dim, 'minsup', nmin, 'best tour', [(o[0], o[1]) for o in out[:3]], 'total', 2*c + out[0][0], time.time()-t0, flush=True)
