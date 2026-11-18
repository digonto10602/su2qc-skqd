import sys; sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r04-twelve-F3')
from drive import *
ex = ('ccx','rel4','ccx','rel4','rel4','rccx2','rccx','rccx')
sol, tr, bright, diffs, lam = analyze(ex)
x0, gens = sol
print('nv', tr['nv'], 'gens', len(gens))
l = verify(ex, x0, tr['var'])
print('verify', l is not None)
res = run_all(46)
res.sort()
print(len(res))
for r in res[:40]: print(r)
