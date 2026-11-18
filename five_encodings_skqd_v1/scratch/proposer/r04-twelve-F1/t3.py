from t2 import *
import itertools, time
ctx = ctxs()[0]
hint = PAR.HINTS[0]
S, h1, comps, cent, ops, phases, gates, V, G, an = analyse(ctx, hint)
pb = 64
f = np.zeros(64); chain_of = {}
for a in range(128):
    if a & pb: continue
    if np.abs(V[a]).sum() < 1e-9 and np.abs(V[a|pb]).sum() < 1e-9: continue
    x = a & 63
    f[x] = 2*G[a, a|pb].real
    src = set(np.nonzero(np.abs(V[a]) > 1e-9)[0]) | set(np.nonzero(np.abs(V[a|pb]) > 1e-9)[0])
    ch = sorted(set(ci for ci, c in enumerate(comps) for s in src if s in c))
    if ch: chain_of[x] = ch[0]
print('chain_of', chain_of)
base = np.array(hint['sign'])
t0 = time.time(); feas = []
for s in itertools.product([0,1], repeat=13):
    if s[0] == 1: continue
    ph = PAR.solve_phases(ops, S, comps, cent, s)
    if ph is not None: feas.append(s)
print('feasible signs (s0=0)', len(feas), time.time()-t0)
np.save('f_parent.npy', f)
import json; json.dump(dict(chain_of={int(k):v for k,v in chain_of.items()}, feas=feas, base=list(map(int,base))), open('feas_parent.json','w'))
