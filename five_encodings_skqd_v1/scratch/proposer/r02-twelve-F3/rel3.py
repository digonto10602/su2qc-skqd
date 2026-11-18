import sys, numpy as np
sys.path.insert(0, 'scratch/proposer/r02-twelve-F3')
import rel2
from rel2 import *
combo = eval(sys.argv[1]); vars_ = dict(zip(TOF, combo))
lam0, bad0, occ = analyze(frameU2(vars_, []))
keys = [s for s in sorted(lam0) if abs(lam0[s]) > 1e-9]
for s in keys: print(format(s, '08b'), np.round(lam0[s], 4), round(cmath.phase(lam0[s]) / (np.pi / 4)) % 8)
print('zero-lam slots', [format(s,'08b') for s in sorted(lam0) if abs(lam0[s])<1e-9])
