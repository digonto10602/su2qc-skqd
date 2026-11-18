from t2 import *
from walsh import *
import json
ctx = ctxs()[0]; hint = PAR.HINTS[0]
S, h1, comps, cent, ops, phases, gates, V, G, an = analyse(ctx, hint)
pb = 64
f = np.zeros(64); chain_of = {}
for a in range(256):
    if a & pb: continue
    if np.abs(V[a]).sum() < 1e-9 and np.abs(V[a|pb]).sum() < 1e-9: continue
    x = a & 63; anv = (a >> 7) & 1
    assert anv == ((1 - (x>>1)&1) & (1 - (x>>3)&1)), (a)
    f[x] = 2*G[a, a|pb].real
    src = set(np.nonzero(np.abs(V[a]) > 1e-9)[0]) | set(np.nonzero(np.abs(V[a|pb]) > 1e-9)[0])
    ch = sorted(set(ci for ci, c in enumerate(comps) for s in src if s in c))
    chain_of[x] = ch
print({x: (f[x], chain_of[x]) for x in range(64) if abs(f[x])>1e-9})
print('nonchain/zero patterns', sum(1 for x in range(64) if abs(f[x])<1e-9))
res = min_support(f)
print('min support', sum(r[0][0] for r in res), 'plain walsh', int(np.sum(np.abs(wht(f))>1e-9)))
np.save('f_parent.npy', f)
json.dump({str(x): chain_of[x] for x in chain_of}, open('chain_of.json','w'))
